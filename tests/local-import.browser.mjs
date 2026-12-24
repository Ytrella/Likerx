// Run after the build with Playwright + Chromium. Optional argv[2] is a
// read-only TikTok archive. Keep it outside Git. Only counts are printed.
import {createRequire} from 'node:module'
import {mkdtempSync,readFileSync,rmSync,existsSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import assert from 'node:assert/strict'
import worker from '../dist/server/index.js'
import '../public/import.js'
const {chromium}=createRequire(import.meta.url)('playwright')
const archive=process.argv[2]
const data=archive?await readLikesFile(new File([readFileSync(archive)],'TikTok.zip'),{personal:true}):
 Array.from({length:11},(_,i)=>({url:'https://www.tiktok.com/share/video/'+(7000000000000000000n+BigInt(i))+'/',sources:{like:''}}))
const likes=data.filter(r=>r.sources?.like!=null).slice(0,11).map(r=>({link:r.url,date:r.sources.like}))
assert.equal(likes.length,11)
const favorite=[{Link:likes[0].link,Date:'2026-03-08'}]
const input=(count,fav=[])=>({'Like List':{ItemFavoriteList:likes.slice(0,count)},'Favorite Videos':{FavoriteVideoList:fav}})
const path=mkdtempSync(join(tmpdir(),'lx-import-'))
const origin='https://likerx.test'
let ctx,p,blocked=0,errors=0
async function start(){
 ctx=await chromium.launchPersistentContext(path,{
   executablePath:process.env.CHROMIUM || (existsSync('/usr/lib/chromium/chromium')?'/usr/bin/chromium':undefined),
   headless:true,isMobile:true,hasTouch:true,viewport:{width:390,height:815},
   serviceWorkers:'block',args:['--disable-background-networking','--disable-sync']
 })
 ctx.setDefaultTimeout(5000)
 // Route every request in-process. Even an unexpected call must stay offline.
 await ctx.route('**/*',async r=>{
   const url=new URL(r.request().url())
   if(url.origin!==origin||r.request().method()!=='GET'||(!['/','/auth/status'].includes(url.pathname)&&!/^\/[a-z0-9._-]+$/i.test(url.pathname))){
     blocked++;return r.abort()
   }
   const resp=await worker.fetch(new Request(url),{})
   await r.fulfill({status:resp.status,headers:Object.fromEntries(resp.headers),body:Buffer.from(await resp.arrayBuffer())})
 })
 p=ctx.pages()[0];await load(p)
}
async function load(page){
 page.on('pageerror',()=>errors++)
 await page.goto(origin)
 await page.waitForFunction(()=>loaded)
}
async function preview(obj,newCount,updates=0){
 await p.locator('header .import').click()
 const file=Buffer.from(JSON.stringify(obj))
 await p.getByLabel('Выгрузка TikTok').setInputFiles({name:'user_data_tiktok.json',mimeType:'application/json',buffer:file})
 await p.waitForFunction(count=>document.querySelector('#result')?.textContent.startsWith('Новых · '+count),newCount)
 const result=p.locator('#result')
 assert.equal((await result.textContent()).includes('Дополнится · '+updates),!!updates)
 assert.equal(await result.locator('button').count(),newCount+updates?1:0)
 if(!newCount&&!updates)await p.locator('dialog [aria-label="Закрыть"]').click()
}
async function accept(backup=false){
 const btn=p.locator('#result button')
 if(!backup){
   assert.equal(await btn.isDisabled(),true)
   await p.locator('#result input[type=checkbox]').check()
 }
 await btn.click()
 await p.locator('dialog').waitFor({state:'hidden'})
}
async function count(n){
 const ok=await p.evaluate(n=>!demo&&records.length===n&&new Set(records.map(r=>r.id)).size===n,n)
 assert.ok(ok,'unexpected total or duplicate IDs')
}
async function checkSaved(){
 assert.ok(await p.evaluate(()=>{
   const row=records.find(r=>r.title==='local-only')
   return !!row&&row.locked&&row.folder===1&&row.sources.like!=null&&row.sources.favorite==='2026-03-08'&&
    state().lists.length===2&&state().lists.every(list=>{
      const members=selectedImports(list)
      return members.length===1&&records[members[0]].id===row.id
    })
 }))
}
try{
 await start()
 await preview(input(10),10)
 assert.ok(await p.evaluate(()=>demo))
 await accept()
 await count(10)
 await p.locator('main .item').first().click()
 await p.getByText('Мои коллекции',{exact:true}).click()
 for(const name of ['A','B']){
   await p.locator('#localList').fill(name)
   await p.locator('dialog').getByText('Создать',{exact:true}).click()
 }
 await p.locator('dialog').getByText('Техника',{exact:true}).click()
 await p.locator('dialog').waitFor({state:'hidden'})
 await ctx.close()
 await start()
 await count(10)
 await preview(input(11),1)
 await accept()
 await count(11)
 await preview(input(11),0)
 console.log('PASS 10 → close Chromium → 10 → 11 → +0')
 // Same ID arriving from a different list. Change the label in a second
 // tab after preview to ensure the transaction reads live records.
 await preview(input(0,favorite),0,1)
 const other=await ctx.newPage();await load(other)
 await other.evaluate(async()=>{
    const i=records.findIndex(r=>r.folder===1)
    await updateRow(i,{...records[i],title:'local-only',locked:true})
 })
 await other.close()
 await accept()
 await count(11);await checkSaved()
 await preview(input(1,favorite),0)
 await ctx.close();await start()
 await count(11);await checkSaved()
 console.log('PASS favorite-only update, partial import, two collections, concurrent edit, restart')
 const restore={format:'likerx:1',rows:[{...parseShared(likes[0].link)[0],author:'A',folder:4,
   cover:'https://test.tiktokcdn.com/unused.jpg'}]}
 await preview(restore,0,1)
 await accept(true)
 await checkSaved()
 assert.ok(await p.evaluate(()=>records.some(r=>r.author==='A'&&r.coverDeferred&&!cover(records.indexOf(r)).includes('<img'))))
 await preview(restore,0)
 console.log('PASS backup fills missing author, external cover stays offline')
 // Force an error on the second insert. Nothing from this transaction may survive.
 const atomic=await p.evaluate(async()=>{
    const save=IDBObjectStore.prototype.add
    let i=0,rejected=false
    IDBObjectStore.prototype.add=function(value){
      if(++i===2)this.transaction.abort()
      return save.call(this,value)
    }
    try{await storage.importRows(parseShared('https://vt.tiktok.com/testABC/ https://vt.tiktok.com/testDEF/'))}
    catch{rejected=true}finally{IDBObjectStore.prototype.add=save}
    return rejected
 })
 assert.ok(atomic)
 await p.reload();await p.waitForFunction(()=>loaded)
 await count(11);await checkSaved()
 console.log('PASS rollback after transaction abort')
 const recovered=await p.evaluate(async()=>{
    // Create a throwaway v1 database with a collection in localStorage.
    scope=':v1-test'
    const short=parseShared('https://vt.tiktok.com/AbC123/')[0]
    const before={...short,folder:1,locked:true,title:'original',added:3}
    localStorage.setItem('studio1'+scope,JSON.stringify({...emptyProfile(),lists:[{name:'a',ids:[],sources:[short.id]}]}))
    await new Promise((ok,fail)=>{
      const req=indexedDB.open('Likerx'+scope,1)
      req.onupgradeneeded=()=>{
        req.result.createObjectStore('posts',{keyPath:'id'}).add(before)
        req.result.createObjectStore('info').put(true,'migrated')
      }
      req.onsuccess=()=>{req.result.close();ok()}
      req.onerror=()=>fail(req.error)
    })
    let original=await storage.open()
    if(original[0].title!=='original'||state().lists[0].sources[0]!==short.id)return 'upgrade'
    const batch=start=>Array.from({length:1024},(_,i)=>{
      const id=String(7000000000000000000n+BigInt(i+start))
      return {id,url:'https://www.tiktok.com/share/video/'+id+'/',folder:-1,sources:{like:''},date:''}
    })
    const initial=batch(0)
    await storage.importRows(initial)
    // Resolve a short link, then check it cannot reappear from a packed page.
    const combined=mergeShort(initial[0],before)
    await storage.merge(short.id,combined)
    await storage.put({...initial[1],locked:true,folder:3,added:4},initial[1].id)
    const first=await storage.snapshot()
    if(first.rows.length!==1024||first.rows.some(r=>r.id===short.id))return 'stale short link'
    const add=IDBObjectStore.prototype.add
    let aborted=false
    IDBObjectStore.prototype.add=function(...args){
      if(this.name==='pages'&&args[1]===1)this.transaction.abort()
      return add.apply(this,args)
    }
    try{await storage.importRows(batch(2000),{...emptyProfile(),stars:[2]})}
    catch{aborted=true}finally{IDBObjectStore.prototype.add=add}
    if(!aborted||JSON.stringify(await storage.snapshot())!==JSON.stringify(first))return 'rollback'
    await storage.importRows(batch(2000))
    const b=await storage.snapshot()
    if(b.rows.length!==2048||!b.rows.some(r=>r.id===initial[1].id&&r.locked&&r.folder===3))return 'compaction'
    const parsed=parseLibraryCopy(JSON.stringify(b))
    const next=await storage.importRows(parsed.rows,parsed.profile)
    if(next.added.length||next.updated.length||state().lists.length!==1)return 'repeat'
    return 'ok'
 })
 assert.equal(recovered,'ok')
 console.log('PASS v1 upgrade, legacy collection, aliases, edits, failed + successful compaction, repeat')
 assert.equal(errors,0)
 assert.equal(blocked,0)
 console.log('PASS no page errors, no external or lookup requests')
}finally{
 if(ctx)await ctx.close()
 rmSync(path,{recursive:true,force:true})
}
