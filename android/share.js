// SQLite owns the delivery until IndexedDB's transaction completes.
// A short URL is itself a saved post until an exact redirect establishes its ID.
;(()=>{
 if(!window.LocalShares)return
 let running=false,again=false,dirty=false,active='',timer,watch
 const ready=()=>loaded&&!dlg.open&&!document.hidden
 async function refresh(){
   if(!dirty||!ready())return
   const snapshot=await storage.snapshot()
   if(!ready())return
   records=snapshot.rows
   dirty=false
   demo=false
   $('#demo').hidden=true
   render()
   window.lxSchedule?.()
 }
 function save(batch){
   const links=batch.map(([,url,time])=>{
     const [item]=parseShared(url)
     if(!item||item.url!==url)throw Error('share link')
     const date=new Date(time).toISOString().slice(0,19).replace('T',' ')
     return {...item,date:'',sources:{share:date}}
   })
   return storage.connect('share',true,(_,rows)=>{
     const plan=planImport(rows,links)
     const writes=[...plan.added,...plan.updated]
     for(const row of writes)if(row.id.startsWith('short:'))row.shareRetry=0
     return {writes}
   })
 }
 async function drain(){
   if(!ready())return
   if(running){again=true;return}
   running=true
   try{
     while(ready()){
       const batch=JSON.parse(LocalShares.peek())
       if(!Array.isArray(batch))throw Error('queue')
       if(!batch.length)break
       await save(batch)
       dirty=true
       if(!LocalShares.ack(JSON.stringify(batch.map(b=>b[0]))))throw Error('ack')
     }
     await refresh()
     resolveNext()
   }catch{
     tip('Входящие сохранены. Повтор при следующем открытии Likerx.')
   }finally{
     running=false
     if(again){again=false;void drain()}
   }
 }
 function resolveNext(){
   if(!ready()||active)return
   clearTimeout(timer)
   let row
   for(const r of records)if(r.id.startsWith('short:')&&Number.isFinite(r.shareRetry)&&
      (!row||r.shareRetry<row.shareRetry))row=r
   if(!row)return
   const delay=row.shareRetry-Date.now()
   if(delay>0){timer=setTimeout(resolveNext,Math.min(delay+200,3600000));return}
   active=row.id
   watch=setTimeout(()=>window.lxResolved(row.id,'',Date.now()+3600000),40000)
   Publication.resolveShare(row.url)
 }
 window.lxResolved=async(id,url,retry)=>{
   if(!active||active!==id)return
   clearTimeout(watch)
   try{
     const [link]=parseShared(url)
     const conflict=await storage.connect('share',true,(_,rows)=>{
       const short=rows.find(r=>r.id===id)
       if(!short)return {}
       if(!link||!/^\d+$/.test(link.id))return {writes:[{...short,shareRetry:retry||Date.now()+3600000}]}
       const full=rows.find(r=>r.id===link.id)
       const row=full?mergeShort(full,short):{...short,id:link.id,url:link.url,aliases:[...new Set([...(short.aliases||[]),id])]}
       if(!row)return {writes:[{...short,shareRetry:null}],reply:true}
       delete row.shareRetry
       // Keep aliases as collection references. Tombstone masks old compact pages.
       return {writes:[row,{id,deleted:true}]}
     })
     dirty=true
     await refresh()
     if(conflict)tip('Разные ручные правки. Сохранены обе карточки.')
   }catch{tip('Короткая ссылка сохранена. Объединение отложено.')}
   finally{active='';timer=setTimeout(resolveNext,15200)}
 }
 window.lxShares=drain
 window.addEventListener('likerx-open',drain)
 document.addEventListener('visibilitychange',drain)
 dlg.addEventListener('close',drain)
 if(loaded)void drain()
})()
