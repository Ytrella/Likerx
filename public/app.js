const art=i=>'<div class="art" style="--x:'+i%2*100+'%;--mobile:'+(i%2?93:7)+'%;--y:'+Math.floor(i/2)*50+'%"></div>';const icon=n=>ico(['lib','feed','lib','search','close','back','next'][n])
const $=sel=>document.querySelector(sel)
const main=$('main'),dlg=$('dialog'),q=$('#q')
const esc=t=>String(t??'').replace(/[<>&"']/g,c=>({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;',"'":'&#39;'})[c])
const option=(value,label,selected)=>'<option value="'+esc(value)+'"'+(selected?' selected':'')+'>'+esc(label)+'</option>'
const choices=(arr,v)=>arr.map(g=>option(g,g,key(g)===key(v))).join('')
let page=-10,limit=60,genre='',stage='',records=[],demo=true,loaded=false
function modal(name,body){
 leavePlayer();dlg.innerHTML='<section><b>'+esc(name)+'</b><button aria-label="Закрыть" onclick="dlg.close()">'+ico('close')+'</button></section>'+body
 if(!dlg.open)dlg.showModal()
 dlg.scrollTop=0
}
dlg.addEventListener('close',()=>{if(!dlg.open)dlg.replaceChildren()})
function go(n){
 exitFind();
 limit=60;page=n;genre='';stage='';q.value='';q.hidden=true
 q.placeholder=page===0?'Название или автор':page>=0?'Поиск в папке':'Название, автор или категория'
 render();scrollTo(0,0)
}
function search(){if(!q.hidden){closeFind();return}openFind(true)}
function cover(i){
 const src=!demo&&!records[i].coverDeferred&&coverUrl(records[i].cover)
 if(src)return '<img width="78" height="56" loading="lazy" referrerpolicy="no-referrer" alt="" src="'+esc(src)+'" onerror="this.hidden=true">'
 if(!demo)return icon(1)
 const n=demo?(sampleFolders[i]<0?i===11?5:1:sampleFolders[i]):records[i].folder
 return n>=0&&n<6?art(n):icon(1)
}
function genres(){
 return genreList(records.filter(r=>r.folder===0).flatMap(bookRows))
}
function filters(){
 return '<div class="tools"><select aria-label="Жанр" onchange="genre=this.value;limit=60;render()">'+
 option('','Все жанры',!genre)+option('-','Без жанра',genre==='-')+choices(genres(),genre)+
 '</select><select aria-label="Статус чтения" onchange="stage=this.value;limit=60;render()">'+
 option('','Все статусы',!stage)+choices(stages,stage)+'</select></div>'
}
function resetFilters(){q.value='';genre='';stage='';limit=60;render()}
function libraryView(){
 const term=q.value.trim(),home=!term&&page===-2
 const counts=Array(cats.length).fill(0)
 let queue=0
 for(const r of records){if(r.folder<0)queue++;else counts[r.folder]++}
 const extras=cats.map((_,i)=>i).filter(i=>i>5&&counts[i])
 const {items:list,total}=home?{items:[],total:0}:selectRows(records,page,term,genre,stage,limit,true)
 const name=home?'Мои папки':cats[page]||(term?'Результаты':page===-1?'Сортировка':'Библиотека')
 $('#title').innerHTML=(page>=0?'<button aria-label="Назад" onclick="go(-2)">'+icon(5)+'</button>':'')+'<h2>'+name+'</h2><span>'+String(home?6+extras.length:total).padStart(2,'0')+'</span><button aria-label="Поиск" onclick="search()">'+icon(q.hidden?3:4)+'</button>'
 if(home){
  main.innerHTML='<div class=grid>'+cats.slice(0,6).map((c,i)=>'<button class=tile onclick="go('+i+')">'+art(i)+'<footer><b>'+c+'</b><small>'+String(counts[i]).padStart(2,'0')+'</small></footer></button>').join('')+'</div>'+
    (extras.length?'<div class="morecats">'+extras.map(i=>'<button class="item" onclick="go('+i+')">'+cats[i]+'<small>'+counts[i]+'</small></button>').join('')+'</div>':'')
 }else{
   const showSort=page===-1&&!term&&queue&&!demo
   let html=page===0?filters():showSort?'<button class="action" onclick="sortBox()">Разобрать по подписям</button>':page===-1&&!term&&queue?'<p>Нажми на ролик и выбери одну папку.</p>':''
   html+=list.map(({i,j,title})=>{
    const r=records[i]
    const sub=page<0?[cats[r.folder]||'Выбрать папку',sourceName(r),r.author?'@'+r.author:'',r.date].filter(Boolean).join(' · '):''
    return '<button class=item onclick="edit('+i+','+j+')">'+cover(i)+'<span>'+esc(title)+(sub?'<small>'+esc(sub)+'</small>':'')+'</span>'+icon(6)+'</button>'
   }).join('')
   if(!list.length)html+=(term||genre||stage)?'<p>Совпадений нет.</p><button class=action onclick="resetFilters()">Сбросить фильтры</button>':'<p>'+(page===-1?'Все ролики разобраны ✓':'Папка пуста')+'</p>'
   if(total>limit)html+='<button style="padding:18px" onclick="limit+=60;render()">Показать ещё ↓</button>'
   main.innerHTML=html
 }
}
function problem(){alert('Изменения не сохранены. Проверь место на телефоне и доступ к хранилищу браузера. Если Likerx открыт в двух вкладках, обнови страницу.')}
async function updateRow(i,next){
 if(demo){
   const copy=records.slice();copy[i]=next
   localStorage.setItem(sampleKey(),JSON.stringify(copy))
 }else next=await storage.put(next,records[i].id,records[i])||next
 records[i]=next
}
const videoLinks=(r,i)=>!r.url?'':'<div class="tools">'+(/^\d+$/.test(r.id)?'<button class=action onclick="play('+i+',this)">Смотреть</button>':'')+'<a class=action target="_blank" rel="noopener noreferrer" href="'+esc(r.url)+'">В TikTok</a></div>'+localMembership(i)
function play(i){externalPlayer(i)}
function edit(i,j=0){
 const r=records[i]
 if(r.folder===0)return booksBox(i,j)
 const more=cats.slice(6).map((c,n)=>option(n+6,c,r.folder===n+6)).join('')
 modal('Выбери папку',cover(i)+'<p>'+esc(titleOf(r))+'</p>'+videoLinks(r,i)+
 cats.slice(0,6).map((c,n)=>'<button class="'+(r.folder===n?'active':'')+'" onclick="move('+i+','+n+')">'+c+'</button>').join('')+
 '<label>Другие папки<select id=extra onchange="if(this.value)move('+i+',Number(this.value))"><option value="">Выбрать</option>'+more+'</select></label>'+
 '<button onclick="titleBox('+i+')">Изменить подпись</button>'+
 (r.folder>=0?'<button onclick="move('+i+',-1)">В сортировку</button>':'')+
 (!demo?'<button onclick="sortBox('+i+')">Проверить подпись</button>':''))
}
function titleBox(i){
 const r=records[i]
 modal('Подпись','<label>Краткое название<input id=label maxlength=160 value="'+esc(r.title)+'"></label><button class=active onclick="saveTitle('+i+')">Сохранить</button>')
}
async function saveTitle(i){
 try{await updateRow(i,{...records[i],title:chars($('#label').value),locked:true});dlg.close();render()}catch{problem()}
}
async function move(i,n){
 if(n===0)return booksBox(i)
 const next={...records[i],folder:n,locked:n>=0,checked:n>=0}
 try{await updateRow(i,next);dlg.close();render()}catch{problem()}
}
function genreControl(b){
 return '<label>Жанр<select name="genre" onchange="this.parentNode.nextElementSibling.hidden=this.value!=='+
  "'+'"+'">'+option('','Без жанра',!b.genre)+choices([...new Set([...genres(),b.genre].filter(Boolean))],b.genre)+option('+','Свой жанр…')+'</select></label><label hidden>Свой жанр<input name="custom" maxlength="48"></label>'
}
function oneBook(b={},j=0){
 return '<fieldset><legend>Книга '+(j+1)+'</legend><label>Название<input name="book" maxlength="160" placeholder="Название книги" value="'+esc(b.name)+'"></label><label>Автор<input name="author" maxlength="110" placeholder="Автор" value="'+esc(b.author)+'"></label>'+genreControl(b)+
 '<label>Статус чтения<select name="stage">'+option('','Без статуса',!b.stage)+choices(stages,b.stage)+'</select></label>'+
 '<button type=button class="action removeBook" onclick="removeBook(this)">Убрать из списка</button></fieldset>'
}
function numberBooks(){
 const entries=dlg.querySelectorAll('fieldset')
 entries.forEach((f,i)=>{f.querySelector('legend').textContent='Книга '+(i+1);f.querySelector('.removeBook').hidden=entries.length<=1})
}
function removeBook(btn){btn.closest('fieldset').remove();numberBooks()}
function addBook(){
 const group=$('#books')
 if(group.children.length>=100)return
 group.insertAdjacentHTML('beforeend',oneBook({},group.children.length));numberBooks()
 group.lastElementChild.querySelector('input').focus()
}
function booksBox(i,j=0){
 const r=records[i],books=bookRows(r)
 modal('Книги',videoLinks(r,i)+'<div id=books>'+books.map(oneBook).join('')+'</div><button onclick="addBook()">＋ Ещё книга</button><button class=active onclick="saveBooks('+i+')">Сохранить</button>'+
 (r.folder===0?'<details><summary style="padding:16px 3px">Переместить ролик</summary><select class=wide aria-label="Другая папка" onchange="if(this.value)move('+i+',Number(this.value))"><option value="">Выбрать папку</option>'+cats.slice(1).map((c,n)=>option(n+1,c)).join('')+option(-1,'В сортировку')+'</select></details>':''))
 numberBooks()
 if(j>0)$('#books').children[j]?.scrollIntoView({block:'start'})
}
async function saveBooks(i){
 const books=[]
 for(const f of dlg.querySelectorAll('fieldset')){
    const val=n=>f.querySelector('[name="'+n+'"]').value.trim()
    if(!val('book')&&!val('author'))continue
    const genre=chars(val('genre')==='+'?val('custom'):val('genre'),48)
    if(val('genre')==='+'&&(!genre||['+','-'].includes(genre))){f.querySelector('[name=custom]').focus();return}
    const canonical=genres().find(g=>key(g)===key(genre))||genre
    books.push({name:chars(val('book')),author:chars(val('author'),110),genre:canonical,stage:val('stage')})
 }
 try{
    if(!books.length){dlg.querySelector('[name=book]').focus();return}
    await updateRow(i,{...records[i],folder:0,books,locked:true,checked:true})
    if(genre&&!books.some(b=>genre==='-'?!b.genre:key(b.genre)===key(genre)))genre=''
    if(stage&&!books.some(b=>b.stage===stage))stage=''
    dlg.close();render()
 }catch{problem()}
}
q.oninput=()=>{limit=60;render()}
