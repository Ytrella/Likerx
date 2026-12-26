import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {pathToFileURL} from 'node:url'
import {resolve} from 'node:path'
const repo=resolve(process.argv[2]||'.')
await import(pathToFileURL(resolve(repo,'public/import.js')))
const {parseLibraryCopy,emptyProfile,planImport}=Function('films','people','programs',readFileSync(resolve(repo,'public/library.js'),'utf8')+';return {parseLibraryCopy,emptyProfile,planImport}')([0,1],[0,1],[[0,0,0,[1,2]]])
const id='7000000000000000123'
const base={...parseShared('https://www.tiktok.com/share/video/'+id+'/')[0],folder:1,title:'User category',added:100,locked:true,checked:true,sources:{like:'2025-01-01',favorite:'2025-01-02'},analysis:{local:true,ocr:'Тестовый текст',filtered:true,speech:'Тестовая речь',duration:8},indexed:true,analysisPhase:3}
const profile={...emptyProfile(),lists:[{name:'QA',ids:[],sources:[id]}]}
const backup={format:'likerx:2',count:1,rows:[base],profile}
const parse=x=>parseLibraryCopy(JSON.stringify(x))
const restored=parse(backup)
assert.equal(restored.rows[0].analysis.ocr,'Тестовый текст')
assert.equal(restored.rows[0].analysis.speech,'Тестовая речь')
assert.equal(restored.rows[0].analysis.local,undefined)
assert.equal(restored.rows[0].indexed,undefined)
assert.equal(restored.rows[0].locked,true)
assert.deepEqual(restored.profile,profile)
console.log('PASS portable text/profile preserved, local grants and index intentionally excluded')
assert.throws(()=>parse({...backup,count:2}))
assert.throws(()=>parse({...backup,count:2,rows:[base,base]}))
assert.throws(()=>parse({...backup,profile:{...profile,lists:[{name:'QA',ids:[],sources:['unknown']} ]}}))
console.log('PASS malformed v2 count/duplicate ID/dangling collection rejected')
const partial={...base,folder:-1,title:'',locked:false,analysis:undefined,sources:{like:'2025-01-01'}}
const merge=planImport([partial],restored.rows,1000,{restore:true})
assert.equal(merge.rows[0].sources.favorite,base.sources.favorite)
assert.equal(merge.rows[0].analysis,undefined)
assert.equal(merge.rows[0].folder,-1)
assert.equal(merge.rows[0].title,'')
console.log('OBSERVED existing ID merge adds source flags but drops available OCR, speech and backup category when local row has none')
const newrow={...restored.rows[0],added:1}
const blank=planImport([], [newrow],2000,{restore:true})
assert.equal(blank.rows[0].added,1)
console.log('PASS empty-target restore preserves original added time')
const cover='data:image/jpeg;base64,/9j/'+ 'A'.repeat(80000)
const size=Buffer.byteLength(JSON.stringify({...base,cover}))
console.log('ESTIMATE row bytes including 80k chars cover',size,'rows fitting 80MB',Math.floor(80000000/size),'23k bytes',size*23000)
