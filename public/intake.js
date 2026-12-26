function importBox(){
 if(!loaded)return modal('Импорт','<p>Хранилище пока недоступно. Обнови страницу в обычной вкладке браузера.</p>')
 modal('Импорт TikTok',
 '<p>Выбери ZIP из TikTok, JSON с лайками и избранным или отдельный TXT со списком лайков.</p>'+
 '<input aria-label="Выгрузка TikTok" type=file accept=".txt,.json,.zip,text/plain,application/json,application/zip,application/x-zip-compressed" onchange="readFile(this)">'+
 '<div id=result></div><button onclick="pasteBox()">Вставить ссылку или список</button>'+
 '<details><summary style="padding:14px 0">Резервная копия</summary><p class=muted>Копия сохранит карточки, отметки, коллекции и прогресс. Храни JSON в безопасном месте. При восстановлении ручные правки сохранятся.</p>'+
 (demo&&!state().lists.length&&!state().stars.length&&!state().done.length&&!state().follows.length&&state().topic===-1?'':'<button class=action onclick="exportCopy()">Скачать копию</button>')+
 '<label>Восстановить из Likerx JSON<input type=file accept=".json,application/json" onchange="readFile(this,true)"></label></details>'+
 '<p class=muted>Архив обрабатывается на устройстве. Библиотека хранится в этом браузере. Перед очисткой его данных скачай копию.</p>')
}
function pasteBox(initial=''){
 modal('Добавить ролик','<label>Ссылки TikTok<textarea id=links placeholder="https://vm.tiktok.com/…"></textarea></label>'+
 '<label>Подпись к одному ролику, если есть<textarea id=caption placeholder="Например, Книга «Дюна» — Фрэнк Герберт"></textarea></label>'+
 '<button onclick="inspectLinks()">Проверить</button><div id=result></div><p class=muted>По подписи Likerx предложит папку. Если данных мало, ролик останется в сортировке.</p>')
 $('#links').value=initial
 for(const el of [$('#links'),$('#caption')])el.oninput=()=>$('#result').replaceChildren()
 if(initial)inspectLinks()
}
function inspectLinks(){
 const source=$('#links').value,items=parseShared(source)
 const text=$('#caption').value.trim()||source.replace(/https?:\/\/\S+/gi,'').trim()
 const rows=items.map(x=>{
    const row={...x,folder:-1}
    if(items.length===1 && text){
      const next=assignCaption(row,text)
      return {...next,checked:next.folder>=0}
    }
    return row
 })
 previewRows($('#result'),rows,parseShared.stats)
}
function previewRows(out,rows,stats={},verify=false,profile,fingerprint){
 const {added,updated}=demo&&verify?{added:rows,updated:[]}:planImport(demo?[]:records,rows,0,{preview:true,restore:!!profile})
 const profileChanged=profile&&JSON.stringify(state())!==JSON.stringify(mergeProfile(state(),profile))
 const incoming=added.concat(updated)
 const duplicates=rows.length-incoming.length+(stats.duplicates||0)
 out.innerHTML='<p>Новых · '+added.length+(updated.length?'<br>Дополнится · '+updated.length:'')+'<br>Повторов · '+duplicates+'<br>Пропущено ссылок · '+(stats.skipped||0)+'</p>'
 let likes=0,favorites=0
 for(const r of rows){
   if(r.sources?.like!=null)likes++
   if(r.sources?.favorite!=null)favorites++
 }
 if(likes||favorites)out.insertAdjacentHTML('beforeend','<p>Лайки · '+likes+' · Избранное · '+favorites+'</p>')
 if(profileChanged)out.insertAdjacentHTML('beforeend','<p>В копии коллекций · '+profile.lists.length+'. Закладки и прогресс будут объединены.</p>')
 if(!incoming.length&&!profileChanged){
   out.insertAdjacentHTML('beforeend',rows.length?'<p>Уже есть в библиотеке.</p>':'<p>Нет ссылок на ролики TikTok.</p>');return
 }
 const row=incoming[0]
 if(incoming.length===1)out.insertAdjacentHTML('beforeend','<article>'+esc(cats[row.folder]||'Сортировка')+'<p>'+esc(titleOf(row))+'</p></article>')
 const save=document.createElement('button')
 if(verify){
   const check=document.createElement('label')
   check.innerHTML='<small>'+incoming.slice(0,3).map(r=>esc(r.url)).join('<br>')+'</small><br><input type="checkbox" style="width:auto;margin-right:8px">Это мои сохранённые видео'
   save.disabled=true
   check.querySelector('input').onchange=e=>save.disabled=!e.target.checked
   out.append(check)
 }
 save.className='action active wide';save.textContent=updated.length||profileChanged?'Объединить с библиотекой':'Добавить в библиотеку'
 save.onclick=async()=>{
   save.disabled=true
   try{
     const receipt=fingerprint?{fingerprint,likes,favorites,duplicates:rows.length+(stats.duplicates||0),skipped:stats.skipped||0}:null
     const result=await storage.importRows(rows,profile,receipt)
     records=result.rows;demo=!records.length;if(demo)records=samples();$('#demo').hidden=!demo
     const next=result.added
     dlg.close();go(next.length===1&&next[0].folder>=0?next[0].folder:next.some(r=>r.folder<0)?-1:-3)
     tip('Добавлено · '+next.length+' · дополнено · '+result.updated.length)
   }catch{problem();save.disabled=false}
 }
 out.append(save)
}
// Bound temporary hashing buffers on phones. A miss or unsupported WebCrypto
// always falls back to the full parser. File name matters to TXT/ZIP parsing.
async function fileFingerprint(file){
 if(file.size<512000||file.size>32000000||!globalThis.crypto?.subtle)return
 try{
   const bytes=await new Blob([file.name,'\0',file]).arrayBuffer()
   return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))).join('.')
 }catch{return}
}
async function readFile(el,backup=false){
 const f=el.files[0],out=$('#result')
 if(!f)return
 dlg.querySelectorAll('input[type=file]').forEach(x=>x.disabled=true)
 out.textContent='Проверяю…'
 try{
   if(backup&&f.size>backupLimit)throw Error('Копия больше 80 МБ.')
   if(!backup&&/\.json$/i.test(f.name)&&f.size<=backupLimit)backup=/^\s*\{\s*"format"\s*:\s*"likerx:[12]"/.test(await f.slice(0,128).text())
   const fingerprint=backup?null:await fileFingerprint(f)
   if(fingerprint&&!demo){
     const last=await storage.receipt()
     if(last?.fingerprint===fingerprint){
       out.innerHTML='<p>Новых · 0<br>Повторов · '+last.duplicates+'<br>Пропущено ссылок · '+last.skipped+'</p><p>Лайки · '+last.likes+' · Избранное · '+last.favorites+'</p><p>Уже есть в библиотеке.</p>'
       return
     }
   }
   const data=backup?parseLibraryCopy(await f.text()):{rows:await readLikesFile(f,{personal:true})}
   if(out.isConnected)previewRows(out,data.rows,backup?{}:readLikesFile.stats,!backup,data.profile,fingerprint)
 }catch(e){out.textContent=backup?'Не удалось прочитать копию Likerx. Выбери JSON, сохранённый из приложения.':e.message}
 finally{if(out.isConnected){dlg.querySelectorAll('input[type=file]').forEach(x=>x.disabled=false);el.value=''}}
}
const backupLimit=80000000
async function exportCopy(){
 try{
   const {rows,...header}=await storage.snapshot()
   const parts=[JSON.stringify(header).slice(0,-1)+',"rows":[']
   for(let i=0;i<rows.length;i+=1000){
     if(i)parts.push(',')
     // A portable copy carries the visible library, never source state or pending jobs.
     const visible=rows.slice(i,i+1000).map(row=>{
       if(!row._cx)return row
       const {_cx,...rest}=row
       return rest
     })
     parts.push(JSON.stringify(visible).slice(1,-1))
   }
   const blob=new Blob([...parts,']}'],{type:'application/json'})
   if(blob.size>backupLimit||rows.length>150000)throw Error('Копия превышает 80 МБ или 150 000 карточек')
   await saveBackup(blob,'Likerx-'+new Date().toISOString().slice(0,10)+'.json')
 }catch(e){alert('Не удалось сохранить копию. '+e.message)}
}
function saveBackup(blob,name){
 const url=URL.createObjectURL(blob)
 const a=document.createElement('a');a.href=url;a.download=name
 document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),60000)
}
function sortBox(only){
 const candidates=only==null?pendingOrder(records):[only]
 const run=candidates.slice(0,20)
 modal('Разбор по подписям','<p class=muted>Для каждого ролика Likerx запросит публичную подпись у TikTok через свой сервер. Передаются только ссылки на выбранные ролики. Видеофайлы и звук не анализируются.</p>'+
 '<p class=muted>При совпадении темы с одной папкой ролик переместится туда. Ручной выбор сохранится.</p><div id=progress role=status></div>'+
 (run.length?'<button id=run class=active>Проверить · '+run.length+'</button>':'<p>Нет новых ссылок. После ошибки повтори через минуту или открой карточку.</p>'))
 const output=$('#progress'),start=$('#run')
 if(!start)return
 const control=new AbortController()
 dlg.addEventListener('close',()=>control.abort(),{once:true})
 start.onclick=async()=>{
  try{
  start.textContent='Остановить';start.onclick=()=>control.abort()
  let done=0,placed=0,noText=0,unavailable=0,consecutive=0,note=''
  const progress=()=>{output.textContent='Проверено '+done+' из '+run.length+' · По папкам '+placed+' · Без подписи '+noText+' · Недоступно '+unavailable}
  progress()
  for(const i of run){
    if(control.signal.aborted)break
    const r=records[i]
    let res,data
    try{
      res=await fetch('/api/post',{method:'POST',headers:{'Content-Type':'application/json','X-Likerx':'lookup'},body:JSON.stringify({url:r.url}),signal:control.signal})
      data=await res.json()
    }catch{if(!control.signal.aborted)note='Не удалось связаться с сервером.';break}
    if(control.signal.aborted)break
    if(res.status===429){note='TikTok ограничил частоту запросов. Повтори позже.';break}
    done++
    const link=data.url&&parseShared(data.url)[0]
    if(!res.ok||!link||link.id!==data.id){
      unavailable++;consecutive++
      await updateRow(i,{...r,retryAt:Date.now()+60000,failures:(r.failures||0)+1})
      if(consecutive>=3){note='Проверка приостановлена. Три ссылки подряд недоступны.';break}
    }else{
      consecutive=0
      const j=records.findIndex(v=>v.id===link.id)
      if(link.id!==r.id&&j>=0){
        const merged=mergeShort(records[j],r)
        if(merged){
          await storage.merge(r.id,merged);records[j]=merged;records.splice(i,1)
          note='Повтор объединён с исходной записью. Продолжи проверку оставшихся ссылок.'
          break
        }
        await updateRow(i,{...r,checked:true})
        note='У записей разные ручные данные. Сохранил обе для сверки.'
        continue
      }
      const aliases=link.id!==r.id?[...(r.aliases||[]),r.id]:(r.aliases||[])
      const enriched={...r,aliases,id:link.id,url:link.url,author:data.author||r.author,cover:coverUrl(data.cover)||r.cover,duration:data.duration||r.duration,caption:data.caption||r.caption}
      if(coverUrl(data.cover))delete enriched.coverDeferred
      const next=data.caption?assignCaption({...enriched,retryAt:0,failures:0},data.caption):{...enriched,checked:false,retryAt:Date.now()+3600000,failures:(r.failures||0)+1}
      if(!data.caption)noText++
      if(next.folder>=0&&r.folder<0)placed++
      try{await updateRow(i,next)}catch{problem();break}
      if(run.length===1)note=data.caption?'Результат · '+(cats[next.folder]||'Сортировка')+' · '+titleOf(next):'Публичная подпись недоступна. Ссылка сохранена.'
    }
    progress()
    if(done<run.length)await new Promise(ok=>setTimeout(ok,800))
  }
  progress()
  if(output.isConnected){
    const summary=document.createElement('p');summary.textContent=control.signal.aborted?'Остановлено. Изменения сохранены.':note||'Готово. Спорные ролики остались в сортировке.'
    output.append(summary);start.textContent='Готово';start.onclick=()=>dlg.close()
  }
  }catch{problem();dlg.close()}
  render()
 }
}
async function boot(){
 try{
   scope=await currentScope()
   records=await storage.open();demo=!records.length
   if(demo)records=samples()
   $('#demo').hidden=!demo;loaded=true
 }catch{
   records=sampleTitles.map((title,i)=>({title,folder:sampleFolders[i],books:i<3?splitBooks(title):[]}))
   modal('Хранилище недоступно','<p>Не удалось открыть библиотеку. Открой сайт в обычной вкладке и разреши хранение данных. Пока показаны примеры.</p>')
 }
 render()
 if(loaded)window.dispatchEvent(new Event('likerx-open'))
 if(loaded&&location.hash.startsWith('#share=')){
    let share=''
    try{share=decodeURIComponent(location.hash.slice(7))}catch{}
    history.replaceState(null,'','/')
    pasteBox(share)
 }
}
boot()
async function checkSession(){
 if(!loaded)return
 try{if(scope===await currentScope()){await storage.refresh();return}}catch{}
 location.reload()
}
addEventListener('pageshow',e=>{if(e.persisted)checkSession()})
document.addEventListener('visibilitychange',()=>{if(!document.hidden)checkSession()})
