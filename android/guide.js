// Device-only library controls. The native inventory reports ID and readability only.
;(()=>{
 let inventory=null,lastIds='',listSize=30
 const btn=(fn,label,active=false)=>'<button class="action'+(active?' active':'')+'" onclick="'+fn+'">'+esc(label)+'</button>'
 const ids=()=>records.filter(r=>/^\d+$/.test(r.id)).map(r=>r.id).join('\n')
 window.localReady=r=>inventory===null?!!r.analysis?.local:inventory[r.id]==='ready'
 function refresh(force=false){
   if(!loaded||demo||!window.LocalVideos?.inventory)return
   const payload=ids()
   if(!force&&payload===lastIds)return
   lastIds=payload
   LocalVideos.inventory(payload)
 }
 function refreshPost(post){
   const i=records.findIndex(r=>r.id===post.dataset.id)
   if(i<0)return
   const result=post.dataset.result
   edit(i)
   if(result)postResults()
 }
 window.lxInventory=value=>{
   if(value===null)return refresh(true)
   inventory=value
   if(page!==sections.feed)render()
   const post=dlg.querySelector('#postPanel')
   if(post&&!dlg.querySelector('details[open]'))refreshPost(post)
   updateJobs()
 }
 const photo=r=>!r.coverDeferred&&coverUrl(r.cover).startsWith('data:')
 const linked=r=>inventory?.[r.id]==='lost'||localReady(r)
 const data=r=>linked(r)||r.caption||r.analysis||r.indexed||r.analysisPhase||r.vectorError
 const fileLabel=r=>localReady(r)?'Видео на телефоне':inventory?.[r.id]==='lost'?'Доступ потерян':'Только ссылка'
 const counts=()=>records.reduce((a,r)=>{
   if(linked(r))a.bound++
   if(localReady(r))a.ready++
   if(photo(r))a.photos++
   return a
 },{bound:0,ready:0,photos:0})
 function progress(){
   const s=jobStats()
   if(!s.total)return 'Нет задач · подключи MP4 или добавь подпись'
   return (s.paused?'Пауза':s.done===s.total?'Обработано':'Обработка')+' · '+s.done+' из '+s.total+' · в поиске '+s.vectors
 }
 const tools=body=>'<div class="tools lxTools">'+body+'</div>'
 const draw=drawScreen
 drawScreen=()=>{
   document.getElementById('lxLibrary')?.remove()
   draw()
   if(!loaded||demo)return
   if(searchMode){window.searchHint?.();return}
   if(page<0&&![-3,-2,-1,-15,-14,-20].includes(page))return
   const bar=document.querySelector('#title .tabs, main .tabs')
   const c=counts()
   const panel='<div id="lxLibrary" class="lxBar"><div class="lxCounts"><span>Публикаций <b>'+records.length+'</b></span>'+
     '<button onclick="lxList(1)">С видео <b>'+c.ready+'</b></button><button onclick="lxList(2)">С обложкой <b>'+c.photos+'</b></button></div>'+
     tools(btn('aiPanel()','ИИ и результаты',true)+(records.length?btn('videoHelp()','Добавить MP4')+btn('lxFind()','Поиск'):''))+
     (records.length?
      '<small id="lxMeter">'+esc(progress())+'</small>':
      '<p>Перенеси библиотеку из 0.12. В старом приложении выбери «Импорт» → «Резервная копия» → «Скачать копию».</p>'+tools(btn('restoreBox()','Восстановить JSON',true)+btn('importBox()','Импорт TikTok')))+'</div>'
   if(bar)bar.insertAdjacentHTML('beforebegin',panel)
   else main.insertAdjacentHTML('beforebegin',panel)
 }
 const failed=r=>r.vectorError||['fileError','frameError','analysisError','ocrError','speechError'].some(k=>r.analysis?.[k])
 window.lxResult=i=>{edit(i);postResults()}
 window.lxList=(type,more=false)=>{
   if(!more)listSize=30;else listSize+=30
   const rows=records.flatMap((r,i)=>(type===1?linked(r):type===2?photo(r):type===3?failed(r):data(r)||r.autoFolder)?[i]:[])
   const c=counts()
   modal(['Результаты ИИ','Видео на телефоне','Обложки','Ошибки обработки'][type],
     '<p>'+(type===1?'Подключено к публикациям · '+c.bound+' · читаются '+c.ready:type===2?'Обложек · '+c.photos:esc(progress()))+'</p>'+
     (!rows.length?'<p>Подключи локальный файл в карточке или выбери папку MP4.</p>':'')+
     tools(btn('videoHelp()','Добавить MP4')+(type===0?btn('lxFind()','Поиск по смыслу'):''))+
     rows.slice(0,listSize).map(i=>{
       const r=records[i],a=r.analysis||{}
       const info=[failed(r)?'Ошибка':'',fileLabel(r),cats[r.folder],a.ocr?'OCR':'',a.speech?'Речь':'',r.indexed?'В поиске':''].filter(Boolean).join(' · ')
       return '<button class="item lxItem" onclick="'+(type===0||type===3?'lxResult':'edit')+'('+i+')">'+cover(i)+'<span>'+esc(titleOf(r))+'<small>'+esc(info)+'</small></span></button>'
     }).join('')+(rows.length>listSize?btn('lxList('+type+',true)','Ещё'):''))
 }
 window.restoreBox=()=>{
   modal('Восстановить библиотеку','<p>Выбери JSON из резервной копии Likerx. После проверки подтверди добавление. Доступ к файлам на телефоне нужно выдать заново.</p><input type=file aria-label="Копия Likerx" accept=".json" onchange="readFile(this,true)"><div id=result></div>')
 }
 const baseImport=importBox
 importBox=()=>{
   baseImport()
   if(loaded)dlg.querySelector('section')?.insertAdjacentHTML('afterend',tools(btn('videoHelp()','Добавить MP4')+btn('restoreBox()','Восстановить JSON')))
 }
 window.videoHelp=()=>modal('Добавить видео',
   '<p>Выгрузка TikTok содержит ссылки. Для просмотра без интернета нужен сам видеофайл на телефоне.</p>'+
   '<h3>Один ролик</h3><p>Открой публикацию в библиотеке → «Выбрать MP4». Имя файла любое.</p>'+
   '<h3>Папка с видео</h3><p>В имени каждого MP4 нужен полный ID публикации. Выбери папку, где лежат сами файлы, и разреши чтение. Вложенные папки не проверяются.</p>'+
   (ids()?tools(btn('pickFolder()','Выбрать папку MP4',true)+btn('lxFind()','Найти публикацию')):'<p>Сначала добавь публикации с ID через «Импорт».</p>'))
 window.pickFolder=()=>{dlg.close();LocalVideos.choose(ids())}
 window.lxFind=()=>{if(dlg.open)dlg.close();go(-3);openFind(true);q.placeholder='Поиск по словам или смыслу';searchHint()}
 window.searchHint=n=>{
   if(!searchMode||band!==0)return
   let el=$('#lxHint')
   if(!el){main.insertAdjacentHTML('afterbegin','<p id=lxHint class=muted></p>');el=$('#lxHint')}
   el.textContent=jobStats().vectors?'Поиск по словам и смыслу · в индексе '+jobStats().vectors+
     (n===0?' · смысловых совпадений нет':''):'Поиск по словам · для поиска по смыслу запусти ИИ в библиотеке'
 }
 function aiBody(){
   const s=jobStats()
   const enabled=records.some(r=>/^\d{5,24}$/.test(r.id)&&(localReady(r)||r.caption||r.analysis?.speech||r.analysis?.ocr))
   return '<p role=status>'+esc(progress())+'</p>'+(s.note?'<p>'+esc(s.note)+'</p>':'')+
    (s.total?'<progress style="width:100%" value="'+s.done+'" max="'+s.total+'"></progress>':'')+
    '<p>Подписи подходят для сортировки и поиска. Обложка, распознавание текста в кадре и речи требуют файла.</p>'+
    (!enabled?'<p>Пока нет доступного видео или подписи.</p>'+btn('videoHelp()','Добавить MP4'):'')+
    tools((enabled||s.total>s.done?btn('startAnalysis()',s.paused?'Продолжить ИИ':'Запустить ИИ',true):'')+
      (s.total>s.done&&!s.paused?btn('jobAction(&quot;pause&quot;)','Пауза'):'')+
      btn('lxList(0)','Результаты ИИ')+btn('lxFind()','Поиск по смыслу'))+
    tools((records.some(failed)?btn('lxList(3)','Ошибки обработки · '+records.filter(failed).length):'')+
      btn('diagnostic()','Диагностика просмотра'))+
    '<p class=muted>Категория, текст, речь и повторный анализ доступны в «Результаты ИИ» при выборе публикации.</p>'
 }
 window.startAnalysis=()=>{const s=jobStats();jobAction('start');tip(s.total&&s.done===s.total?'Готовые результаты сохранены. Проверяю новые файлы.':'Очередь запущена')}
 window.aiPanel=()=>modal('ИИ-обработка','<div id=aiPanel>'+aiBody()+'</div>')
 window.updateJobs=rows=>{
   if($('#lxMeter'))$('#lxMeter').textContent=progress()
   const panel=$('#aiPanel')
   if(panel){const body=aiBody();if(panel.dataset.last!==body){panel.innerHTML=body;panel.dataset.last=body}}
   const post=$('#postPanel')
   if(post&&rows?.some(r=>r.id===post.dataset.id)&&!dlg.querySelector('details[open]'))refreshPost(post)
 }
 window.pickFile=i=>Publication.choose(records[i].id)
 window.diagnostic=()=>modal('Диагностика просмотра','<p>Этапы запуска и коды ошибок без ссылок, имён файлов и текста публикаций. Если был вылет, сделай скриншот.</p><pre style="white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px">'+esc(window.PlaybackLog?.report?.()||'Запусков пока нет')+'</pre>'+tools(btn('aiPanel()','К обработке ИИ')))
 window.showPost=(i,j,note)=>{
   const r=records[i],a=r.analysis||{},ok=localReady(r),lost=inventory?.[r.id]==='lost',numeric=/^\d+$/.test(r.id)
   const info=[r.author?'@'+r.author:a.author,(a.duration||r.duration)?(a.duration||r.duration)+' с':'',a.width&&a.height?a.width+' × '+a.height:'',sourceName(r)].filter(Boolean)
   const pending=redo.has(r.id)||r.analysisPhase<3
   const line=(name,value)=>'<p><b>'+name+'</b> · '+esc(value)+'</p>'
   const empty=ok?(pending?'Обрабатывается':'Запусти анализ файла'):'Нужен MP4'
   const error=key=>a[key]?'Ошибка · '+a[key]:''
   modal('Публикация','<div id=postPanel data-index="'+i+'" data-id="'+esc(r.id)+'">'+
     (photo(r)?'<img class=lxCover src="'+r.cover+'" alt="Обложка публикации">':'')+
     (ok&&!photo(r)?'<small>'+esc(a.frameError||'Обложки пока нет. Проверь результаты ИИ.')+'</small>':'')+
     '<h3>'+esc(titleOf(r))+'</h3><small>'+esc(info.join(' · '))+'</small>'+
     '<p>'+(!numeric?'Короткая ссылка · пока нет ID для привязки файла.':ok?'Локальный файл доступен':lost?'Файл перемещён или доступ отозван. Выбери его снова.':'Сохранена только ссылка. Для просмотра здесь выбери видео с телефона.')+'</p>'+
     tools((numeric?btn(ok?'play('+i+')':'pickFile('+i+')',ok?'Смотреть':'Выбрать MP4',true):'')+btn('openPost('+i+')','В TikTok'))+
     tools(btn('folderEditor('+i+','+j+')',cats[r.folder]||'Выбрать папку')+btn('postResults('+i+')','Результаты ИИ'))+
     (r.caption?'<p>'+esc(r.caption)+'</p>':'')+
     (pending?'<p role=status>'+esc(jobStats().paused?'ИИ на паузе':'Анализ в очереди · '+progress())+'</p>':'')+
     '<div id=lookup data-post="'+esc(r.id)+'" class=muted>'+esc(note||'TikTok · '+remoteStatus(r))+'</div>'+
     '<details><summary>Дополнительно</summary>'+line('ID',r.id)+tools((ok?btn('pickFile('+i+')','Заменить MP4'):'')+
     btn('Publication.browser(records['+i+'].url)','Оригинал в браузере')+(numeric?btn('detailsFor('+i+')','Проверить публикацию'):'')+btn('diagnostic()','Диагностика просмотра'))+localMembership(i)+'</details></div>')
   window.postResults=()=>modal('Результаты ИИ','<div id=postPanel data-result="1" data-id="'+esc(r.id)+'" data-index="'+i+'">'+
     line('Категория',(cats[r.folder]||'Не определена')+(r.locked?' · вручную':r.autoFolder?' · автоматически':''))+
     (a.fileError||a.analysisError?line('Ошибка анализа',a.fileError||a.analysisError):'')+(a.frameError?line('Обложка',a.frameError):'')+line('Текст в кадре · OCR',error('ocrError')||a.ocr||(a.ocr===''?'Уверенно прочитать текст не удалось':empty))+
     line('Русская речь',error('speechError')||a.speech||(a.audio===false?'Нет аудиодорожки':a.speech===''?'Речь не распознана':empty))+
     line('Поиск по смыслу',pending?'Обрабатывается':r.vectorError?'Ошибка · '+r.vectorError:r.indexed?'В индексе':'В индексе пока нет')+
     '<p class=muted>Проверяются три кадра и до 30 секунд речи. Возможны ошибки.</p>'+
     (pending?'<p role=status>Анализ поставлен в очередь · '+esc(progress())+'</p>':'')+
     tools((numeric&&!pending&&(ok||r.caption||a.ocr||a.speech)?btn('lxRetry('+i+')',r.analysisPhase?'Повторить анализ':'Запустить ИИ'):'')+btn('aiPanel()','Очередь ИИ')+btn('edit('+i+')','К публикации'))+'</div>')
 }
 window.addEventListener('likerx-open',()=>refresh(true))
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh(true)})
 dlg.addEventListener('close',()=>refresh())
 if(loaded){refresh(true);render()}
})()
