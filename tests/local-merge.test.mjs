import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import '../public/import.js'
const {planImport,mergeShort,parseBackup}=Function(readFileSync('public/library.js','utf8')+
  ';return {planImport,mergeShort,parseBackup}')()
const id=i=>String(7000000000000000000n+BigInt(i))
const link=i=>'https://www.tiktok.com/share/video/'+id(i)+'/'
const like=i=>({link:link(i),date:'2025-08-03'})
const read=(likes,favorites=[])=>readLikesFile(new File([JSON.stringify({
  'Like List':{ItemFavoriteList:likes},'Favorite Videos':{FavoriteVideoList:favorites}
})],'user_data_tiktok.json'),{personal:true})
const backup=rows=>parseBackup(JSON.stringify({format:'likerx:1',rows}))
const counts=plan=>[plan.added.length,plan.updated.length]

test('Local merge · 10 → reopen → 11 → +0, no deletes on partial input',async()=>{
 const batch=Array.from({length:11},(_,i)=>like(i))
 const first=planImport([],await read(batch.slice(0,10)),100)
 assert.deepEqual(counts(first),[10,0])
 assert.equal(first.rows.every(r=>r.folder===-1),true)
 const saved=structuredClone(first.rows)
 const changed=saved[3]
 Object.assign(changed,{locked:true,folder:0,title:'manual',books:[{stage:'Читаю',genre:'A'}]})
 const eleven=await read(batch)
 const next=planImport(saved,eleven,200)
 assert.deepEqual(counts(next),[1,0])
 assert.equal(next.rows.length,11)
 assert.deepEqual(next.rows.find(r=>r.id===changed.id),changed)
 assert.deepEqual(counts(planImport(next.rows,eleven,300)),[0,0])
 assert.deepEqual(planImport(next.rows,eleven.slice(6),400).rows,next.rows)
 assert.deepEqual(planImport(next.rows,[],500).rows,next.rows)
})

test('Local merge · an update-only favorite, separate dates, no alias duplicate',async()=>{
 const [post]=await read([like(0)])
 const alias='https://vt.tiktok.com/AbC123/'
 post.aliases=['short:'+alias]
 const incoming=await read([],[{Link:alias,Date:'2025-10-12'}])
 const plan=planImport([post],incoming,1)
 assert.deepEqual(counts(plan),[0,1])
 assert.equal(plan.rows[0].id,id(0))
 assert.deepEqual(plan.rows[0].sources,{like:'2025-08-03',favorite:'2025-10-12'})
 assert.deepEqual(post.sources,{like:'2025-08-03'})
 assert.deepEqual(counts(planImport(plan.rows,incoming,2)),[0,0])
})

test('Local merge · independent undated memberships, later fill blanks without replacing dates',async()=>{
 const favorite=await read([],[{Link:link(0)}])
 const liked=await read([{link:link(0)}])
 const first=planImport([],favorite.concat(liked,favorite),100)
 assert.deepEqual(counts(first),[1,0])
 assert.deepEqual(first.rows[0].sources,{favorite:'',like:''})
 const richer=await read([like(0)],[{Link:link(0),Date:'2026-01-02'}])
 const plan=planImport(first.rows,richer,200)
 assert.deepEqual(counts(plan),[0,1])
 assert.deepEqual(plan.rows[0].sources,{favorite:'2026-01-02',like:'2025-08-03'})
 assert.equal(plan.rows[0].added,100)
 assert.deepEqual(counts(planImport(plan.rows,[...favorite,...liked,{...liked[0],sources:{like:'2026-04-04'}}],300)),[0,0])
})

// Adapted from Dot's archived additive refresh case. No external connector.
test('Local merge · preserve labels, reading progress, availability and existing metadata',()=>{
 const old={id:id(2),url:link(2),folder:0,locked:true,title:'manual',books:[{name:'manual',stage:'Читаю'}],
  added:123,caption:'manual',sources:{like:'2025-02-02'},retryAt:1234,failures:2,available:false}
 const incoming=backup([{id:old.id,url:link(2),caption:'',title:'other',folder:2,author:'writer',
   duration:20,sources:{favorite:''},cover:'https://example.com/unsafe'}])
 const p=planImport([old],incoming,200)
 assert.deepEqual(counts(p),[0,1])
 assert.deepEqual(p.updated[0],{...old,author:'writer',duration:20,sources:{favorite:'',like:'2025-02-02'}})
 assert.deepEqual(counts(planImport(p.rows,incoming,300)),[0,0])
 assert.throws(()=>backup([{...old,id:id(1)}]))
})

test('Local merge · resolving a short link retains the known date and both flags',()=>{
 const short={id:'short:https://vt.tiktok.com/test/',sources:{like:'2025-02-02',favorite:''},author:'writer'}
 const full={id:id(0),sources:{like:''},folder:-1}
 const row=mergeShort(full,short)
 assert.deepEqual(row.sources,{like:'2025-02-02',favorite:''})
 assert.equal(row.author,'writer')
})
