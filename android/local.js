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
 else if(page===-20)libTab(1)
 else if(searchMode)closeFind()
 else if(page!==sections.library)route('library')
 else return false
 return true
}
// APK overrides only. Preserve v10 editors, state and import handlers.
;(()=>{
 const originalTitle=titleOf,editor=edit,originalSort=assignCaption
 titleOf=r=>r.folder===0||r.title?originalTitle(r):r.caption?.slice(0,100)||
   r.analysis?.title||(r.author?'@'+r.author+(r.duration?' · '+r.duration+' с':''):originalTitle(r))
 const numeric=r=>/^\d{5,24}$/.test(r.id)
 const action=(fn,label)=>'<button class=action onclick="'+fn+'">'+label+'</button>'
 window.openPost=i=>{
   const r=records[i]
   const author=(r.author||'').replace(/^@/,'')
   const direct=numeric(r)&&/^[A-Za-z0-9._]{1,24}$/.test(author)&&!/\/photo\//.test(r.url)
   Publication.external(direct?'https://www.tiktok.com/@'+author+'/video/'+r.id:r.url)
 }
 play=i=>Publication.play(records[i].id,false)
 document.addEventListener('click',e=>{
   const a=e.target.closest('a[href]')
   if(a&&/^https:\/\/([\w-]+\.)?tiktok\.com\//.test(a.href)){e.preventDefault();Publication.external(a.href)}
 },true)
 window.folderEditor=(i,j)=>editor(i,j)
 edit=(i,j=0,note='')=>{
   const r=records[i]
   if(!r)return
   showPost(i,j,note)
 }
 window.suggest=async i=>{
   const row=records[i]
   if(!row.caption||row.locked||row.folder>=0)return
   const next=originalSort(row,row.caption)
   if(next.folder<0)return edit(i,0,'По подписи нельзя уверенно выбрать папку.')
   try{await updateRow(i,next);render();edit(i)}catch{problem()}
 }
 sortBox=async i=>{
   if(i!=null)return edit(i)
   const picks=records.map((r,n)=>r.caption&&!r.locked&&r.folder<0&&!lxHidden(r)?n:-1).filter(n=>n>=0)
   if(!picks.length)return modal('Разбор по подписям','<p>В очереди пока нет описаний. Открой публикацию и нажми «Проверить публикацию».</p>')
   let count=0
   try{
     for(const n of picks.slice(0,50)){
       const r=records[n]
       if(!r.caption||r.locked||r.folder>=0)continue
       const next=originalSort(r,r.caption)
       if(next.folder>=0){await updateRow(n,next);count++}
     }
     render();tip('По папкам · '+count+' из '+Math.min(50,picks.length))
   }catch{problem()}
 }
 profileBox=()=>modal('Подключение TikTok','<p>Для входа не настроен TikTok Login Kit. Доступ к лайкам аккаунта не подтверждён. Для подключения файла или папки удерживай «+».</p>'+action('importBox()','Импорт'))
})()
;(()=>{
 const base=drawScreen
 drawScreen=()=>{
   base()
   if(page===-15&&!searchMode){
     const rows=records.flatMap((r,i)=>r.sources?.favorite!=null&&!lxHidden(r)?[i]:[])
     if(rows.length){
       const bar=main.querySelector('.tabs')
       if(bar){
         while(bar.nextSibling)bar.nextSibling.remove()
         bar.insertAdjacentHTML('afterend',rows.slice(0,limit).map(i=>'<button class=item onclick="edit('+i+')">'+cover(i)+'<span>'+esc(titleOf(records[i]))+'</span>'+icon(6)+'</button>').join('')+
           (rows.length>limit?'<button class=action onclick="limit+=60;render()">Ещё</button>':'')+(state().stars.length?deck(state().stars):''))
       }
     }
   }
 }
 chooseSet=i=>{dlg.close();seeSet(i);tip('Добавляй публикации в коллекцию через их карточки')}
})()
