// Exercise shipped APK assets with the platform file writer replaced by an
// in-memory receiver. This is not a test of Android's DocumentsUI.
import {execFileSync} from 'node:child_process'
import {createRequire} from 'node:module'
import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
const {chromium}=createRequire(import.meta.url)('playwright')
const apk=process.argv[2]
const extract=path=>execFileSync('unzip',['-p',apk,'assets/'+path])
const files=new Set(execFileSync('unzip',['-Z1',apk],{encoding:'utf8'}).split('\n'))
assert.ok(![...files].some(p=>/seed|\.zip$|\.json$|\.p12$|fixture|benchmark/i.test(p)))
for(const file of ['library.js','studio.js','ui.css','import.js'])assert.ok(extract(file).equals(readFileSync('public/'+file)))
const browser=await chromium.launch({executablePath:process.env.CHROMIUM||undefined})
let invalid=0
async function open(){
 const ctx=await browser.newContext({viewport:{width:360,height:800},isMobile:true,hasTouch:true})
 const p=await ctx.newPage()
 p.setDefaultTimeout(7500)
 p.on('pageerror',err=>{invalid++;console.error(err.message)})
 await p.addInitScript(()=>{
   window.chunks=[]
   window.LocalWriter={
     choose:()=>queueMicrotask(()=>window.backupTarget(true)),
     start:n=>{window.expected=n;return true},
     append:part=>{window.chunks.push(part);return true},
     finish:()=>{window.saved=true;return true}
   }
 })
 await p.route('**/*',async r=>{
   const u=new URL(r.request().url()),path=u.pathname==='/'?'index.html':u.pathname.slice(1)
   if(u.origin!=='https://appassets.androidplatform.net'){invalid++;return r.abort()}
   if(path==='auth/status')return r.fulfill({json:{account:null,ready:false}})
   if(!files.has('assets/'+path)){invalid++;return r.abort()}
   const type=({html:'text/html; charset=utf-8',js:'application/javascript',css:'text/css',ttf:'font/ttf',png:'image/png',webp:'image/webp'})[path.split('.').pop()]||'application/octet-stream'
   await r.fulfill({contentType:type,body:extract(path)})
 })
 await p.goto('https://appassets.androidplatform.net/')
 await p.waitForFunction(()=>loaded)
 assert.ok(await p.evaluate(()=>!demo&&!records.length))
 return p
}
async function load(p,buffer,backup=false){
 await p.locator('header .import').click()
 await p.locator('dialog input[type=file]').nth(backup?1:0).setInputFiles({name:backup?'Likerx.json':'user_data_tiktok.json',mimeType:'application/json',buffer})
 if(!backup)await p.locator('#result input[type=checkbox]').check()
 await p.locator('#result button').click()
 await p.locator('dialog').waitFor({state:'hidden'})
}
try{
 const original=await open()
 const rows=Array.from({length:2048},(_,i)=>({date:'2025-01-02',link:'https://www.tiktok.com/share/video/'+(7000000000000000000n+BigInt(i))+'/'}))
 await load(original,Buffer.from(JSON.stringify({'Like List':{ItemFavoriteList:rows}})))
 await original.evaluate(async()=>{await change(v=>v.lists.push({name:'A',ids:[],sources:[records[0].id]}))})
 await original.locator('header .import').click()
 await original.locator('dialog summary').click()
 await original.getByText('Скачать копию',{exact:true}).click()
 await original.waitForFunction(()=>window.saved)
 const {chunks,expected}=await original.evaluate(()=>({chunks,expected}))
 const copy=Buffer.concat(chunks.map(part=>Buffer.from(part,'base64')))
 assert.ok(chunks.length>1);assert.equal(copy.length,expected)
 assert.equal(JSON.parse(copy).count,2048)
 const dest=await open()
 await load(dest,copy,true)
 await dest.reload();await dest.waitForFunction(()=>loaded)
 assert.ok(await dest.evaluate(()=>records.length===2048&&selectedImports(state().lists[0])[0]===0))
 assert.equal(invalid,0)
 console.log('PASS APK assets, isolated empty library, JSON import, '+chunks.length+' chunks, full restore, reload, no external traffic')
}finally{await browser.close()}
