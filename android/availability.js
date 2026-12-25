// Device-only, source-specific pilot. Persist the cohort before the first call.
// A public page is not evidence that a media URL will play.
;(()=>{
 const labels={available:'Доступно · карточка',private:'Приватное',deleted:'Удалено',
   missing:'Публикация не найдена у TikTok',region:'Региональное ограничение',
   network:'Ошибка сети',temporary:'Временно недоступно',unchecked:'Не проверено'}
 const hidden=r=>!(window.localReady?.(r)??r.analysis?.local)&&['deleted','private','region','missing'].includes(r.availability?.state)
 window.lxHidden=hidden
 const key='availability-v6'
 const tx=fn=>storage.connect(key,false,fn)
 let busy=false,timer,seq=0,pending,until=0,progress=''
 const status=r=>[labels[r.availability?.state]||labels.unchecked,r.availability?.reason].filter(Boolean).join(' · ')
 window.remoteStatus=status
 window.publicStatus=r=>[
   r.analysis?.local?'MP4 · файл прочитан':r.analysis?.fileError?'Файл не читается · '+r.analysis.fileError:'Нет проверенного локального файла',
   'TikTok · '+status(r)
 ].join(' · ')
 window.lxAnswer=(ticket,text)=>{
   if(!pending||ticket!==pending.ticket)return
   try{pending.done(JSON.parse(text))}catch{pending.done({error:'Некорректный ответ Android'})}
 }
 function request(id){
   return new Promise(resolve=>{
     const ticket=++seq
     const done=x=>{clearTimeout(timeout);pending=null;resolve(x)}
     const timeout=setTimeout(()=>done({error:'Android не ответил за 40 с'}),40000)
     pending={ticket,done}
     try{Publication.inspect(id,ticket)}catch{done({error:'Модуль проверки Android недоступен'})}
   })
 }
 function schedule(){
   clearTimeout(timer)
   if(!document.hidden)timer=setTimeout(()=>check(),Math.max(1500,until-Date.now()+100))
 }
 function message(text){
   progress=text
   const el=document.querySelector('#lxProgress')
   if(el)el.textContent=text
 }
 async function cohort(){
   return tx(s=>{
     if(!s?.ids?.length)s={ids:records.filter(r=>/^\d{5,24}$/.test(r.id)).slice(0,10).map(r=>r.id),done:[],until:0}
     return {state:s,reply:s}
   })
 }
 async function check(manual){
   const explicit=manual!==undefined
   if(!loaded||document.hidden||demo)return
   if(busy){if(explicit)tip('Идёт проверка публикации');return}
   busy=true
   try{
     const s=await cohort()
     if(!s.ids.length)return
     until=Math.max(until,s.until||0)
     const id=manual||s.ids.find(x=>!s.done.includes(x)&&records.some(r=>r.id===x))
     if(!id){message('Проверено '+s.done.length+' из '+s.ids.length+' · пилот завершён');return}
     if(Date.now()<until){
       if(explicit)tip('Пауза · '+Math.ceil((until-Date.now())/1000)+' с')
       schedule();return
     }
     message('Проверено '+s.done.length+' из '+s.ids.length+' · запрос к TikTok')
     until=Date.now()+15000
     await tx(v=>({state:{...v,until}}))
     const data=await request(id)
     until=Math.max(until,Number(data.until)||0)
     if(data.error==='pause'){
       await tx(v=>({state:{...v,until}}));message('Пауза TikTok до '+new Date(until).toLocaleTimeString());schedule();return
     }
     const kind=data.id===id&&Object.hasOwn(labels,data.state)?data.state:'temporary'
     const result=await storage.connect(key,true,(state,rows)=>{
       const row=rows.find(x=>x.id===id)
       if(!row)return {}
       const next={...row}
       const reason=chars(data.error,100)||(data.code?'TikTok '+data.code:'')
       if(hidden(row)&&['network','temporary'].includes(kind)){
         next.availability={...row.availability,reason:'Перепроверка · '+(reason||labels[kind])}
       }else next.availability={state:kind,reason,at:Date.now()}
       if(kind==='available'){
         if(data.author)next.author=chars(data.author,100)
         if(data.caption)next.caption=chars(data.caption,2000)
         if(data.duration>0)next.duration=data.duration
         if(!row.analysis?.local&&coverUrl(data.cover).startsWith('data:')){next.cover=data.cover;next.coverDeferred=false}
       }
       if(state.ids.includes(id)&&!state.done.includes(id))state.done.push(id)
       state.until=until
       return {state,writes:[next],reply:{next,count:state.done.length}}
     })
     if(!result)return
     const i=records.findIndex(x=>x.id===id)
     if(i>=0)records[i]=result.next
     window.lxSeed?.()
     const summary='Проверено '+result.count+' из '+s.ids.length
     message(summary+(until>Date.now()+20000?' · пауза TikTok':''))
     if(i>=0&&dlg.open&&dlg.querySelector('#lookup')?.dataset.post===id){
       if(dlg.querySelector('details[open]'))dlg.querySelector('#lookup').textContent="TikTok · "+status(result.next)
       else edit(i)
     }else if(explicit)tip(status(result.next))
     if(page!==sections.feed)render()
     if(result.count<s.ids.length)schedule()
   }catch{message('Не удалось записать проверку. Проверь доступ к хранилищу.');if(explicit)tip(progress)}
   finally{busy=false}
 }
 window.detailsFor=i=>check(records[i].id)
 const draw=drawScreen
 window.unavailable=()=>{exitFind();page=-20;limit=60;render()}
 drawScreen=()=>{
   if(page===-20&&!searchMode){
     document.body.classList.remove('view-feed','view-home')
     navBar();$('#title').innerHTML=headline('Недоступные')
     const ids=records.flatMap((r,i)=>hidden(r)||['network','temporary'].includes(r.availability?.state)?[i]:[])
     main.innerHTML='<button class=inline onclick="libTab(1)">Назад в библиотеку</button><p class=muted id=lxProgress>'+esc(progress)+'</p>'+
       '<p>Ошибки сети и временные сбои остаются в библиотеке.</p>'+
       ids.slice(0,limit).map(i=>'<button class=item onclick="edit('+i+')">'+cover(i)+'<span>'+esc(titleOf(records[i]))+'<small>'+esc(status(records[i]))+'</small></span></button>').join('')+
       (ids.length>limit?'<button onclick="limit+=60;render()">Ещё</button>':'')
     return
   }
   draw()
   if(!searchMode&&[-2,-3,-1].includes(page)){
     const bar=document.querySelector('.tabs')
     if(bar)bar.insertAdjacentHTML('beforeend','<button onclick="unavailable()">Недоступные · '+records.filter(hidden).length+'</button>')
     main.insertAdjacentHTML('beforeend','<small id=lxProgress>'+esc(progress)+'</small>')
   }
 }
 document.addEventListener('visibilitychange',()=>{if(document.hidden)clearTimeout(timer);else schedule()})
 dlg.addEventListener('close',schedule)
 window.lxSchedule=schedule
 window.addEventListener('likerx-open',schedule)
 if(loaded)schedule()
})()
