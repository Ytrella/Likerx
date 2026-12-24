// Device-only document picker. The WebView never receives the destination URI.
let waitingForTarget
function backupTarget(ok){waitingForTarget?.(ok)}
async function saveBackup(blob,name){
 if(waitingForTarget)return
 let opened=false
 try{
   const picked=await new Promise(resolve=>{waitingForTarget=resolve;LocalWriter.choose(name)})
   if(!picked)return
   if(!LocalWriter.start(blob.size))throw Error('Проверь доступ к папке')
   opened=true
   for(let pos=0;pos<blob.size;pos+=196608){
     const chunk=await new Promise((ok,fail)=>{
       const reader=new FileReader()
       reader.onload=()=>ok(reader.result.split(',')[1])
       reader.onerror=()=>fail(reader.error)
       reader.readAsDataURL(blob.slice(pos,pos+196608))
     })
     if(!LocalWriter.append(chunk))throw Error('Проверь свободное место')
   }
   const complete=LocalWriter.finish()
   opened=false
   if(!complete)throw Error('Не удалось завершить запись')
   tip('Копия сохранена')
 }finally{
   if(opened)LocalWriter.finish()
   waitingForTarget=null
 }
}
function localBack(){
 if(dlg.open)dlg.close()
 else if(searchMode)closeFind()
 else if(page!==sections.library)route('library')
 else return false
 return true
}
function offlineOnly(){tip('В этой сборке доступна локальная библиотека')}
play=sortBox=profileBox=offlineOnly
