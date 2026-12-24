import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {runInNewContext} from 'node:vm'
import {project} from '../architecture/library-v2.mjs'
import worker from '../dist/server/index.js'
const {pendingOrder,mergeShort,uniqueRows}=runInNewContext(readFileSync('public/library.js','utf8')+';({pendingOrder,mergeShort,uniqueRows})')
test('25 tasks: three failures cannot starve 22 new items',()=>{
 const rows=Array.from({length:25},(_,i)=>({folder:-1,failures:i<3?1:0,retryAt:i<3?60:0}))
 assert.equal(pendingOrder(rows,1).length,22)
 assert.deepEqual([...pendingOrder(rows,61)].slice(-3),[0,1,2])
})
test('metadata service failure remains retryable then succeeds',async t=>{
 let n=0
 t.mock.method(globalThis,'fetch',async()=>n++?Response.json({title:'Дюна'}):new Response(null,{status:503}))
 const send=()=>worker.fetch(new Request('https://localhost/api/post',{method:'POST',headers:{'X-Likerx':'lookup','Content-Type':'application/json'},body:JSON.stringify({url:'https://www.tiktok.com/@demo/video/1000000000000000001'})}),{})
 assert.equal((await send()).status,503)
 assert.equal((await (await send()).json()).caption,'Дюна')
})
test('preserve manual fields and aliases; reject conflicts',()=>{
 const a={id:'12345',folder:-1},b={id:'short:sample',locked:true,folder:0,books:[{genre:'Фэнтези'}],title:'Книга'}
 const r=mergeShort(a,b)
 assert.equal(r.folder,0);assert.equal(r.title,b.title);assert.equal(r.books[0].genre,'Фэнтези')
 assert.equal(uniqueRows([a,b],[r]).length,0)
 assert.equal(mergeShort({...a,locked:true,folder:1},b),null)
})
test('dry run: 8000 records, repeat, isolation, two objects, rollback',()=>{
 const rows=Array.from({length:8000},(_,i)=>({folder:i? -1:0,id:String(90000+i),locked:!i}))
 rows[0].books=[{name:'Дюна',stage:'Читаю'},{name:'1984',genre:'Антиутопия'}]
 const v=project('a',[...rows,rows[0]])
 assert.equal(v.items.size,8000);assert.equal(v.review.length,7999);assert.equal(v.links.size,1)
 assert.equal(v.mentions.size,2);assert.equal(v.objects.size,2)
 assert.deepEqual([...v.items.values()],rows)
 assert.notEqual([...v.items.keys()][0],[...project('b',[rows[0]]).items.keys()][0])
 assert.throws(()=>project('a',[{...rows[0],folder:80}]))
})
test('share target POST opens only a preview, with the original text',async()=>{
 const text='https://vt.tiktok.com/DEMO123/'
 const r=await worker.fetch(new Request('https://localhost/share',{method:'POST',body:new URLSearchParams({text})}),{})
 assert.equal(r.status,303);assert.equal(r.headers.get('Location'),'/#share='+encodeURIComponent(text))
})
