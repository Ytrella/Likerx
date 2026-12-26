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
const incoming=parseLibraryCopy(JSON.stringify(backup)).rows
const partial={...base,folder:-1,title:'',locked:false,analysis:undefined,sources:{like:'2025-01-01'}}
const merged=planImport([partial],incoming,1000,{restore:true})
assert.equal(merged.rows[0].folder,1)
assert.equal(merged.rows[0].title,'User category')
assert.equal(merged.rows[0].locked,true)
assert.equal(merged.rows[0].analysis.ocr,'Тестовый текст')
assert.equal(merged.rows[0].analysis.speech,'Тестовая речь')
assert.equal(merged.rows[0].analysis.local,undefined)
assert.equal(merged.rows[0].sources.favorite,base.sources.favorite)
assert.equal(planImport(merged.rows,incoming,1000,{restore:true}).updated.length,0)
const local={...partial,folder:4,title:'Local',locked:true,analysis:{local:true,speech:'Local audio'}}
const same=planImport([local],incoming,1000,{restore:true}).rows[0]
assert.equal(same.folder,4);assert.equal(same.title,'Local');assert.equal(same.analysis.speech,'Local audio');assert.equal(same.analysis.ocr,undefined)
console.log('PASS independent restore merge regression, empty fields filled and local manual edits retained')
