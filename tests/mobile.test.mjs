import {test} from 'node:test'
import assert from 'node:assert/strict'
import worker from '../dist/server/index.js'

const origin='https://likerx-7xf4.smilingporcupine64.chatgpt.site'
const request=(path,init)=>worker.fetch(new Request(new URL(path,origin),init),{})
const type=r=>r.headers.get('content-type')?.split(';')[0]
const clip='/clip0.mp4'

test('Манифест приложения и иконки доступны из стартовой страницы',async()=>{
 const page=await request('/')
 assert.match(await page.text(),/<link\b(?=[^>]*rel="manifest")(?=[^>]*href="\/app\.webmanifest")[^>]*>/i)
 const r=await request('/app.webmanifest')
 assert.equal(r.status,200)
 assert.equal(type(r),'application/manifest+json')
 const m=await r.json()
 assert.equal(m.display,'standalone')
 assert.equal(m.start_url,'/')
 assert.equal(m.scope,'/')
 assert.equal(m.short_name,'Likerx')
 assert.deepEqual(m.share_target,{action:'/share',method:'POST',enctype:'application/x-www-form-urlencoded',params:{title:'title',text:'text',url:'url'}})
 for(const size of [192,512]){
  const icon=m.icons.find(i=>i.sizes===size+'x'+size)
  assert.ok(icon)
  const response=await request(icon.src)
  assert.equal(response.status,200)
  assert.equal(type(response),'image/png')
  const png=Buffer.from(await response.arrayBuffer())
  assert.equal(png.toString('hex',0,8),'89504e470d0a1a0a')
  assert.equal(png.readUInt32BE(16),size)
  assert.equal(png.readUInt32BE(20),size)
 }
})

test('Android POST /share передаёт поля в локальный предпросмотр без внешних запросов',async t=>{
 const network=t.mock.method(globalThis,'fetch',async()=>Response.error())
 const url='https://vm.tiktok.com/Example/?a=1&b=2'
 for(const fields of [{title:'TikTok',text:'Книга «Дюна» + автор 📚',url},{text:'Смотри '+url},{url}]){
  const r=await request('/share',{method:'POST',body:new URLSearchParams(fields)})
  assert.equal(r.status,303)
  assert.equal(r.headers.get('cache-control'),'no-store')
  const dest=new URL(r.headers.get('location'),origin)
  assert.equal(dest.origin,origin)
  assert.equal(dest.pathname,'/')
  assert.equal(dest.search,'')
  assert.ok(dest.hash.startsWith('#share='))
  assert.equal(decodeURIComponent(dest.hash.slice(7)),Object.values(fields).join('\n'))
 }
 assert.equal(network.mock.callCount(),0)
})

test('Обычный GET возвращает целый MP4 для просмотра',async()=>{
 const r=await request(clip)
 assert.equal(r.status,200)
 assert.equal(type(r),'video/mp4')
 const file=Buffer.from(await r.arrayBuffer())
 assert.equal(file.toString('ascii',4,8),'ftyp')
 assert.ok(file.length>256)
})

test('Перемотка MP4 возвращает точные байты 206, включая открытый конец',async()=>{
 const full=Buffer.from(await (await request(clip)).arrayBuffer())
 for(const [range,start,stop] of [['bytes=0-1',0,1],['bytes=37-128',37,128],['bytes='+(full.length-32)+'-',full.length-32,full.length-1]]){
  const r=await request(clip,{headers:{Range:range}})
  assert.equal(r.status,206,range)
  assert.equal(type(r),'video/mp4')
  assert.equal(r.headers.get('content-range'),'bytes '+start+'-'+stop+'/'+full.length)
  assert.deepEqual(Buffer.from(await r.arrayBuffer()),full.subarray(start,stop+1))
 }
})
test('The web app serves its CSS with the required media type',async()=>{
 const app=(await import('../dist/server/index.js')).default
 const res=await app.fetch(new Request('https://localhost/ui.css'),{})
 if(res.headers.get('content-type')!=='text/css')throw Error('CSS content type')
})
