// Offline projection only. Never writes to IndexedDB or changes the running app.
const codes=['book','tech','fragrance','sport','car','style','self','anime','recipe','money','care','game','music']
export function project(owner,rows){
 if(!owner)throw Error('owner')
 const items=new Map(),categories=new Map(),links=new Map(),objects=new Map(),mentions=new Map(),review=[]
 for(const raw of rows){
   const r=structuredClone(raw)
   if(typeof r.id!=='string'||!r.id)throw Error('missing id')
   const item=JSON.stringify([owner,'tiktok',r.id])
   if(items.has(item)){
     if(JSON.stringify(items.get(item))!==JSON.stringify(r))throw Error('conflicting duplicate')
     continue
   }
   items.set(item,r)
   if(r.folder===-1)review.push(item)
   else{
     if(!Number.isInteger(r.folder)||!codes[r.folder])throw Error('unknown category')
     const category=JSON.stringify([owner,'legacy',codes[r.folder]])
     categories.set(category,{owner,parent:null})
     links.set(JSON.stringify([item,category]),{item,category,manual:!!r.locked})
   }
   for(const [index,b] of (r.books||[]).entries()){
     if(!b.name?.trim())continue
     const object=JSON.stringify([owner,'book',item,index])
     objects.set(object,{name:b.name,author:b.author,genre:b.genre,stage:b.stage})
     mentions.set(JSON.stringify([item,object]),{item,object})
   }
 }
 return {items,categories,links,objects,mentions,review}
}
