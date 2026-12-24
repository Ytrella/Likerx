// Additional stress case. Synthetic technical values stay in ephemeral profiles.
// Every item has metadata, a manual folder and a membership. No media or network.
import {createRequire} from 'node:module'
import {readFileSync,statSync} from 'node:fs'
import {strict as assert} from 'node:assert'
import worker from '../dist/server/index.js'
const {chromium}=createRequire(import.meta.url)('playwright')
const n=100000
const browser=await chromium.launch({executablePath:process.env.CHROMIUM||undefined,
  args:['--disable-background-networking','--enable-precise-memory-info','--js-flags=--expose-gc']})
let errors=0
async function page(){
 const ctx=await browser.newContext({viewport:{width:390,height:815},isMobile:true,serviceWorkers:'block'})
 const p=await ctx.newPage()
 p.setDefaultTimeout(90000)
 await ctx.route('**/*',async r=>{
   const url=new URL(r.request().url())
   if(url.origin!=='https://bench.test'||r.request().method()!=='GET'||(!['/','/auth/status'].includes(url.pathname)&&!/^\/[a-z0-9._-]+$/i.test(url.pathname))){
     errors++;return r.abort()
   }
   const resp=await worker.fetch(new Request(url),{})
   await r.fulfill({status:resp.status,headers:Object.fromEntries(resp.headers),body:Buffer.from(await resp.arrayBuffer())})
 })
 p.on('dialog',async d=>{errors++;console.error(d.message());await d.dismiss()})
 p.on('pageerror',err=>{errors++;console.error(err.message)})
 await p.addInitScript(()=>{
   const id=i=>String(7000000000000000000n+BigInt(i))
   window.entry=i=>{
     const title='X'+i,folder=i%13
     return {id:id(i),url:'https://www.tiktok.com/share/video/'+id(i)+'/',date:'2025-02-01',
       folder,locked:true,checked:true,title,author:'A'+i,duration:i%90+1,caption:('т'+i+' ').repeat(8).trim(),
       added:1000000-i,sources:{like:'2025-02-01',...(i%5?{}:{favorite:''})},
       ...(folder?{}:{books:[{name:title,author:'A'+i,genre:'G',stage:'Читаю'}]})}
   }
 })
 await p.goto('https://bench.test/');await p.waitForFunction(()=>loaded)
 return p
}
async function peak(){
 const monitor=await browser.newBrowserCDPSession()
 const {processInfo}=await monitor.send('SystemInfo.getProcessInfo')
 return Math.round(Math.max(...processInfo.filter(p=>p.type==='renderer').map(({id})=>{
   try{return Number(readFileSync('/proc/'+id+'/status','utf8').match(/^VmHWM:\s*(\d+)/m)?.[1])||0}catch{return 0}
 }))/1024)
}
try{
 const original=await page()
 await original.evaluate(async n=>{
   const rows=Array.from({length:n},(_,i)=>entry(i))
   const lists=[{name:'ALL',ids:[],sources:rows.map(r=>r.id)},
                {name:'ODD',ids:[],sources:rows.filter((_,i)=>i%2).map(r=>r.id)}]
   await storage.importRows(rows,{...emptyProfile(),lists})
 },n)
 const dl=original.waitForEvent('download')
 const exportMs=await original.evaluate(async()=>{
   gc();const t=performance.now();await exportCopy();return performance.now()-t
 })
 const filename=await (await dl).path(),bytes=statSync(filename).size
 const dest=await page()
 await dest.evaluate(()=>{
    importBox()
    const file=dlg.querySelectorAll('input[type=file]')[1]
    file.onchange=async()=>{
      const t=performance.now()
      await readFile(file,true)
      const btn=$('#result button')
      if(!btn)throw Error('Missing restore action')
      await btn.onclick()
      window.restoreMs=performance.now()-t
    }
 })
 await dest.locator('dialog input[type=file]').nth(1).setInputFiles(filename)
 await dest.waitForFunction(()=>window.restoreMs!=null)
 const restoreMs=await dest.evaluate(()=>window.restoreMs)
 await dest.reload();await dest.waitForFunction(()=>loaded)
 const result=await dest.evaluate(n=>{
    const {lists}=state()
    const valid=records.length===n&&records.every((r,i)=>{
      const expected=entry(i)
      return Object.keys(expected).every(k=>JSON.stringify(r[k])===JSON.stringify(expected[k]))&&
        lists[0].sources[i]===r.id&&(!(i%2)||lists[1].sources[(i-1)/2]===r.id)
    })
    if(!valid||lists.length!==2||lists[0].sources.length!==n||lists[1].sources.length!==n/2)throw Error('Restore mismatch')
    openFind()
    const times=[]
    for(let i=0;i<11;i++){
      const t=performance.now()
      q.value='т'+(n-1-i)
      q.oninput()
      void main.offsetHeight
      times.push(performance.now()-t)
      if(main.querySelectorAll('.item').length!==1)throw Error('Search mismatch')
    }
    const firstSearchMs=times.shift()
    times.sort((a,b)=>a-b)
    gc()
    return {firstSearchMs,searchMedianMs:(times[4]+times[5])/2,heapMiB:performance.memory.usedJSHeapSize/1048576}
 },n)
 const maxRendererMiB=await peak()
 assert.equal(errors,0)
 console.log(JSON.stringify({n,bytes,exportMs,restoreMs,...result,maxRendererMiB,checked:n,collectionLinks:150000,errors}))
}finally{await browser.close()}
