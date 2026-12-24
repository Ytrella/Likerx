// Only bundled in the APK. Long-press on the existing import button keeps
// the normal tap, manual confirmation flow and visual layout unchanged.
;(()=>{
 if(!globalThis.LocalSource)return
 const grant=()=>Number(LocalSource.grant())
 const folder=()=>!!LocalSource.folder?.()
 async function get(path,signal){
   const res=await fetch('/connect/'+path,{cache:'no-store',credentials:'omit',signal})
   if(!res.ok)throw res
   return res
 }
 async function file(path,signal){
   const blob=await (await get(path,signal)).blob()
   return new File([blob],(await blob.slice(0,2).text())==='PK'?'export.zip':'export.json')
 }
 const single=LikerxFileSource({grant,open:signal=>file('document',signal)})
 const inbox=LikerxInbox({grant,transaction:storage.connect,scan:async signal=>(await get('inbox',signal)).json(),
   read:(key,signal)=>file('inbox/'+key,signal)})
 const source={...single,list:args=>folder()?inbox.list(args):single.list(args),
   async revoke(){single.revoke();await inbox.clear()}}
 let dirty=false,alarm,running,queued=false,manual=false,summary='',opening=true
 const core=LikerxConnect.create({transaction:storage.connect,library:LikerxBridge.bridge(storage.connect),
   afterCommit(){dirty=true}})
 // Android grants access to a single file or a dedicated export folder.
 LikerxBridge.install(core,{document:source})
 const local=core.get('document')
 const labels={disconnected:'Источник не подключён',pending:'Очередь сохранена',ready:'Проверка завершена',
   network:'Не удалось прочитать файл. Повтор позже',limited:'Сделана пауза до разрешённого повтора',
   invalid:'Нужна выгрузка TikTok в ZIP или JSON до 32 МБ',authorization:'Нужно заново выбрать файл',
   paused:'Обработка остановлена. Проверь доступ и память',busy:'Ожидание предыдущей операции',rescan:'Файл изменился'}
 function describe(out){
   const counts=out.progress
   const text=labels[out.status]||'Проверка прервана'
   if(!counts)return text
   return text+' · новых '+counts.added+' · изменений '+counts.changed+' · лайков +'+counts.likes+' · избранных +'+counts.favorites
 }
 async function refresh(){
   if(!dirty||dlg.open||document.hidden)return
   const copy=await storage.snapshot()
   if(dlg.open)return
   dirty=false
   records=copy.rows;window.lxSchedule?.();demo=false;$('#demo').hidden=true
   render()
 }
 async function pulse(show=false){
   clearTimeout(alarm)
   manual=manual||show
   if(!loaded||document.hidden)return
   if(running){queued=true;return}
   const announce=manual
   manual=false
   try{
     running=core.runAll({force:announce,steps:8,opening})
     opening=false
     const results=await running,out=results.document
     await refresh()
     summary=folder()&&out.status==="ready"&&inbox.note?inbox.note:describe(out)
     if(announce||out.status==='ready'&&(out.progress.added||out.progress.changed))tip(summary)
     const scheduled=Object.values(results).filter(x=>!['invalid','authorization','paused','disconnected','storage','superseded'].includes(x.status))
     if(scheduled.length){
       const next=Math.min(...scheduled.map(x=>x.due||0))
       const delay=Math.max(200,Math.min(86400000,next-Date.now()))
       if(folder()&&out.status==='ready'&&inbox.delay){
         alarm=setTimeout(()=>{opening=true;void pulse()},Math.min(delay,inbox.delay))
       }else alarm=setTimeout(()=>pulse(),delay)
     }
   }catch{summary='Не удалось сохранить прогресс. Проверь свободное место';if(announce)tip(summary)}
   finally{
     running=null
     if(queued){queued=false;void pulse()}
   }
 }
 window.connectPulse=async command=>{
   if(command==='folderChanged')opening=true
   if(command==='drop'||command==='picked'){
     clearTimeout(alarm)
     await local.disconnect()
     summary=''
     if(command==='drop'){tip('Источник отключён. Карточки сохранены');return}
   }
   return pulse(command==='picked'||command==='check')
 }
 dlg.addEventListener('close',()=>refresh().catch(problem))
 document.addEventListener('visibilitychange',()=>{if(document.hidden)clearTimeout(alarm);else{opening=true;void pulse()}})
 window.addEventListener('online',()=>pulse())
 const button=document.querySelector('header .import')
 let timer,down,suppress=0
 function stop(){clearTimeout(timer);down=null}
 function manage(){
   stop()
   if(!loaded||Date.now()<suppress)return
   suppress=Date.now()+1200
   LocalSource.manage(running?'Выполняется проверка':summary)
 }
 button.addEventListener('pointerdown',e=>{
   if(!e.isPrimary||e.button!==0)return
   stop();down=e;timer=setTimeout(manage,650)
 })
 button.addEventListener('pointermove',e=>{
   if(down&&Math.hypot(e.clientX-down.clientX,e.clientY-down.clientY)>12)stop()
 })
 for(const type of ['pointerup','pointercancel','pointerleave'])button.addEventListener(type,stop)
 button.addEventListener('contextmenu',e=>{e.preventDefault();manage()})
 button.addEventListener('click',e=>{
   if(Date.now()<suppress){e.preventDefault();e.stopImmediatePropagation()}
 },true)
 // boot() can complete either side of this script's evaluation.
 if(loaded)void pulse()
 else window.addEventListener('likerx-open',()=>pulse(),{once:true})
})()
