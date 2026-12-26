import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import '../public/import.js'
const {parseLibraryCopy,mergeProfile,emptyProfile,selectRows,planImport}=Function('films','people','programs',readFileSync('public/library.js','utf8')+
  ';return {parseLibraryCopy,mergeProfile,emptyProfile,selectRows,planImport}')([0,1],[0,1],[[0,0,0,[1,2]]])
const record={...parseShared('https://www.tiktok.com/share/video/7000000000000000000/')[0],
  folder:0,title:'T',date:'',sources:{favorite:'',like:''},added:10,locked:true,retryAt:100,failures:1,available:false,
  books:[{name:'N',author:'A',stage:'Читаю',genre:'G'}]}
const base={format:'likerx:2',count:1,rows:[record],profile:{...emptyProfile(),lists:[{name:'one',ids:[],sources:[record.id]}]}}
const parse=x=>parseLibraryCopy(JSON.stringify(x))
test('Backup v2 preserves independent flags, album, book, retry and availability',()=>{
 const copy=parse(base)
 assert.deepEqual(copy.rows[0],{...record,checked:false})
 assert.deepEqual(copy.profile,base.profile)
 assert.equal(parse({format:'likerx:1',rows:[record]}).profile,undefined)
})
test('Backup rejects corruption before writing any table',()=>{
 for(const patch of [{count:2},{count:2,rows:[record,record]},{rows:[{...record,id:'invalid'}]},
   {profile:{...base.profile,stars:[2]}},{profile:{...base.profile,done:[45]}},
   {profile:{...base.profile,lists:[{name:'A',ids:[],sources:['invalid']}]}}]){
   assert.throws(()=>parse({...base,...patch}))
 }
})
test('Restore merges same-name lists by occurrence, no duplication or mutation',()=>{
 const a={...emptyProfile(),stars:[0],topic:1,lists:[{name:'X',ids:[],sources:['one']}]}
 const b={...emptyProfile(),stars:[1],topic:0,lists:[{name:'X',ids:[0],sources:['entry']},{name:'X',ids:[],sources:['two']}]}
 const c=mergeProfile(a,b)
 assert.deepEqual(c.lists.map(l=>l.sources),[['one','entry'],['two']])
 assert.deepEqual(c.stars,[0,1]);assert.equal(c.topic,1)
 assert.deepEqual(mergeProfile(c,b),c)
 assert.deepEqual(a.lists[0].sources,['one'])
})
test('Bounded search keeps the total, includes undated flags and invalidates after replacement',()=>{
 const rows=Array.from({length:200},(_,i)=>({...record,folder:-1,title:'',date:'2025-01-02',id:String(10000+i)}))
 assert.equal(selectRows(rows,-3,'избранное лайк 2025','','',61).length,61)
 const {items,total}=selectRows(rows,-3,'tiktok','','',60,true)
 assert.equal(total,200);assert.equal(items.length,60)
 rows[12]={...rows[12],title:'Ёж'}
 assert.equal(selectRows(rows,-3,'еж').length,1)
 rows[12]={...rows[12],title:'Книга'}
 assert.equal(selectRows(rows,-3,'еж').length,0)
})
test('Restore category origin and last TikTok status, never copy device grants or index',()=>{
 const row={...record,locked:false,autoFolder:true,indexed:true,analysisPhase:3,
   availability:{state:'temporary',at:10,reason:'HTTP 503'},
   analysis:{local:true,filtered:true,ocr:'',audio:false}}
 const out=parse({...base,rows:[row]}).rows[0]
 assert.deepEqual(out.availability,row.availability)
 assert.equal(out.autoFolder,true)
 assert.equal(out.indexed,undefined)
 assert.equal(out.analysisPhase,undefined)
 assert.deepEqual(out.analysis,{filtered:true,ocr:'',audio:false})
})
test('Dot QA 0121: restore existing ID, preview and commit agree, preserve local edits',()=>{
 const old={...record,folder:-1,title:'',locked:false,books:undefined}
 const incoming=parse({...base,rows:[{...record,analysis:{filtered:true,ocr:'OCR',speech:'ASR',local:true}}]}).rows
 const preview=planImport([old],incoming,0,{restore:true,preview:true})
 const merged=planImport([old],incoming,0,{restore:true})
 assert.equal(preview.updated.length,1)
 assert.deepEqual(merged.rows,preview.updated)
 const [out]=merged.rows
 assert.equal(out.folder,0)
 assert.equal(out.locked,true)
 assert.equal(out.title,record.title)
 assert.deepEqual(out.books,record.books)
 assert.deepEqual(out.analysis,{filtered:true,ocr:'OCR',speech:'ASR'})
 assert.equal(planImport(merged.rows,incoming,0,{restore:true}).updated.length,0)
 const manual={...old,locked:true,folder:4,title:'Local',analysis:{local:true,speech:'Existing'}}
 assert.deepEqual(planImport([manual],incoming,0,{restore:true}).rows,[manual])
 assert.equal(planImport([old],incoming).updated.length,0)
})
