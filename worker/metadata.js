// Look up just one public TikTok URL. No user cookies or credentials go upstream.
function eligible(value) {
  if(typeof value !== 'string' || value.length>1600) return null
  let u
  try { u=new URL(value) } catch {return null}
  if(u.protocol!=='https:' || u.port || u.username || u.password) return null
  const path=u.pathname
  if(['vm.tiktok.com','vt.tiktok.com'].includes(u.hostname)){
    if(!/^\/[a-zA-Z0-9_-]{3,100}\/?$/.test(path))return null
  }else if(['www.tiktok.com','m.tiktok.com','tiktok.com'].includes(u.hostname)){
    if(!/^\/(?:t\/[\w-]{3,100}|(?:@[\p{L}\p{N}_.-]{0,100}\/(?:video|photo)|share\/(?:photo|video)|video|v)\/\d{5,24}(?:\.html)?)\/?$/u.test(path))return null
    u.hostname='www.tiktok.com'
  }else return null
  u.hash='';u.search=''
  return u.href
}
async function publicPost(req) {
  const reply=(obj,status=200)=>Response.json(obj,{status,headers:{'Cache-Control':'no-store'}})
  if(req.method!=='POST'||req.headers.get('X-Likerx')!=='lookup'||!req.headers.get('content-type')?.startsWith('application/json'))return reply({error:'request'},400)
  if(+req.headers.get('content-length')>4096)return reply({error:'size'},413)
  let link
  try {link=eligible((await req.json()).url)} catch {}
  if(!link)return reply({error:'link'},400)
  const signal=AbortSignal.timeout(22000)
  const unavailable={error:'unavailable'}
  const numeric=url=>url.match(/\/(?:video|photo|v)\/(\d{5,24})(?:\.html)?\/?$/)?.[1]
  const original=link,id=numeric(link)
  const requestOptions={redirect:'manual',signal}
  try {
    // TikTok exports usually use /share/video/ID. Resolve redirects only within the allow-list.
    for(let i=0;i<3 && !link.includes('/@');i++){
      const r=await fetch(link,requestOptions)
      await r.body?.cancel()
      if(r.status===429)return reply({error:'busy'},429)
      if(![301,302,303,307,308].includes(r.status))break
      const loc=r.headers.get('location')
      const next=loc&&eligible(new URL(loc,link).href)
      if(!next || link===next || (id && numeric(next)!==id))break
      link=next
    }
    const result={url:link,id:numeric(link)||null}
    if(link.includes('/@/'))result.url=id?original:'https://www.tiktok.com/share/video/'+result.id+'/'
    if(!result.id)return reply(unavailable,422)
    // Export links often resolve to /@/video/ID. Use only public page data for this exact ID.
    if(link.includes('/@')){
      const page=await fetch(link,requestOptions)
      if(page.status===429)return reply({error:'busy'},429)
      if(page.status>=500)return reply(unavailable,503)
      if(page.status===403||page.status===404||page.status===410)return reply(unavailable,page.status)
      if(page.ok && page.body && Number(page.headers.get('content-length')||0)<2500000){
        const reader=page.body.getReader(),decoder=new TextDecoder()
        let text='',size=0
        while(true){
          const {value,done}=await reader.read()
          if(done)break
          size+=value.length
          if(size>2500000){await reader.cancel();break}
          text+=decoder.decode(value,{stream:true})
          if(text.includes('__UNIVERSAL_DATA_FOR_REHYDRATION__')&&text.split('__UNIVERSAL_DATA_FOR_REHYDRATION__').at(-1).includes('</script>')){await reader.cancel();break}
        }
        const item=publicItem(text,result.id)
        if(item)return reply({...result,...item})
      }else await page.body?.cancel()
    }
    const r=await fetch('https://www.tiktok.com/oembed?url='+encodeURIComponent(link),requestOptions)
    if(r.status===429)return reply({error:'busy'},429)
    if(!r.ok)return reply(unavailable,r.status===404||r.status===410?404:503)
    const json=await r.json()
    if(json.embed_product_id&&String(json.embed_product_id)!==result.id)return reply(unavailable,502)
    if(typeof json.title==='string')result.caption=json.title.slice(0,2000).trim()
    if(typeof json.thumbnail_url==='string')result.cover=json.thumbnail_url.slice(0,4096)
    return reply(result)
  }catch{return reply(unavailable,503)}
}
// A share is never imported as a side effect. Open a local preview first.
async function receiveShare(req){
  if(req.method!=='POST'||+req.headers.get('Content-Length')>64000)return new Response('Открой Likerx и вставь ссылку в «Импорт».',{status:400})
  let text=''
  try{
    const form=await req.formData()
    text=['title','text','url'].map(k=>form.get(k)).filter(v=>typeof v==='string').join('\n').slice(0,3500)
  }catch{}
  return new Response(null,{status:303,headers:{Location:'/#share='+encodeURIComponent(text),'Cache-Control':'no-store','Referrer-Policy':'no-referrer'}})
}

function publicItem(text,id){
 const match=text.match(/<script[^>]*id="__UNIVERSAL_DATA_FOR_REHYDRATION__"[^>]*>([\s\S]*?)<\/script>/)
 if(!match)return null
 try{
   const detail=JSON.parse(match[1]).__DEFAULT_SCOPE__['webapp.video-detail']
   const item=detail.itemInfo.itemStruct
   if(detail.statusCode!==0||item.id!==id)return null
   const info={}
   if(typeof item.desc==='string')info.caption=item.desc.trim().slice(0,2000)
   if(typeof item.author?.uniqueId==='string')info.author=item.author.uniqueId.slice(0,100)
   const cover=item.video?.cover||item.imagePost?.images?.[0]?.imageURL?.urlList?.[0]
   if(typeof cover==='string'&&cover.length<=4096)info.cover=cover
   if(Number.isInteger(item.video?.duration))info.duration=item.video.duration
   return info
 }catch{return null}
}
