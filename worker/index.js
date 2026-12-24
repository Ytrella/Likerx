const site='https://likerx-7xf4.smilingporcupine64.chatgpt.site'
const redirect_uri=site+'/auth/tiktok/callback'
const bytes=t=>new TextEncoder().encode(t)
const bin=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0))
const encode=a=>btoa(String.fromCharCode(...new Uint8Array(a)))
export default {async fetch(req,env){
 const {pathname:p,searchParams:q}=new URL(req.url)
 if(p==='/api/post')return publicPost(req)
 if(p==='/share')return receiveShare(req)
 if(!p.startsWith('/auth/')){
 const path=p==='/'?'/index.html':p
 if(path.endsWith('.mp4') && Object.hasOwn(assets,path)){
   const content=bin(assets[path]),length=content.length
   const h={'Content-Type':'video/mp4','Accept-Ranges':'bytes','Cache-Control':'private, max-age=3600','X-Content-Type-Options':'nosniff'}
   const range=req.headers.get('Range')
   let start=0,end=length-1
   if(range){
      const parts=range.match(/^bytes=(\d*)-(\d*)$/)
      if(!parts||!(parts[1]||parts[2]))return new Response(null,{status:416,headers:{'Content-Range':'bytes */'+length}})
      start=parts[1]?Number(parts[1]):Math.max(0,length-Number(parts[2]))
      if(parts[1]&&parts[2])end=Math.min(end,Number(parts[2]))
      if(start>end)return new Response(null,{status:416,headers:{'Content-Range':'bytes */'+length}})
      h['Content-Range']='bytes '+start+'-'+end+'/'+length
   }
   h['Content-Length']=String(end-start+1)
   return new Response(req.method==='HEAD'?null:content.subarray(start,end+1),{status:range?206:200,headers:h})
 }
 const mime={css:'text/css',webmanifest:'application/manifest+json',png:'image/png',ttf:'font/ttf',js:'text/javascript',html:'text/html; charset=utf-8',webp:'image/webp',txt:'text/plain'}
 return Object.hasOwn(assets,path)?new Response(bin(assets[path]),{headers:{'Content-Type':mime[path.split('.').pop()],'Referrer-Policy':'same-origin','X-Content-Type-Options':'nosniff','Cache-Control':'private, no-cache'}}):new Response(null,{status:404})
 }
 const headers=new Headers({'Cache-Control':'no-store','Referrer-Policy':'no-referrer'})
 const go=location=>{headers.set('Location',location);return new Response(null,{status:303,headers})}
 const cookie=(k,v,age)=>headers.append('Set-Cookie','__Host-lx'+k+'='+v+'; Secure; HttpOnly; SameSite=Lax; Path=/; Max-Age='+age)
 const read=k=>(req.headers.get('Cookie')||'').split(/; */).find(x=>x.startsWith('__Host-lx'+k+'='))?.slice(10+k.length)
 const {TIKTOK_CLIENT_KEY:client_key,TIKTOK_CLIENT_SECRET:client_secret}=env
 const ready=!!(client_key&&client_secret)
 if(p==='/auth/logout'&&req.method==='POST'&&req.headers.get('Origin')===site){cookie('user','',0);cookie('state','',0);return go('/')}
 const signKey=()=>crypto.subtle.importKey('raw',bytes('likerx-session:'+client_secret),{name:'HMAC',hash:'SHA-256'},false,['sign','verify'])
 if(p==='/auth/status'){
 let name=null,account=null
 try{
 const [payload,mac]=read('user').split('.')
 if(ready&&await crypto.subtle.verify('HMAC',await signKey(),bin(mac),bytes(payload))){
 const info=JSON.parse(new TextDecoder().decode(bin(payload)))
 if(info.until>Date.now()&&info.id){
   name=info.name
   const digest=await crypto.subtle.digest('SHA-256',bytes('likerx:profile:'+info.id))
   account=Array.from(new Uint8Array(digest),n=>n.toString(16).padStart(2,'0')).join('')
 }
 }
 }catch{}
 return Response.json(account?{ready,name,account}:{ready,name},{headers})
 }
 if(!ready)return go('/?login=off')
 if(p==='/auth/tiktok'){
 const state=crypto.randomUUID()
 cookie('state',state,600)
 return go('https://www.tiktok.com/v2/auth/authorize/?'+new URLSearchParams({client_key,scope:'user.info.basic',response_type:'code',redirect_uri,state}))
 }
 if(p!== '/auth/tiktok/callback')return new Response(null,{status:404})
 cookie('state','',0)
 if(!read('state')||read('state')!==q.get('state')||!q.get('code'))return go('/?login=cancel')
 try{
 const token=await fetch('https://open.tiktokapis.com/v2/oauth/token/',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams({client_key,client_secret,code:q.get('code'),grant_type:'authorization_code',redirect_uri}),redirect:'error'})
 const {access_token}=await token.json()
 if(!token.ok||!access_token)throw Error()
 const r=await fetch('https://open.tiktokapis.com/v2/user/info/?fields=open_id,display_name',{headers:{Authorization:'Bearer '+access_token},redirect:'error'})
 const user=(await r.json()).data?.user
 if(!r.ok||!user?.open_id)throw Error()
 const payload=encode(bytes(JSON.stringify({id:user.open_id,name:user.display_name||'TikTok',until:Date.now()+86400000})))
 cookie('user',payload+'.'+encode(await crypto.subtle.sign('HMAC',await signKey(),bytes(payload))),86400)
 return go('/?login=ok')
 }catch{return go('/?login=error')}
}}
