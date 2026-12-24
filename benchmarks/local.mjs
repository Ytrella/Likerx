// Synthetic data exists only in temporary test contexts, never in the app.
import {createRequire} from 'node:module'
import {readFileSync,writeFileSync} from 'node:fs'
import {resolve} from 'node:path'
import {pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
const {chromium}=createRequire(import.meta.url)('playwright')
const {default:worker}=await import(pathToFileURL(resolve('dist/server/index.js')))
const host='https://bench.test'
const sizes=process.env.SIZES?.split(',').map(Number)||[1000,10000,25000,100000]
const repeat=Number(process.env.REPEAT||1),summary=[]
const round=n=>Math.round(n*10)/10
async function measure(n){
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM||undefined,
  args:['--disable-background-networking','--enable-precise-memory-info','--js-flags=--expose-gc']})
 const monitor=await browser.newBrowserCDPSession()
 let blocked=0,errors=0
 async function page(){
   const ctx=await browser.newContext({viewport:{width:390,height:815},isMobile:true,hasTouch:true,serviceWorkers:'block'})
   await ctx.route('**/*',async r=>{
     const url=new URL(r.request().url())
     if(url.origin!==host||r.request().method()!=='GET'||(!['/','/auth/status'].includes(url.pathname)&&!/^\/[a-z0-9._-]+$/i.test(url.pathname))){
       blocked++;return r.abort()
     }
     const resp=await worker.fetch(new Request(url),{})
     await r.fulfill({status:resp.status,headers:Object.fromEntries(resp.headers),body:Buffer.from(await resp.arrayBuffer())})
   })
   const p=await ctx.newPage()
   p.on('dialog',async d=>{errors++;await d.dismiss()})
   p.on('pageerror',err=>{errors++;console.error(err.message)})
   await p.goto(host);await p.waitForFunction(()=>loaded)
   return p
 }
 // Linux per-renderer high water mark includes native Blink/V8 memory.
 async function rss(){
   const {processInfo}=await monitor.send('SystemInfo.getProcessInfo')
   const high=processInfo.filter(p=>p.type==='renderer').map(({id})=>{
     try{return Number(readFileSync('/proc/'+id+'/status','utf8').match(/^VmHWM:\s*(\d+)/m)?.[1])||0}catch{return 0}
   })
   return round(Math.max(0,...high)/1024)
 }
 try{
   const p=await page()
   const metrics=await p.evaluate(async n=>{
    function fixture(extra=false){
      const items=Array.from({length:n},(_,i)=>({date:'2025-01-02 12:00:00',link:'https://www.tiktok.com/share/video/'+(7000000000000000000n+BigInt(i))+'/'}))
      const data={'Like List':{ItemFavoriteList:items},'Favorite Videos':{FavoriteVideoList:items.filter((_,i)=>!(i%10)||(extra&&i===1))}}
      return new File([JSON.stringify(data)],'user_data_tiktok.json')
    }
    const now=()=>performance.now()
    const file=fixture()
    async function run(first,file){
      importBox()
      const el=dlg.querySelector('input'),transfer=new DataTransfer()
      transfer.items.add(file);el.files=transfer.files
      const t=now()
      await readFile(el)
      const before=now(),button=$('#result button')
      if(first!==!!button)throw Error('Incorrect preview: '+$('#result').textContent.slice(0,100))
      if(button){
        $('#result input[type=checkbox]').click()
        await button.onclick()
      }else dlg.close()
      void document.body.offsetHeight
      if(records.length!==n||demo)throw Error('Unexpected count')
      return {ms:now()-t,parseMs:before-t}
    }
    gc()
    const result=await run(true,file)
    await updateRow(0,{...records[0],locked:true,folder:0,checked:true,books:[{name:'T',author:'A',genre:'G',stage:'Читаю'}]})
    await updateRow(1,{...records[1],locked:true,folder:4,title:'M',author:'B',duration:17,caption:'S'})
    await change(v=>{
      v.lists=[{name:'A',sources:records.filter((_,i)=>!(i%8)).map(r=>r.id),ids:[]},{name:'B',sources:[records[0].id,records[1].id],ids:[]}]
      v.stars=[0];v.done=[0];v.follows=[0];v.topic=0
    })
    const sync=await run(false,file)
    const changed=await run(true,fixture(true))
    if(records[1].sources.favorite==null)throw Error('Missing new favorite')
    openFind()
    const times=[]
    for(let k=0;k<4;k++)for(const query of [records[n-1].id,'избранное','нет-совпадений','лайк 2025','техника 999']){
      const t=now();q.value=query;q.oninput();void main.offsetHeight;times.push(now()-t)
      if(query===records[n-1].id&&main.querySelectorAll('.item').length!==1)throw Error('ID search')
    }
    const cold=times.shift()
    times.sort((a,b)=>a-b)
    const t=now();route('sets');void main.offsetHeight
    const setsMs=now()-t
    gc()
    return {importMs:result.ms,previewMs:result.parseMs,repeatMs:sync.ms,updateMs:changed.ms,firstSearchMs:cold,
      searchMedianMs:times[9],searchP95Ms:times[18],setsMs,heapMiB:performance.memory.usedJSHeapSize/1048576}
   },n)
   metrics.peakMiB=await rss()
   const inspect=async x=>x.evaluate(n=>{
    const v=state()
    return {
     count:records.length===n&&!demo,
     ids:records.every((r,i)=>r.id===String(7000000000000000000n+BigInt(i))),
     flags:records.every((r,i)=>r.sources.like==='2025-01-02 12:00:00'&&((!(i%10)||i===1)===(r.sources.favorite!=null))),
     manual:records[0].locked&&records[0].folder===0&&records[0].books[0].stage==='Читаю'&&records[1].folder===4&&records[1].title==='M'&&records[1].duration===17,
     lists:v.lists.length===2&&v.lists[0].name==='A'&&v.lists[0].sources.length===n/8&&v.lists[0].sources.every((id,i)=>records[i*8].id===id)&&selectedImports(v.lists[1]).join(',')==='0,1',
     saved:v.stars.join()==='0'&&v.done.join()==='0'&&v.follows.join()==='0'&&v.topic===0,
     added:records[0].added
    }
   },n)
   const source=await inspect(p)
   assert.ok(Object.values(source).every(Boolean))
   await p.evaluate(()=>importBox())
   const download=p.waitForEvent('download',{timeout:90000})
   metrics.exportMs=await p.evaluate(async()=>{const t=performance.now();await exportCopy();return performance.now()-t})
   const d=await download,filename=await d.path()
   metrics.copyMiB=(await import('node:fs')).statSync(filename).size/1048576
   const dest=await page()
   await dest.evaluate(()=>{
     importBox()
     const el=dlg.querySelectorAll('input[type=file]')[1]
     el.onchange=async()=>{
       const t=performance.now()
       await readFile(el,true)
       const btn=$('#result button')
       if(!btn)throw Error($('#result').textContent.slice(0,100))
       await btn.onclick()
       window.restoreTime=performance.now()-t
     }
   })
   await dest.locator('dialog input[type=file]').nth(1).setInputFiles(filename)
   await dest.waitForFunction(()=>window.restoreTime!=null,null,{timeout:120000})
   metrics.restoreMs=await dest.evaluate(()=>window.restoreTime)
   await dest.reload();await dest.waitForFunction(()=>loaded)
   const restored=await inspect(dest)
   metrics.fullPeakMiB=await rss()
   const lost=Object.keys(source).filter(k=>source[k]!==restored[k])
   assert.equal(blocked+errors,0)
   if(!process.env.BASELINE)assert.deepEqual(lost,[])
   return {n,...Object.fromEntries(Object.entries(metrics).map(([k,v])=>[k,round(v)])),lost}
 }finally{await browser.close()}
}
for(let i=0;i<repeat;i++)for(const n of sizes){
 const result=await measure(n)
 console.log(JSON.stringify(result))
 summary.push(result)
 if(process.env.OUTPUT)writeFileSync(process.env.OUTPUT,JSON.stringify(summary,null,2)+'\n')
}
