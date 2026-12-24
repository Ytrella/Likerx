import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import '../public/import.js'
import '../connect/dot-contract.js'
import '../connect/engine.js'
import '../connect/bridge.js'
import '../connect/file-source.js'
globalThis.chars=Function(readFileSync('public/library.js','utf8')+';return chars')()
const {create}=LikerxConnect
const id='7654321000000000001',id2='7654321000000000002',url=i=>'https://www.tiktok.com/share/video/'+i+'/'
const item=(i=id,rev=1)=>({id:i,revision:rev,like:'2026-01-01',url:url(i)})
const page=(n=1,items=[item()])=>({items,checkpoint:n})
const model={id:'unit',version:'1',taxonomy:'a',calibration:'a'}
function bank(){
 const db={states:{},rows:[],time:1000}
 const transaction=async(key,rows,fn)=>{
   const state=structuredClone(db.states[key])
   const {writes,state:next,reply}=fn(state,rows?structuredClone(db.rows):undefined)
   if(writes?.length&&db.fail){db.fail=false;throw new DOMException('full','QuotaExceededError')}
   if(next===null)delete db.states[key]
   if(next)db.states[key]=structuredClone(next)
   for(const row of writes||[]){
     const i=db.rows.findIndex(x=>x.id===row.id)
     if(i<0)db.rows.push(row)
     else db.rows[i]=row
   }
   return structuredClone(reply)
 }
 const open=(timeout=500)=>create({transaction,clock:()=>db.time,timeout,library:LikerxBridge.bridge(transaction)})
 const bind=(p={},key='one',engine=open())=>engine.register(key,{grant:()=>1,list:()=>page(),...p})
 return {db,bind,open}
}
test('initial, page checkpoint, reopen at posts stage, exact replay, next incremental request',async()=>{
 const {db,bind}=bank()
 const calls=[]
 const src={list:({cursor,checkpoint,initial})=>{
   calls.push([cursor,checkpoint,initial])
   if(checkpoint===15)return page(16,[{...item(id,2),favorite:''}])
   return cursor===null?{items:[item(),item()],next:1}:page(15,[item(id2)])
 }}
 let result=await bind(src).run({steps:1})
 assert.equal(result.stage,'posts')
 assert.equal(db.states.one.checkpoint,null)
 result=await bind(src).run({steps:1})
 assert.equal(result.progress.added,1)
 assert.equal(db.states.one.cursor,1)
 result=await bind(src).run()
 assert.equal(result.progress.added,2)
 assert.equal(db.states.one.checkpoint,15)
 const row=db.rows[0]
 row.folder=6;row.title='manual';row.locked=true
 result=await bind(src).run({force:true})
 assert.deepEqual(calls,[[null,null,true],[1,null,true],[null,15,false]])
 assert.equal(result.progress.favorites,1)
 assert.equal(result.progress.changed,1)
 assert.equal(db.rows.length,2)
 assert.equal(db.rows[0].folder,6)
 assert.equal(db.rows[0].title,'manual')
 assert.equal(db.rows[0].sources.favorite,'')
})
test('source-scoped removal, older revision and unchanged unrelated favorites',async()=>{
 const {bind,db}=bank()
 const add=async(k,obj)=>bind({list:()=>page(obj.revision,[obj])},k).run({force:true})
 await add('first',{...item(),favorite:''})
 await add('second',item())
 await add('first',{...item(id,2),like:null})
 assert.ok('like' in db.rows[0].sources)
 await add('second',{...item(id,2),like:null})
 assert.deepEqual(db.rows[0].sources,{favorite:''})
 await add('second',item())
 assert.deepEqual(db.rows[0].sources,{favorite:''})
 await add('second',item(id,3))
 assert.equal(db.rows[0].sources.like,'2026-01-01')
 assert.equal(db.rows.length,1)
})
test('release neither the page nor the cursor on failed write, then retry',async()=>{
 const {bind,db}=bank()
 db.fail=true
 assert.equal((await bind().run()).status,'paused')
 assert.equal(db.states.one.stage,'posts')
 assert.equal(db.states.one.checkpoint,null)
 assert.equal(db.rows.length,0)
 assert.equal((await bind().run({force:true})).status,'ready')
 assert.equal(db.rows.length,1)
})
test('persist Retry-After across restart, no forced early attempt or duplicate publication',async()=>{
 const {db,bind}=bank()
 let calls=0
 const src={list:()=>page(1,[{id,like:''}]),publications:({ids})=>{
   assert.deepEqual(ids,[id]);return [{id,url:url(id)}]
 },metadata:()=>{
   calls++
   if(calls===1)throw new Response(null,{status:429,headers:{'Retry-After':'67'}})
   return [{id,revision:1,caption:'allowed',permission:'allowed',retention:'library'}]
 }}
 assert.equal((await bind(src).run()).status,'limited')
 assert.equal(db.rows.length,1)
 assert.equal(db.states.one.checkpoint,null)
 db.time+=66000
 assert.equal((await bind(src).run({force:true})).status,'limited')
 assert.equal(calls,1)
 db.time+=1000
 assert.equal((await bind(src).run()).status,'ready')
 assert.equal(db.rows[0].caption,'allowed')
 assert.equal(db.rows.length,1)
})
test('HTTP date, 503, exponential retry, auth expiry, redaction and re-grant',async()=>{
 const {db,bind}=bank()
 assert.equal(LikerxConnect.failure({status:429,retryAfter:new Date(130000).toUTCString()},1000,1).due,130000)
 const src={list:()=>{throw Object.assign(Error('private text'),{status:503})}}
 assert.equal((await bind(src).run()).due,3000)
 db.time=3000
 assert.equal((await bind(src).run()).due,7000)
 db.time=7000
 assert.equal((await bind({list:()=>{throw {status:401}}}).run()).status,'authorization')
 assert.equal((await bind().run({force:true})).status,'authorization')
 assert.ok(!JSON.stringify(db).includes('private text'))
 assert.equal((await bind({grant:()=>2}).run()).status,'ready')
})
test('late result after revoke, stale worker and simultaneous claim',async()=>{
 const {db,bind}=bank()
 let finish,started
 const marker=new Promise(ok=>started=ok)
 const old=bind({list:()=>new Promise(ok=>{finish=ok;started()})})
 const run=old.run()
 await marker
 assert.equal((await bind().run()).status,'busy')
 await old.disconnect()
 finish(page())
 assert.equal((await run).status,'superseded')
 assert.equal(db.rows.length,0)
 assert.deepEqual(db.states,{})
})
test('expiry of orphaned lease and timeout never discard the next cursor',async()=>{
 const {db,bind,open}=bank()
 const provider=bind({list:()=>new Promise(()=>{})},'one',open(10))
 assert.equal((await provider.run()).status,'network')
 db.time+=2000
 db.states.one.lease={token:'expired',until:db.time+1}
 assert.equal((await bind().run()).status,'busy')
 db.time++
 assert.equal((await bind().run()).status,'ready')
})
test('malformed cursors, untrusted URLs and misbound publications are rejected without saving secrets',async()=>{
 for(const bad of [{...page(),checkpoint:'secret-token'},page(1,[{...item(),url:url(id2)}]),
   page(1,[{...item(),url:url(id)+'?credential=private'}]),{items:[],next:1}]){
   const {db,bind}=bank()
   assert.equal((await bind({list:()=>bad}).run()).status,'invalid')
   assert.equal(db.rows.length,0)
   assert.doesNotMatch(JSON.stringify(db),/secret-token|credential/)
 }
})
test('Opus interface and pinned Dot contract, no private fields or manual category changes',async()=>{
 const {bind,db}=bank()
 const port=LikerxBridge.opus({grant:()=>1,readChanges:()=>page(1,[{id,like:'',secret:'blocked'}]),
   getPublications:()=>[{id,url:url(id)}],
   getMetadata:()=>[{id,permission:'allowed',retention:'library',revision:3,caption:'ключ',cookie:'blocked'}]})
 port.analysis={model,run:batch=>batch.map(({job})=>({...job,status:'ok',confidence:'accepted',labels:[{id:'3',score:0.91,extra:'blocked'}]}))}
 const r=await bind(port).run()
 assert.equal(r.progress.classified,1)
 assert.equal(db.rows[0].folder,-1)
 assert.equal(db.rows[0]._cx.suggestions.labels[0].id,'3')
 assert.ok(!JSON.stringify(db).includes('blocked'))
})
test('URL-only, revoked evidence, wrong record, locked and stale classifier never apply',async()=>{
 for(const mode of ['url','deny','wrong','locked','stale']){
   const {bind,db}=bank()
   const src={metadata:()=>[{id:mode==='wrong'?id2:id,revision:4,permission:mode==='deny'?'denied':'allowed',retention:'library',caption:mode==='url'?url(id):'текст'}],
     analysis:{model,run:batch=>{
       if(mode==='locked'){db.rows[0].locked=true;db.rows[0].folder=5}
       return batch.map(({job})=>({...job,revision:mode==='stale'?0:job.revision,status:'ok',confidence:'accepted',labels:[{id:'3',score:0.9}]}))
     }}}
   const result=await bind(src).run()
   assert.equal(result.status,mode==='wrong'?'invalid':'ready')
   assert.ok(!db.rows[0]._cx.suggestions)
   if(mode==='deny')assert.ok(!db.rows[0].caption)
   if(mode==='locked')assert.equal(db.rows[0].folder,5)
 }
})
test('actual file adapter: pagination, new archive mid-sync, restart and identical snapshot',async()=>{
 const {db,bind}=bank()
 let rows=[url(id),url(id2)]
 const source=()=>LikerxFileSource({grant:()=>1,limit:1,open:()=>new File([JSON.stringify({'Like List':rows})],'export.json')})
 await bind(source()).run({steps:2})
 assert.equal(db.rows.length,1)
 rows=[url(id)]
 assert.equal((await bind(source()).run()).status,'rescan')
 db.time+=1000
 assert.equal((await bind(source()).run()).status,'ready')
 assert.equal(db.rows.length,2)
 assert.equal((await bind(source()).run({opening:true})).progress.received,0)
})

