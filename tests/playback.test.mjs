import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
const code=readFileSync('public/playback.js','utf8')
function setup(){
 let receive,t=0
 const win={addEventListener:(k,fn)=>receive=fn,removeEventListener:(k,fn)=>{if(fn===receive)receive=null}}
 const f={contentWindow:{}},events=[]
 const api=Function('window',code+';return {trackTikTok,monitorOriginal}')(win)
 const send=(type,value,origin='https://www.tiktok.com',source=f.contentWindow)=>receive?.({origin,source,data:{'x-tiktok-player':true,type,value}})
 const start=()=>api.trackTikTok(f,(name,n)=>events.push([name,n]),()=>t)
 return {start,send,events,tick:()=>t+=1000,f,api}
}
test('Real playback needs advancing time, correct origin, source and playing state',()=>{
 const {start,send,events,tick}=setup(),stop=start()
 send('onPlayerReady')
 send('onStateChange',1,'https://www.tiktok.com.invalid')
 send('onStateChange',1,undefined,{})
 const time=n=>{tick();send('onCurrentTime',{currentTime:n})}
 time(0);time(1);time(2)
 assert.equal(events.length,1)
 send('onStateChange',1)
 time(0);time(12);time(13)
 assert(!events.some(([k])=>k==='verified'))
 time(14);time(15)
 assert.equal(events.filter(([k])=>k==='verified').length,1)
 stop();send('onPlayerError',{errorCode:2005})
 assert.equal(events.at(-1)[0],'verified')
})
test('Ready followed by quota failure must not count as playback',()=>{
 const {start,send,events,tick}=setup();start()
 send('onPlayerReady');send('onPlayerError',{errorCode:2005})
 for(let currentTime=0;currentTime<4;currentTime++){tick();send('onCurrentTime',{currentTime})}
 assert.deepEqual(events,[['ready',undefined],['error',2005]])
})
test('One quota error stops the next embed request and offers local video',()=>{
 let listener,button,revoked,picker
 const win={addEventListener:(k,cb)=>listener=cb,removeEventListener:()=>listener=null}
 const doc={createElement(tag){const el={style:{}};if(tag==='input')picker=el;return el}}
 const urls={createObjectURL:()=> 'blob:local',revokeObjectURL:v=>revoked=v}
 const api=Function('window','document','URL',code+';return monitorOriginal')(win,doc,urls)
 function open(){
  const slot={contentWindow:{},replaceWith(el){this.video=el}},footer={append(el){button=el}},label={}
  const dlg={dataset:{},querySelector:k=>k.includes('small')?label:k.includes('playerfoot')?footer:slot}
  return {slot,close:api(dlg,'12345','guest')}
 }
 const one=open()
 listener({origin:'https://www.tiktok.com',source:one.slot.contentWindow,data:{'x-tiktok-player':true,type:'onPlayerError',value:{errorCode:2005}}})
 assert.equal(button.textContent,'Из файла')
 one.close()
 const two=open()
 assert.equal(two.slot.src,undefined)
 picker.files=[{size:1024,type:'video/mp4'}];picker.onchange()
 assert.equal(two.slot.video.src,'blob:local')
 two.close();assert.equal(revoked,'blob:local')
})
