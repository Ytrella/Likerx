const paths={
 feed:'M6 4.5H18Q21 4.5 21 7.5V19Q21 22 18 22H6Q3 22 3 19V7.5Q3 4.5 6 4.5ZM7 1.5H17M10 10L15 13.3L10 16.6Z',
 home:'M3 10 12 3 21 10V21H15V14H9V21H3Z',lib:'M3 4v16M8 4v16M13 5l4-1 4 15-4 1Z',pair:'M14 4a8 8 0 1 0 0 16M10 4a8 8 0 1 1 0 16M12 6q-7 6 0 12 7-6 0-12Z',
 grow:'M3 19 10 12 14 15 21 6M14 6H21V13',user:'M17 8A5 5 0 1 1 7 8A5 5 0 0 1 17 8ZM3 21Q4 15 12 15T21 21',
 search:'M18 10.5A7.5 7.5 0 1 1 3 10.5A7.5 7.5 0 1 1 18 10.5M16 16L21 21',
 plus:'M12 4V20M4 12H20',close:'M5 5L19 19M5 19L19 5',next:'M9 5L16 12L9 19',prev:'M15 5L8 12L15 19',play:'M6 4L20 12L6 20Z',pause:'M6 5H9V19H6ZM15 5H18V19H15Z',save:'M6 3H18Q19 3 19 4V21L12 16L5 21V4Q5 3 6 3Z',star:'M12 1Q13 11 23 12Q13 13 12 23Q11 13 1 12Q11 11 12 1Z',
 tune:'M3 7H8M12 7H21M3 17H13M17 17H21M12 7a2 2 0 1 1-4 0 2 2 0 1 1 4 0M17 17a2 2 0 1 1-4 0 2 2 0 1 1 4 0',
 down:'M5 9L12 16L19 9',up:'M5 15L12 8L19 15',back:'M21 12H3M11 4L3 12L11 20',check:'M4 12L9 17L20 6'
}
function ico(k,fill=false){return '<svg viewBox="0 0 24 24" aria-hidden="true" fill="'+(fill?'currentColor':'none')+'" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="'+paths[k]+'"/></svg>'}
document.querySelectorAll('[data-icon]').forEach(x=>x.insertAdjacentHTML('afterbegin',ico(x.dataset.icon)))
const films=[
 ['Ночной заезд','Авто','hero','Траектория · Перевал','На поворотах смотри, как свет отражателей помогает различать границы дороги.','Автомобильная фотография'],
 ['Мир «Дюны»','Книги','cover1','Дюна — Фрэнк Герберт','Жанр · Научная фантастика','Дюна, Фрэнк Герберт'],
 ['База аромата','Парфюмерия','cover2','Парфюмерия · Базовые ноты','Сравни впечатления от аромата сразу после нанесения и через два часа.','Древесные ноты'],
 ['Дальше первого хода','Развитие','cover3','Шахматы · Планирование','До своего хода найди две возможные реакции соперника. Затем сравни продолжения.','Практика принятия решений'],
 ['Форма звука','Техника','cover4','Аудио · Сравнение наушников','Выровняй громкость перед сравнением. Оцени отдельно голос, низкие частоты и детали.','Наушники']
]
const people=[
 ['Алина','alinareads',[1,3],'Собираю фантастику и заметки о мышлении.'],
 ['Марк','markmotion',[0,4],'Индустриальный дизайн, автомобили и звук.'],
 ['Саша','sashanoir',[2,1,4],'Парфюмерия и книги, к которым возвращаюсь.']]