test('registered modules progress independently while one is throttled',async()=>{
 const {db,open}=bank()
 let calls=0
 const core=LikerxBridge.install(open(),{
   document:{grant:()=>9,list:()=>{throw {status:429,retryAfter:'60'}}},
   opus:{grant:()=>5,readChanges:()=>page(),getMetadata:()=>[
     {id,caption:'текст',permission:'allowed',retention:'library',revision:1}]},
   dot:{model,run:batch=>{calls++;return batch.map(({job})=>({...job,status:'ok',confidence:'abstain',labels:[]}))}}
 })
 const out=await core.runAll()
 assert.equal(out.document.status,'limited')
 assert.equal(out.opus.status,'ready')
 assert.equal(calls,1)
 assert.equal(db.rows[0]._cx.suggestions.confidence,'abstain')
 assert.equal(db.rows[0].folder,-1)
})
test('permission epoch changed while metadata was in flight: discard late data',async()=>{
 let epoch=2
 const {db,bind}=bank()
 const out=await bind({grant:()=>epoch,metadata:()=>{
   epoch=5
   return [{id,caption:'late',revision:1,permission:'allowed',retention:'library'}]
 }}).run()
 assert.equal(out.status,'disconnected')
 assert.ok(!db.rows[0].caption)
 assert.ok(!db.states.one)
})
test('an explicitly missing or truncated feed cannot delete manual data',async()=>{
 const {db,bind}=bank()
 db.rows.push({id,url:url(id),folder:0,locked:true,sources:{favorite:''},books:[{name:'manual'}]})
 await bind().run()
 await bind({list:()=>page(2,[])}).run({force:true})
 await bind({list:()=>page(3,[{...item(id,3),favorite:null}])}).run({force:true})
 assert.equal(db.rows[0].sources.favorite,'')
 assert.equal(db.rows[0].books[0].name,'manual')
 assert.equal(db.rows[0].folder,0)
})
