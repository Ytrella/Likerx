// Integration of the exact packaged assets, IndexedDB, restart and JS bridge.
// Native SAF/Keystore are replaced by an in-process document and a grant epoch.
// The optional input stays outside the repo. Never print document contents.
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {createRequire} from 'node:module'
import {mkdtempSync,readFileSync,rmSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
const {chromium}=createRequire(import.meta.url)('playwright')
const [apk,...args]=process.argv.slice(2)
const pilot=args[0]==='--pilot'?args[1]:null
const mp4=args[0]==='--mp4'
const overlay=mp4&&args.includes('--source-ui')
const share=args[0]==='--share'||mp4
const folder=args.includes('--folder'),archive=pilot||share?null:args.find(x=>x!=='--folder')
const root='https://appassets.androidplatform.net'
const profile=mkdtempSync(join(tmpdir(),'connect-check-'))
const zip=path=>execFileSync('unzip',['-p',apk,path],{maxBuffer:24000000})
const assets=new Map(execFileSync('unzip',['-Z1',apk],{encoding:'utf8'}).split('\n')
 .filter(p=>p.startsWith('assets/')&&!p.startsWith('assets/ai/')).map(p=>[p.slice(7),zip(p)]))
if(overlay){
 console.log('SOURCE UI ONLY: baseline APK with JS overrides, no native execution')
 for(const name of ['guide.js','analysis.js'])assets.set(name,readFileSync('android/'+name))
}
for(const path of ['engine','bridge','dot-contract','file-source'])assert.ok(assets.get(path+'.js').equals(readFileSync('connect/'+path+'.js')))
for(const name of ['library.js','ui.css','studio.js','app.js']){
 let expected=readFileSync('public/'+name,'utf8').replace('let page=-10,','let page=-3,')
 if(name==='library.js')expected=expected.replace('const r=records[i]\n','const r=records[i]\n   if(globalThis.lxHidden?.(r))continue\n')
 expected=expected.replace('for(const r of records){if(r.folder','for(const r of records){if(globalThis.lxHidden?.(r))continue;if(r.folder')
   .replace('records.filter(r=>r.folder<0)','records.filter(r=>r.folder<0&&!globalThis.lxHidden?.(r))')
 if(name==='ui.css')expected+=readFileSync('android/guide.css','utf8')
 if(overlay&&['ui.css','library.js'].includes(name))assets.set(name,Buffer.from(expected))
 assert.ok(assets.get(name).toString()===expected,name)
}
assert.ok(assets.get('availability.js').equals(readFileSync('android/availability.js')))
if(overlay)assets.set('intake.js',Buffer.from(readFileSync('public/intake.js','utf8').replaceAll('demo=!records.length','demo=false')))
assert.ok(assets.get('intake.js').toString()===readFileSync('public/intake.js','utf8').replaceAll('demo=!records.length','demo=false'))
assert.ok(assets.get('connect.js').equals(readFileSync('android/connect.js')))
assert.ok(![...assets.keys()].some(p=>/\.json$|\.zip$|fixture|benchmark|\.p12$|tests\//.test(p)))
const dex=zip('classes.dex')
for(const name of ['Lapp/likerx/local/LibraryActivity;','Lapp/likerx/local/DocumentSource;','Lapp/likerx/local/GrantStore;','onRenderProcessGone','AndroidKeyStore'])assert.ok(dex.includes(name))
const link=n=>'https://www.tiktok.com/share/video/'+(7000000000000000000n+BigInt(n))+'/'
let body=pilot||share?Buffer.alloc(0):archive?readFileSync(archive):Buffer.from(JSON.stringify({
 'Like List':Array.from({length:2050},(_,i)=>link(i)),'Favorite Videos':[link(2050)]
}))
const files=new Map()
const upgrade=args.indexOf('--upgrade')
const cardDir=upgrade>=0?args[upgrade+2]:null
let ctx,reads=0,errors=0,outside=0
async function open(epoch){
 ctx=await chromium.launchPersistentContext(profile,{executablePath:process.env.CHROMIUM||undefined,
   viewport:{width:390,height:815},isMobile:true,hasTouch:true,serviceWorkers:'block',
   args:['--disable-background-networking']})
 const p=ctx.pages()[0]
 p.setDefaultTimeout(15000)
 p.on('pageerror',e=>{errors++;console.log(e.name,e.stack?.split('\n')[1])})
 await p.addInitScript(({epoch,folder})=>{
   const now=Date.now
   window.delta=0
   Date.now=()=>now()+window.delta
   window.calls=[]
   window.LocalJobs={
     start:()=>{window.isPaused=false},
     retry:id=>{window.retried=id},
     seed:json=>{window.seedRows=JSON.parse(json)},
     pause:flag=>{window.isPaused=flag},
     poll:()=>JSON.stringify({total:window.seedRows?.filter(x=>x[1]).length||0,paused:!!window.isPaused,done:0,vectors:0,rows:[]})
   }
   window.LocalVideos={choose:ids=>{window.videoIds=ids.split('\n')}}
   window.Publication={external:url=>calls.push(['open',url]),play:(id,online)=>calls.push(['play',id,online]),choose:id=>calls.push(['pick',id])}
   window.epoch=epoch
   window.LocalSource={folder:()=>folder,grant:()=>window.epoch,manage:()=>{window.menuSeen=true}}
   window.chunks=[]
   window.LocalWriter={choose:()=>queueMicrotask(()=>window.backupTarget(true)),start:()=>true,
    append:x=>{window.chunks.push(x);return true},finish:()=>{window.saved=true;return true}}
 },{epoch,folder})
 await ctx.route('**/*',route=>{
   const u=new URL(route.request().url()),f=u.pathname.slice(1)||'index.html'
   if(u.origin!==root){outside++;return route.abort()}
   if(cardDir&&f.startsWith('public/')){
     const source=['card','card2'].map(n=>JSON.parse(readFileSync(join(cardDir,n)))).find(x=>x.id===f.split('/')[1])
     if(!source)return route.fulfill({json:{error:'HTTP 404'}})
     source.cover='data:image/jpeg;base64,'+readFileSync(join(cardDir,'cover')).toString('base64')
     if(source.caption)delete source.cover
     return route.fulfill({json:source})
   }
   if(f==='auth/status')return route.fulfill({json:{account:null,ready:false}})
   if(f==='connect/inbox')return route.fulfill({json:[...files.keys()]})
   if(f.startsWith('connect/inbox/')){
     const bytes=files.get(f.split('/').pop())
     reads++
     return bytes?route.fulfill({body:bytes,contentType:'application/octet-stream'}):route.fulfill({status:404})
   }
   if(f==='connect/document'){reads++;return route.fulfill({body,contentType:'application/octet-stream'})}
   if(!assets.has(f)){errors++;return route.abort()}
   const type=({html:'text/html; charset=utf-8',js:'application/javascript',css:'text/css',ttf:'font/ttf',webp:'image/webp',png:'image/png',webmanifest:'application/manifest+json'})[f.split('.').pop()]
   return route.fulfill({body:assets.get(f),contentType:type,headers:{'Content-Security-Policy':"default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; font-src 'self'; img-src 'self' data:; connect-src 'self'; media-src 'self'; frame-src 'none'; base-uri 'none'; form-action 'none'"}})
 })
 await p.goto(root+'/')
 await p.waitForFunction(()=>loaded&&window.connectPulse)
 return p
}
async function finished(p){
 await p.waitForFunction(()=>!demo&&records.length>1024)
 await p.evaluate(async()=>{
   const start=performance.now()
   for(;;){
     const stage=await storage.connect('document',false,s=>({reply:s?.stage}))
     if(stage==='idle')return
     if(performance.now()-start>12000)throw Error('Not idle: '+stage)
     await new Promise(requestAnimationFrame)
   }
 })
}
async function folderTest(){
 const a='a'.repeat(64),b='b'.repeat(64),c='c'.repeat(64),d='d'.repeat(64)
 const pulse=async(p,ms=0)=>p.evaluate(async ms=>{window.delta+=ms;await connectPulse('check')},ms)
 const until=async(p,predicate)=>{
   await p.waitForFunction(predicate)
 }
 files.set(a,Buffer.from('PKpartial'))
 let p=await open(123)
 await until(p,()=>document.querySelector('#demo').hidden)
 await p.waitForFunction(()=>window.connectPulse!==undefined)
 const state=()=>p.evaluate(()=>storage.connect('folder-receipts',false,s=>({reply:Object.keys(s?.entries||{}).length})))
 for(let i=0;i<100&&!await state();i++)await new Promise(r=>setTimeout(r,20))
 assert.equal(await state(),1)
 files.set(a,body)
 await pulse(p,31000)
 assert.equal(await p.evaluate(()=>records.length),0)
 await ctx.close();ctx=null
 p=await open(123)
 await pulse(p,66000)
 await finished(p)
 const counts=await p.evaluate(()=>[records.length,records.filter(x=>x.sources.like!=null).length,records.filter(x=>x.sources.favorite!=null).length])
 assert.equal(counts[0],archive?2475:2051)
 const before=reads
 await pulse(p)
 assert.equal(reads,before)
 files.set(b,body)
 files.set(c,Buffer.from('PKbroken'))
 files.set(d,Buffer.from(JSON.stringify({'Favorite Videos':[await p.evaluate(()=>records.find(x=>x.sources.favorite==null).url)]})))
 await p.evaluate(()=>connectPulse('folderChanged'))
 await pulse(p,31000)
 await until(p,()=>records.filter(x=>x.sources.favorite!=null).length=== (records.length===2475?27:2))
 assert.equal(await p.evaluate(()=>records.length),counts[0])
 await p.evaluate(async()=>{window.epoch=0;await connectPulse('drop')})
 assert.equal(await state(),0)
 assert.equal(outside+errors,0)
 console.log({counts,stable:true,reopen:true,duplicateSkipped:true,increment:1,revoked:true,errors,outside})
}
async function upgradeTest(){
 const current=new Map(assets),old=args[upgrade+1]
 assets.clear()
 for(const path of execFileSync('unzip',['-Z1',old],{encoding:'utf8'}).split('\n').filter(x=>x.startsWith('assets/')&&!x.startsWith('assets/ai/')))
   assets.set(path.slice(7),execFileSync('unzip',['-p',old,path]))
 let p=await open(123)
 await finished(p)
 await p.evaluate(async()=>{
   await updateRow(0,{...records[0],folder:4,title:'Manual',locked:true})
   await change(s=>{s.topic=1;s.lists.push({name:'A',ids:[],sources:[records[0].id]})})
 })
 await ctx.close();ctx=null
 assets.clear();for(const [k,v] of current)assets.set(k,v)
 p=await open(123)
 await p.evaluate(()=>{
   Publication.inspect=async(id,ticket)=>{
     const data=await fetch('/public/'+id).then(r=>r.json())
     lxAnswer(ticket,JSON.stringify({...data,state:'available'}))
   }
 })
 await finished(p)
 assert.ok(await p.evaluate(()=>records.length===2475&&state().topic===1&&state().lists[0].sources[0]===records[0].id&&records[0].locked))
 for(const name of ['home','feed','learn','profile','library'])await p.evaluate(name=>route(name),name)
 await p.evaluate(()=>libTab(3))
 assert.equal(await p.locator('main .item').count(),26)
 await p.locator('main .item').first().click()
 const button=name=>p.locator('dialog').getByRole('button',{name,exact:true})
 await button('Смотреть').click()
 await button('В TikTok').click()
 await button('Мой файл').click()
 assert.ok(await p.evaluate(()=>calls.length===3&&calls[0][1]===records[0].id&&calls[1][1]===records[0].url&&calls[2][1]===records[0].id))
 await p.evaluate(()=>{window.delta+=20000})
 await button('Проверить снова').click()
 await p.waitForFunction(()=>records[0].author&&records[0].cover)
 await p.evaluate(()=>edit(1))
 await p.evaluate(()=>{window.delta+=20000})
 await button('Проверить снова').click()
 await p.waitForFunction(()=>records[1].caption?.length>0)
 await p.reload();await p.waitForFunction(()=>loaded)
 assert.ok(await p.evaluate(()=>records[1].caption.length>0&&records[0].folder===4&&records[0].title==='Manual'&&records[0].cover.startsWith('data:image')&&state().lists.length===1))
 assert.equal(errors+outside,0)
 console.log('PASS upgrade with offline bridge real ZIP, 2475 rows, 26 favorites, 5 routes, controls, 2 metadata responses, persisted edits/profile')
}
try{
 if(share){
   assert.ok(assets.get('share.js').equals(readFileSync('android/share.js')))
   for(const cls of ['ShareQueue','ShareActivity','LinkKey'])assert.ok(dex.includes('Lapp/likerx/local/'+cls+';'))
   const current=new Map(assets)
   assets.clear()
   for(const path of execFileSync('unzip',['-Z1',args[1]],{encoding:'utf8'}).split('\n').filter(x=>x.startsWith('assets/')&&!x.startsWith('assets/ai/')))
     assets.set(path.slice(7),execFileSync('unzip',['-p',args[1],path]))
   const first=await open(0)
   await first.evaluate(async raw=>{
     const rows=parseBackup(raw)
     rows[0].locked=true
     rows[0].folder=4
     await storage.importRows(rows)
     await change(s=>s.lists.push({name:'QA',ids:[],sources:[rows[0].id]}))
   },readFileSync(args[2],'utf8'))
   const backup=mp4?await first.evaluate(async()=>JSON.stringify(await storage.snapshot())):null
   await ctx.close();ctx=null
   if(backup)rmSync(profile,{recursive:true,force:true})
   assets.clear();for(const [k,v] of current)assets.set(k,v)
   const p=await open(0)
   if(mp4){
     assert.ok(assets.get('local.js').equals(readFileSync('android/local.js')))
     for(const cls of ['VideoFolder','Mp4Batch'])assert.ok(dex.includes('Lapp/likerx/local/'+cls+';'))
     assert.ok(assets.get('analysis.js').equals(readFileSync('android/analysis.js')))
     await p.getByRole('button',{name:'ИИ и результаты',exact:true}).click()
     await p.getByRole('button',{name:'Диагностика просмотра'}).click()
     await p.getByRole('button',{name:'К обработке ИИ'}).click()
     await p.getByRole('button',{name:'Закрыть',exact:true}).click()
     await p.getByRole('button',{name:'Восстановить JSON'}).click()
     await p.getByLabel('Копия Likerx').setInputFiles({name:'backup.json',mimeType:'application/json',buffer:Buffer.from(backup)})
     await p.locator('#result button').first().click()
     await p.waitForFunction(()=>window.seedRows?.length===2475)
     assert.equal(await p.evaluate(()=>seedRows.filter(x=>x[1]).length),30)
     const click=name=>p.getByRole('button',{name,exact:true}).click()
     await p.waitForFunction(()=>document.querySelector('.lxCounts')?.textContent.includes('2475'))
     for(const tab of [-15,-14,0,-20,-2,-1,-3]){
       await p.evaluate(n=>go(n),tab)
       const entry=p.getByRole('button',{name:'ИИ и результаты',exact:true})
       assert.equal(await entry.count(),1)
       const rect=await entry.boundingBox()
       assert.ok(rect&&rect.y>=0&&rect.y+rect.height<=815&&rect.width>80)
       await entry.click()
       await p.locator('#aiPanel').waitFor({state:'visible'})
       await click('Закрыть')
     }
     await click('ИИ и результаты')
     await click('Пауза')
     await p.waitForFunction(()=>window.isPaused)
     await click('Продолжить ИИ')
     await p.waitForFunction(()=>!window.isPaused)
     await click('Закрыть')
     await p.evaluate(async()=>{window.initial=JSON.stringify(await storage.snapshot())})
     await click('Добавить MP4')
     await click('Выбрать папку MP4')
     const result=await p.evaluate(async()=>{
       const copy=await storage.snapshot()
       const ids=copy.rows.filter(r=>/^[0-9]{5,24}$/.test(r.id)).map(r=>r.id)
       return [ids.length,new Set(videoIds).size,ids.every(id=>videoIds.includes(id)),initial===JSON.stringify(copy),
         copy.rows[0].folder===4&&copy.rows[0].locked&&copy.profile.lists[0].sources.includes(copy.rows[0].id)]
     })
     assert.deepEqual(result,[2475,2475,true,true,true])
     await p.evaluate(()=>edit(0))
     await click('Выбрать MP4')
     await click('В TikTok')
     assert.ok(await p.evaluate(()=>calls[0][0]==='pick'&&calls[0][1]===records[0].id&&calls[1][1].includes(records[0].id)))
     await p.evaluate(()=>lxInventory({[records[0].id]:'ready'}))
     await click('Смотреть')
     assert.ok(await p.evaluate(()=>calls.at(-1)[0]==='play'&&calls.at(-1)[1]===records[0].id&&calls.at(-1)[2]===false))
     await click('Результаты ИИ')
     await click('Запустить ИИ')
     assert.ok(await p.evaluate(()=>retried===records[0].id&&document.querySelector('#postPanel').innerText.includes('поставлен в очередь')))
     // A completed result can already be waiting when the user requests a retry.
     await p.evaluate(()=>{
       window.response={id:retried,phase:3,token:'previous',indexed:true}
       LocalJobs.poll=()=>{window.reads=(window.reads||0)+1;return JSON.stringify({total:1,done:1,vectors:1,rows:response?[response]:[]})}
       LocalJobs.ack=t=>{window.acked=t;window.response=null}
     })
     await p.waitForFunction(()=>window.reads>0)
     assert.ok(await p.evaluate(()=>redo.has(retried)&&!window.acked))
     await p.evaluate(()=>{response.token='new';lxRetried(retried,true)})
     await p.waitForFunction(()=>window.acked==='new'&&!redo.has(retried))
     assert.ok(await p.evaluate(async()=>{
       const record=(await storage.snapshot()).rows.find(r=>r.id===retried)
       return record.indexed&&record.locked&&record.folder===4
     }))
     await p.evaluate(()=>lxInventory({[records[0].id]:'lost'}))
     await click('К публикации')
     assert.ok(await p.evaluate(()=>document.querySelector('#postPanel').innerText.includes('доступ отозван')))
     await click('Закрыть')
     await click('ИИ и результаты')
     await click('Результаты ИИ')
     await p.locator('dialog .lxItem').first().click()
     for(const section of ['Категория','OCR','Русская речь','Поиск по смыслу'])assert.ok((await p.locator('#postPanel').innerText()).includes(section))
     await click('Закрыть')
     const photos=await p.evaluate(()=>records.filter(r=>r.cover?.startsWith('data:')).length)
     assert.equal(photos,31)
     await p.locator('.lxCounts button').last().click()
     await p.waitForFunction(()=>Array.from(document.querySelectorAll('dialog .lxItem img')).filter(x=>x.naturalWidth>0).length>=1)
     await p.locator('dialog .lxItem').first().click()
     await p.waitForFunction(()=>document.querySelector('.lxCover')?.naturalWidth>0)
     await click('Результаты ИИ')
     assert.ok((await p.locator('#postPanel').innerText()).includes('Поиск по смыслу'))
     await click('Закрыть')
     await p.getByLabel('Поиск',{exact:true}).click()
     await p.locator('#q').fill('книг')
     assert.ok(await p.locator('#lxHint').isVisible())
     assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
     assert.equal(errors+outside,0)
     console.log('PASS offline: JSON transfer, playback dispatch, retry, lost grant, 30 captions, pause/resume, library unchanged, folder ID bridge, missing source, external ID, cover decode, results and search',result)
   }else{
   await p.evaluate(async()=>{
     const before=await storage.snapshot()
     const r=before.rows[0]
     const q=[['1',r.url,Date.now()],['2','https://vm.tiktok.com/AbC123/',Date.now()]]
     sessionStorage.setItem('inbox',JSON.stringify(q))
     sessionStorage.setItem('previous',JSON.stringify({id:r.id,count:before.count,sources:r.sources}))
   })
   await p.addInitScript(()=>{
     window.LocalShares={peek:()=>sessionStorage.inbox,ack:ids=>{
       window.received=JSON.parse(ids)
       if(!sessionStorage.replay)return false
       sessionStorage.inbox='[]';return true
     }}
     window.addEventListener('DOMContentLoaded',()=>{
       Publication.resolveShare=url=>{window.pendingShare='short:'+url}
     })
   })
   await p.reload()
   await p.waitForFunction(()=>window.received?.length===2)
   assert.ok(await p.evaluate(async()=>{sessionStorage.replay='1';return (await storage.snapshot()).count===JSON.parse(sessionStorage.previous).count+1}))
   await p.reload()
   await p.waitForFunction(()=>window.pendingShare&&sessionStorage.inbox==='[]')
   await p.evaluate(async()=>{
     const {id}=JSON.parse(sessionStorage.previous)
     await change(s=>s.lists.push({name:'Alias',ids:[],sources:[pendingShare]}))
     await lxResolved(pendingShare,records.find(r=>r.id===id).url,0)
   })
   await p.reload()
   await p.waitForFunction(()=>loaded)
   const ok=await p.evaluate(async()=>{
     const {id,count,sources}=JSON.parse(sessionStorage.previous)
     const copy=parseLibraryCopy(JSON.stringify(await storage.snapshot()))
     const r=copy.rows.find(row=>row.id===id)
     return copy.rows.length===count&&r.locked&&r.folder===4&&r.sources.share&&
       Object.entries(sources||{}).every(([k,v])=>r.sources[k]===v)&&
       copy.profile.lists.some(l=>l.sources.includes(id))&&copy.profile.lists.some(l=>l.sources.includes(r.aliases[0]))
   })
   assert.equal(ok,true);assert.equal(errors+outside,0)
   console.log('PASS offline 0.6 -> 0.7, interrupted ACK, replay, alias merge, sources, locked folder, collections and backup')
   }
 }else if(pilot){
   const read=name=>JSON.parse(readFileSync(join(pilot,name)))
   const p=await open(0)
   await p.evaluate(async ({rows,data})=>{
     records=(await storage.importRows(rows)).rows
     demo=false
     render()
     window.tested=[]
     const later=window.setTimeout
     window.setTimeout=(fn,ms,...a)=>later(fn,ms>=1500&&ms<30000?30:ms,...a)
     Publication.inspect=(id,ticket)=>{
       tested.push(id)
       window.delta+=20000
       const answer=data.find(d=>d.id===id)||{id,state:'unchecked'}
       later(()=>window.lxAnswer(ticket,JSON.stringify(answer)),0)
     }
     window.lxSchedule()
   },{rows:read('rows'),data:read('data')})
   await p.waitForFunction(()=>records.filter(r=>r.availability).length===10)
   assert.deepEqual(await p.evaluate(()=>[tested.length,new Set(tested).size]),[10,10])
   await p.reload()
   await p.waitForFunction(()=>loaded)
   const counts=await p.evaluate(async()=>{
     const x=(await storage.snapshot()).rows
     unavailable()
     return [x.length,selectRows(records,-3).length,main.querySelectorAll('.item').length,x.map(r=>r.availability.state).sort()]
   })
   assert.deepEqual(counts,[10,7,3,[...Array(4).fill('available'),'missing','private','private',...Array(3).fill('unchecked')]])
   assert.equal(errors+outside,0)
   console.log('Offline bridge replay, restart, stored/visible/hidden',counts)
 }else if(upgrade>=0)await upgradeTest()
 else if(folder)await folderTest()
 else{
 let p=await open(0)
 assert.equal(reads,0)
 const btn=p.locator('header .import')
 await btn.click()
 await p.locator('dialog input[type=file]').first().waitFor()
 await p.evaluate(()=>dlg.close())
 const r=await btn.boundingBox()
 await p.mouse.move(r.x+r.width/2,r.y+r.height/2)
 await p.mouse.down()
 await p.waitForFunction(()=>window.menuSeen)
 await p.mouse.up()
 assert.equal(await p.locator('dialog').isVisible(),false)
 const partial=await p.evaluate(async()=>{
   await window.connectPulse()
   window.epoch=123
   const provider=LikerxFileSource({grant:()=>window.epoch,open:async()=>{
     const file=await (await fetch('/connect/document')).blob()
     return new File([file],(await file.slice(0,2).text())==='PK'?'export.zip':'export.json')
   }})
   const core=LikerxConnect.create({transaction:storage.connect,library:LikerxBridge.bridge(storage.connect)})
   const h=core.register('document',provider)
   const out=await h.run({steps:2})
   return [out.stage,out.progress.added,(await storage.snapshot()).rows.length]
 })
 assert.deepEqual(partial,['scan',1024,1024])
 await ctx.close();ctx=null
 p=await open(123)
 await finished(p)
 const counts=await p.evaluate(()=>[records.length,new Set(records.map(x=>x.id)).size,
    records.filter(x=>x.sources.like!=null).length,records.filter(x=>x.sources.favorite!=null).length])
 assert.equal(counts[0],counts[1])
 assert.ok(counts[0]>1024)
 if(!archive)assert.deepEqual(counts,[2051,2051,2050,1])
 await p.evaluate(async()=>{
   const r=records.find(r=>r.sources.like!=null&&r.sources.favorite==null)
   const idx=records.indexOf(r)
   window.selected=r.id
   await updateRow(idx,{...r,locked:true,folder:4,title:'Manual'})
   await change(v=>v.lists.push({name:'A',ids:[],sources:[r.id]},{name:'B',ids:[],sources:[r.id]}))
   await window.connectPulse('check')
 })
 const stats=await p.evaluate(()=>storage.connect('document',false,s=>({reply:s.progress})))
 assert.equal(stats.received,0)
 const single=await p.evaluate(()=>records.find(x=>x.id===window.selected).url)
 body=Buffer.from(JSON.stringify({'Favorite Videos':[single]}))
 await p.evaluate(()=>window.connectPulse('check'))
 await finished(p)
 const changed=await p.evaluate(async()=>{
   const row=records.find(x=>x.id===window.selected)
   const stat=await storage.connect('document',false,s=>({reply:s.progress}))
   return [row.sources.favorite!=null,row.sources.like!=null,row.locked,row.folder,row.title,stat.changed,stat.favorites]
 })
 assert.deepEqual(changed,[true,true,true,4,'Manual',1,1])
 await ctx.close();ctx=null
 p=await open(123)
 await finished(p)
 await p.evaluate(()=>exportCopy())
 await p.waitForFunction(()=>window.saved)
 const copy=JSON.parse(Buffer.concat((await p.evaluate(()=>window.chunks)).map(x=>Buffer.from(x,'base64'))).toString())
 assert.equal(copy.count,counts[0])
 assert.ok(copy.rows.every(x=>!x._cx))
 const manual=copy.rows.find(x=>x.title==='Manual')
 assert.ok(manual?.locked&&manual.folder===4&&manual.sources.favorite!=null)
 assert.ok(copy.profile.lists.length===2&&copy.profile.lists.every(x=>x.sources.includes(manual.id)))
 const disconnected=await p.evaluate(async()=>{
   window.epoch=0
   await connectPulse('drop')
   return storage.connect('document',false,s=>({reply:s===undefined}))
 })
 assert.equal(disconnected,true)
 // Inject failure after the checkpoint and first write are both scheduled
 // in real IndexedDB. The UI profile and previous projection must survive.
 const rollback=await p.evaluate(async()=>{
   const [a,b]=records.slice(0,2)
   let aborted=false
   try{
     await storage.connect('atomic',true,()=>({
       state:{checkpoint:1},writes:[{...a,title:'rollback'}, {...b,unsupported:()=>{}}]
     }))
   }catch{aborted=true}
   const unchanged=await storage.connect('atomic',true,(s,rows)=>({
     reply:!s&&rows.find(x=>x.id===a.id).title===a.title
   }))
   return aborted&&unchanged
 })
 assert.equal(rollback,true)
 // Explicit Android re-grant, then an edit based on an already open card.
 const prior=await p.evaluate(()=>{
   const previous=records.find(x=>x.sources.favorite==null)
   window.previous=previous
   return previous.url
 })
 body=Buffer.from(JSON.stringify({'Favorite Videos':[prior]}))
 const picked=await p.evaluate(async()=>{
   window.epoch=456
   await connectPulse('picked')
   const base=window.previous
   const updated=await storage.put({...base,folder:5,locked:true},base.id,base)
   return updated.folder===5&&updated.sources.favorite!=null&&state().lists.length===2
 })
 assert.equal(picked,true)
 assert.equal(errors,0);assert.equal(outside,0)
 console.log({initial:partial[1],total:counts[0],unique:counts[1],likes:counts[2],favorites:counts[3],
   reads,repeat:stats.received,increment:changed[5],manual:true,collections:2,copySanitized:true,disconnected,rollback,picked,errors,outside})
 }
}finally{if(ctx)await ctx.close();rmSync(profile,{recursive:true,force:true})}