const navItems=[['home','Главная','home'],['feed','Лента','feed'],['library','Библиотека','lib'],['learn','Развитие','grow'],['profile','Профиль','user']]
const sections={home:-10,feed:-16,library:-2,match:-11,learn:-12,profile:-13,sets:-14,stars:-15}
let slide=0,searchMode='',band=0,timer,collectionIndex=-1,profileIndex=-1
function state(){return storage.profile()}
async function change(fn){
 try{await storage.mutate(fn);return true}catch{problem();return false}
}
function toggle(arr,n){const i=arr.indexOf(n);if(i<0)arr.push(n);else arr.splice(i,1)}
function tip(text){clearTimeout(timer);$('#toast').textContent=text;timer=setTimeout(()=>$('#toast').textContent='',1900)}
let feedIndex=null
function route(name){
 if(name==='feed'&&page!==sections.feed)feedIndex=null
 collectionIndex=profileIndex=-1
 go(sections[name])
}
function coverURL(n){return '/'+films[n][2]+'.webp'}
function scene(n){return '<img alt="" src="'+coverURL(n)+'" style="object-position:'+(n===0?'76%':'50%')+' center">'}
function savedButton(i,extra=''){
 const yes=state().stars.includes(i)
 return '<button class="save round '+extra+'" aria-label="'+(yes?'Убрать из сохранённых':'Сохранить видео')+'" aria-pressed="'+yes+'" onclick="saveFilm('+i+',this)">'+ico('save',yes)+'</button>'
}
async function saveFilm(i,btn){
 if(!await change(v=>toggle(v.stars,i)))return
 if(btn.isConnected)btn.outerHTML=savedButton(i)
 if(page!==sections.feed||searchMode)render()
 if(!dlg.open)tip(state().stars.includes(i)?'В библиотеке · Сохранённые':'Убрано из сохранённых')
}
function deck(ids){
 if(!ids.length)return '<p class=empty>Здесь пока пусто.</p>'
 return '<div class=deck>'+ids.map(i=>'<article class=card><div class=poster>'+scene(i)+'<button class=hit aria-label="Смотреть '+films[i][0]+'" onclick="watch('+i+', ['+ids+'])"></button>'+savedButton(i)+'<span class=duration>'+ico('play',true)+' 0:09</span></div><button class=caption onclick="watch('+i+', ['+ids+'])">'+films[i][0]+'</button><small>'+films[i][1]+'</small></article>').join('')+'</div>'
}
function hero(){
 const i=featured(),f=films[i]
 return '<article class="hero">'+scene(i)+'<span class=tag>'+ico('star',true)+' В фокусе</span><h1>'+f[0]+'</h1><small>'+f[1]+' · Демо</small><div class=heroctrl><button class="primary pill" onclick="watch('+i+')">'+ico('play',true)+'Смотреть</button>'+savedButton(i)+'</div><div class="slide inline"><div class=dots>'+[0,1,2].map(n=>'<button aria-label="Слайд '+(n+1)+'" class="'+(n===slide?'sel':'')+'" onclick="slide='+n+';render()"></button>').join('')+'</div>'+round('prev','Предыдущий','step(-1)')+round('next','Следующий','step(1)')+'</div></article>'
}
function round(icon,label,fn){return '<button class=round aria-label="'+label+'" onclick="'+fn+'">'+ico(icon)+'</button>'}
function step(n){slide=(slide+n+3)%3;render()}
function topicBox(){
 const current=state().topic
 modal('Фокус ленты','<p class=muted>Выбранная тема поднимется первой в демоленте. Сохранённые ролики останутся на месте.</p>'+[-1,0,1,2,3,4].map(n=>'<button class="'+(n===current?'active':'')+'" onclick="focusOn('+n+')">'+(n<0?'Все интересы':films[n][1])+'</button>').join(''))
}
async function focusOn(n){await change(v=>v.topic=n);feedIndex=null;slide=0;dlg.close();render()}
function order(){
 const first=state().topic
 const all=[0,1,4,3,2]
 return first<0?all:[first,...all.filter(i=>i!==first)]
}
function featured(){return order()[slide]}
function homePage(){
 const n=state().topic,ids=order().filter(i=>i!==featured())
 main.innerHTML=hero()+'<div class=row><h2>Для тебя</h2><button class="topic" onclick="topicBox()">'+ico('tune')+(n<0?'Интересы':films[n][1])+'</button></div>'+deck(ids)
 swipe($('.hero'),'x',step)
}
function swipe(el,axis,fn){
 let start
 el.ontouchstart=e=>start=e.touches[0]
 el.ontouchend=e=>{
   if(!start)return
   const x=start.clientX-e.changedTouches[0].clientX,y=start.clientY-e.changedTouches[0].clientY
   const delta=axis==='x'?x:y
   if(Math.abs(delta)>48 && Math.abs(delta)>Math.abs(axis==='x'?y:x)*1.3)fn(Math.sign(delta))
   start=null
 }
}
function tabs(names,active,handler){
 return '<div class=tabs>'+names.map((name,i)=>'<button class="'+(active===i?'sel':'')+'" onclick="'+handler+'('+i+')">'+esc(name)+'</button>').join('')+'</div>'
}
function libTab(i){go([-2,-3,-1,-15,-14][i])}
function navBar(){
 const now=page===-11?'profile':page>=-3||page===-14||page===-15?'library':navItems.find(a=>sections[a[0]]===page)?.[0]
 $('nav').innerHTML=navItems.map(([k,t,i])=>'<button class="'+(now===k?'active':'')+'" onclick="route(\''+k+'\')">'+ico(i)+'<span>'+t+'</span></button>').join('')
}
function headline(name,button=''){return '<div class=row><h1>'+esc(name)+'</h1>'+button+'</div>'}
function render(){
 drawScreen()
 for(const el of document.querySelectorAll('.tabs .sel')){
   const strip=el.parentElement
   strip.scrollLeft=Math.max(0,el.getBoundingClientRect().left-strip.getBoundingClientRect().left-(strip.clientWidth-el.offsetWidth)/2)
 }
}
function drawScreen(){
 const isFeed=page===sections.feed&&!searchMode
 document.body.classList.toggle('view-feed',isFeed)
 document.body.classList.toggle('view-home',page===sections.home&&!searchMode)
 if(!isFeed&&main.querySelector('video')){main.querySelector('video').pause();current=-1}
 navBar()
 $('#title').className='';$('#title').innerHTML=''
 if(searchMode==='global')return results()
 if(isFeed){
   const ids=order()
   main.innerHTML='<div id="stream" class="player"></div>'
   watch(feedIndex??ids[0],ids,true)
   return
 }
 if(page===-10)return homePage()
 if(page===-11)return matchPage()
 if(page===-12)return learning()
 if(page===-13)return myProfile()
 const bar=tabs(['Папки','Все видео','Сортировка · '+records.filter(r=>r.folder<0).length,'Сохранённые','Коллекции'],[-2,-3,-1,-15,-14].indexOf(page),'libTab')
 if(page===-14)return collections(bar)
 if(page===-15){main.innerHTML=headline('Библиотека')+bar+(state().stars.length?deck(state().stars):'<p>Нажми на закладку у ролика в ленте, чтобы вернуться к нему здесь.</p>');return}
 libraryView()
 if(page<0){
   $('#title').innerHTML=headline('Библиотека',demo?'<small>Демо</small>':'')+bar
   if(demo)main.insertAdjacentHTML('beforeend','<p class=muted>Это примеры. Загрузи свои лайки через «Импорт».</p>')
 }else $('#title').className='folderTitle'
 if(page<0)$('#title').className=''
}
function exitFind(){searchMode='';q.value='';q.hidden=true;$('#find').hidden=true;$('#scopes').innerHTML='';$('#title').className=''}
function closeFind(){exitFind();render()}
function openFind(local=false){
 exitFind();searchMode=local?'local':'global';band=0;limit=60
 q.placeholder=local?'Название или автор':'Видео, авторы, коллекции, люди'
 $('#find').hidden=false;q.hidden=false;render();q.focus();scrollTo(0,0)
}
function pickScope(i){band=i;limit=60;render()}
function results(){
 $('#scopes').innerHTML=tabs(['Мои видео','Лента','Match','Коллекции','Люди'],band,'pickScope')
 const matches=str=>fields(q.value).every(w=>key(str).includes(w))
 if(band===0){
   const list=selectRows(records,-3,q.value,'','',limit+1)
   const saved=state().stars.filter(n=>matches(films[n].join(' ')))
   main.innerHTML=(saved.length?deck(saved):'')+list.slice(0,limit).map(({i,title})=>'<button class=item onclick="edit('+i+')">'+cover(i)+'<span>'+esc(title)+'<small>'+esc(cats[records[i].folder]||'Сортировка')+'</small></span>'+ico('next')+'</button>').join('')+(list.length>limit?'<button class=action onclick="limit+=60;render()">Ещё</button>':'')
 }else if(band===1)main.innerHTML=deck(films.map((f,i)=>i).filter(i=>matches(films[i].join(' '))))
 else if(band===2){
    const ids=ranked().filter(i=>matches([people[i][0],people[i][1],people[i][3],...people[i][2].map(n=>films[n][1])].join(' ')))
    main.innerHTML=ids.length?'<div class=pairs>'+ids.map(personCard).join('')+'</div>':''
 }else if(band===3){const all=sets();main.innerHTML=setsGrid(all.map((s,i)=>i).filter(i=>matches(all[i].name)))}
 else main.innerHTML=people.map((p,i)=>matches(p.join(' '))?personCard(i):'').join('')
 if(!main.textContent.trim())main.innerHTML='<p class=empty>Совпадений нет.</p>'
}
function sets(){return [{name:'Дизайн в движении',ids:[0,4,2]},{name:'Миры и стратегии',ids:[1,3]},...state().lists]}
function setsGrid(indexes){
 if(!indexes.length)return ''
 const all=sets()
 return '<div class=pairs>'+indexes.map(i=>{
   const s=all[i]
   return '<button class=collection onclick="seeSet('+i+')">'+(s.ids.length?scene(s.ids[0]):'')+'<div><h2>'+esc(s.name)+'</h2><small>'+(s.ids.length+selectedImports(s).length)+' видео · '+(i<2?'Демо':'Личная')+'</small></div></button>'
 }).join('')+'</div>'
}
function seeSet(i){exitFind();collectionIndex=i;page=-14;limit=60;render();scrollTo(0,0)}
function collections(bar){
 const list=sets(),s=list[collectionIndex]
 if(!s){main.innerHTML=headline('Библиотека')+bar+'<div class=row><h2>Коллекции</h2><button onclick="newSet()">'+ico('plus')+' Создать</button></div>'+setsGrid(list.map((s,i)=>i));return}
 main.innerHTML='<button class=inline onclick="route(\'sets\')">'+ico('back')+' Коллекции</button>'+headline(s.name,collectionIndex>=2?'<button onclick="chooseSet('+collectionIndex+')">Изменить</button>':'<button onclick="copySet('+collectionIndex+')">В библиотеку</button>')+importCards(s)+(s.ids.length||!selectedImports(s).length?deck(s.ids):'')
}
async function copySet(i){let s=sets()[i];await change(v=>v.lists.push({name:s.name+' · копия',ids:s.ids}));seeSet(sets().length-1)}
function newSet(){
 modal('Личная коллекция','<label>Название<input maxlength="60" id=setname placeholder="Моя подборка"></label><button class=active onclick="createSet()">Продолжить</button>')
}
async function createSet(){
 let name=chars($('#setname').value,60)
 if(!name)return $('#setname').focus()
 if(await change(v=>v.lists.push({name,ids:[]})))chooseSet(sets().length-1)
}
function chooseSet(i){
 const s=sets()[i]
 modal(s.name,'<p class=muted>Выбери ролики из демоленты. Свои видео добавляй из карточки через «Мои коллекции».</p>'+films.map((f,n)=>'<label class=check><input type=checkbox value="'+n+'" '+(s.ids.includes(n)?'checked':'')+'>'+f[0]+'</label>').join('')+'<button class=active onclick="setVideos('+i+')">Сохранить</button>')
}
async function setVideos(i){
 const ids=Array.from(dlg.querySelectorAll('input:checked'),el=>+el.value)
 if(await change(v=>v.lists[i-2].ids=ids)){dlg.close();seeSet(i)}
}
function personCard(i){
 const p=people[i],v=state(),unique=p[2].filter(n=>!v.stars.includes(n))
 return '<div class=panel><button class="inline wide" onclick="person('+i+')"><div class=avatar>'+p[0][0]+'</div><div><h3>'+p[0]+'</h3><small>@'+p[1]+' · Демо</small></div>'+ico('next')+'</button><p>'+p[3]+'</p><div class=chips>'+p[2].map(n=>'<button onclick="watch('+n+')">'+films[n][1]+'</button>').join('')+'</div><button class=pill onclick="person('+i+')">Новые для тебя · '+unique.length+'</button></div>'
}
function person(i){exitFind();profileIndex=i;page=-11;render();scrollTo(0,0)}
async function follow(i){await change(v=>toggle(v.follows,i));render()}
function ranked(){
 const v=state()
 const rank=i=>people[i][2].reduce((n,k)=>n+(v.topic===k?3:0)+Number(v.stars.includes(k)),0)
 return [0,1,2].sort((a,b)=>rank(b)-rank(a))
}
function matchPage(){
 const p=people[profileIndex],v=state()
 if(!p){
  main.innerHTML=headline('Match','<small>Демо</small>')+'<p class=muted>Тестовые профили по интересам. На порядок влияют закладки и фокус ленты.</p><div class=pairs>'+ranked().map(personCard).join('')+'</div>';return
 }
 const ids=p[2].filter(i=>!v.stars.includes(i))
 main.innerHTML='<button class=inline onclick="route(\'match\')">'+ico('back')+' Match</button><div class=panel><div class=row><div class=inline><span class=avatar>'+p[0][0]+'</span><div><h2>'+p[0]+'</h2><small>@'+p[1]+' · Демо</small></div></div><button class="pill primary" onclick="follow('+profileIndex+')">'+(v.follows.includes(profileIndex)?'Отписаться':'Подписаться')+'</button></div><p>'+p[3]+'</p><small>Подписка сохраняется только на устройстве.</small></div><div class=row><h2>Нет в твоих закладках</h2></div>'+(ids.length?deck(ids):'<p>Все ролики уже у тебя.</p>')+'<div class=row><h2>Открытая коллекция</h2></div>'+deck(p[2])
}
const programs=[['Чтение','Дюна — Фрэнк Герберт',1,['Открыть карточку книги','Прочитать первую главу','Записать один вопрос по сюжету']],['Композиция','Съёмка в сумерках',0,['Выбрать точку съёмки','Найти ведущие линии в кадре','Сравнить два снимка']],['Шахматы','Расчёт вариантов',3,['Поставить позицию','Найти два хода соперника','Сравнить последствия']]]
let program=0
function chooseProgram(i){program=i;render()}
async function checkTask(i){const id=10*program+i;await change(v=>toggle(v.done,id));render()}
function learning(){
 const p=programs[program],v=state(),n=p[3].filter((x,i)=>v.done.includes(program*10+i)).length
 main.innerHTML=headline('Развитие','<small>Демопрограммы</small>')+tabs(programs.map(p=>p[0]),program,'chooseProgram')+'<div class=pairs><button class=collection onclick="watch('+p[2]+')">'+scene(p[2])+'<div><h2>'+p[1]+'</h2>'+ico('play',true)+' Смотреть · 0:09</div></button><div class=panel><div class=row><h3>Мои шаги</h3><small class=metric>'+n+' из 3</small></div><div class=meter><div style="width:'+n/3*100+'%"></div></div>'+p[3].map((x,i)=>'<label class=check><input type=checkbox onchange="checkTask('+i+')" '+(v.done.includes(program*10+i)?'checked':'')+'>'+x+'</label>').join('')+'</div></div><p class=muted>Занимайся в своём темпе. Прогресс хранится на этом устройстве.</p>'
}
function myProfile(){
 const v=state()
 main.innerHTML=headline('Профиль')+'<div class=pairs><div class=panel><div class=inline><div class=avatar>А</div><div><h2>Артём</h2><small>Тестовый профиль</small></div></div><p class=metric>'+v.stars.length+' закладок · '+v.lists.length+' коллекций · '+v.done.length+' шагов</p><div class=tools><button class=pill onclick="profileBox()">Вход TikTok</button><button class=pill onclick="importBox()">Импорт</button></div></div><div class=panel><h3>Мои разделы</h3><button class="item match-link" onclick="route(\'match\')">'+ico('pair')+'<span>Match</span>'+ico('next')+'</button><button class=item onclick="libTab(3)">Сохранённые '+ico('next')+'</button><button class=item onclick="route(\'sets\')">Коллекции '+ico('next')+'</button><button class=item onclick="topicBox()">Фокус ленты '+ico('next')+'</button></div></div><div class=row><h2>Подписки · '+v.follows.length+'</h2></div><div class=pairs>'+v.follows.map(personCard).join('')+'</div><p class=muted>Рекомендации и люди демонстрационные. Соединения с другими пользователями нет.</p>'
}
let lastWheel=0,current=-1,playlist=[],lastTap=0
function leavePlayer(){
 if(!dlg.classList.contains('player'))return
 dlg.endOriginal?.();dlg.endOriginal=null
 dlg.querySelector('video')?.pause();dlg.replaceChildren();dlg.className='';current=-1
}
dlg.addEventListener('close',()=>{if(!dlg.open)leavePlayer()})
function externalPlayer(i){
 const r=records[i]
 if(!/^\d+$/.test(r.id))return
 const draft=document.createDocumentFragment(),top=dlg.scrollTop
 while(dlg.firstChild)draft.append(dlg.firstChild)
 dlg.className='player external'
 const restore=()=>{
   leavePlayer()
   dlg.append(draft);dlg.scrollTop=top
   if(!dlg.open)dlg.showModal()
   dlg.removeEventListener('cancel',cancel)
 }
 const cancel=e=>{e.preventDefault();restore()}
 dlg.addEventListener('cancel',cancel)
 dlg.resume=restore
 dlg.innerHTML='<div class=playerhead><small>TikTok</small>'+round('close','Закрыть','dlg.resume()')+'</div><iframe title="Ролик TikTok" allowfullscreen referrerpolicy="no-referrer"></iframe><div class=playerfoot><div class=row><button class=action onclick="dlg.resume()">К карточке</button><a rel="noopener noreferrer" target="_blank" href="'+esc(r.url)+'">В TikTok</a></div></div>'
 dlg.endOriginal=monitorOriginal(dlg,r.id,scope)
 if(!dlg.open)dlg.showModal()
}
function rotate(n){
 if(current>=0&&playlist.length>1)watch(playlist[(playlist.indexOf(current)+n+playlist.length)%playlist.length],playlist,!!$('#stream')&&!dlg.open)
}
function pauseFilm(){const v=$('.player video');if(v.paused)v.play().catch(()=>{});else v.pause()}
function showInfo(){
 const sheet=$('#info'),v=$('.player video')
 sheet.hidden=!sheet.hidden
 if(!sheet.hidden)v.pause()
}
function watch(i,ids=[0,1,4,3,2],inline=false){
 leavePlayer();current=i;playlist=ids
 const host=inline?$('#stream'):dlg
 if(inline)feedIndex=i
 const f=films[i];host.className=ids.length===1?'player single':'player'
 const first=inline?'<span class="feedcount">'+(ids.indexOf(i)+1)+' / '+ids.length+'</span>':round('close','Закрыть','dlg.close()')
 host.innerHTML='<video playsinline muted loop preload="auto" aria-label="'+esc(f[0])+'" src="/clip'+i+'.mp4"></video><div class=playerhead>'+first+'<div class=tag>Демо · без звука</div>'+savedButton(i)+'</div><div class=playerfoot><small>'+f[1]+'</small><h2>'+f[0]+'</h2><div class=row><div class=inline><button class=round id=playtoggle aria-label="Пуск или пауза" onclick="pauseFilm()">'+ico('play',true)+'</button><button class=pill onclick="showInfo()">Подробнее</button></div><div class=inline>'+round('up','Предыдущее видео','rotate(-1)')+round('down','Следующее видео','rotate(1)')+'</div></div><input id=seek type=range aria-label="Перемотка" min=0 max=900 step=1 value=0></div><div class=sheet id=info hidden><section><b>'+f[3]+'</b>'+round('close','Скрыть','showInfo()')+'</section><p>'+f[4]+'</p><small>Деморолик · 9 секунд</small></div>'
 if(!inline&&!dlg.open)dlg.showModal()
 const v=host.querySelector('video'),s=$('#seek'),toggleBtn=$('#playtoggle')
 v.ontimeupdate=()=>s.value=Math.round(v.currentTime*100)
 s.oninput=()=>v.currentTime=s.value/100
 v.onplay=()=>toggleBtn.innerHTML=ico('pause',true)
 v.onpause=()=>toggleBtn.innerHTML=ico('play',true)
 v.onerror=()=>{if(v.isConnected)toggleBtn.parentNode.textContent='Не удалось открыть ролик'}
 v.onclick=()=>{if(Date.now()-lastTap<330){showInfo();lastTap=0}else{lastTap=Date.now();pauseFilm()}}
 swipe(v,'y',rotate)
 if(inline){
   v.onended=()=>rotate(1);v.loop=false
   host.onwheel=e=>{if(Math.abs(e.deltaY)>16&&Date.now()-lastWheel>550&&$('#info').hidden){lastWheel=Date.now();rotate(Math.sign(e.deltaY))}}
 }
 v.play().catch(()=>{})
}
document.addEventListener('keydown',e=>{if(current<0||(!dlg.open&&!$('#stream'))||(!$('#info')?.hidden))return;if(e.key==='ArrowDown')rotate(1);if(e.key==='ArrowUp')rotate(-1)})
function selectedImports(list){
 if(demo||!list.sources?.length)return []
 const source=new Set(list.sources)
 return records.flatMap((r,i)=>source.has(r.id)||r.aliases?.some(a=>source.has(a))?[i]:[])
}
function localMembership(i){
 return '<details><summary style="padding:12px 0">Мои коллекции</summary><div id=members>'+memberRows(i)+'</div><div class=inline><input style="margin:0" id=localList maxlength="60" placeholder="Новая коллекция"><button class=action onclick="addLocalList('+i+')">Создать</button></div></details>'
}
function memberRows(i){
 const r=records[i]
 return state().lists.map((list,n)=>'<label class=check><input type=checkbox '+([r.id,...(r.aliases||[])].some(id=>list.sources?.includes(id))?'checked':'')+' onchange="membership('+i+','+n+',this)">'+esc(list.name)+'</label>').join('')
}
async function membership(i,n,el){
 const row=records[i],checked=el.checked
 if(!await change(v=>{
   const s=v.lists[n]
   s.sources=(s.sources||[]).filter(id=>id!==row.id&&!row.aliases?.includes(id))
   if(checked)s.sources.push(row.id)
 }))el.checked=!checked
 if(page===-14)render()
}
async function addLocalList(i){
 const input=$('#localList'),members=$('#members'),id=records[i].id
 const name=chars(input.value,60)
 if(!name)return input.focus()
 input.value=''
 if(await change(v=>v.lists.push({name,ids:[],sources:[id]}))){
   if(members.isConnected)members.innerHTML=memberRows(i)
 }else if(!input.value)input.value=name
}
function importCards(s){
 const ids=selectedImports(s)
 return ids.slice(0,limit).map(i=>'<button class=item onclick="edit('+i+')">'+cover(i)+'<span>'+esc(titleOf(records[i]))+'</span>'+ico('next')+'</button>').join('')+(ids.length>limit?'<button class=action onclick="limit+=60;render()">Ещё</button>':'')
}
