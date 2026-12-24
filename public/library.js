const cats=['Книги','Техника','Парфюмерия','Спорт','Авто','Стиль','Саморазвитие','Аниме','Рецепты','Финансы','Уход','Игры','Музыка']
const stages=['Хочу прочитать','Читаю','Прочитано']
const chars=(t,n=160)=>typeof t==='string'?t.normalize('NFC').replace(/\s+/gu,' ').trim().slice(0,n):''
const key=t=>String(t).toLowerCase().replace(/ё/g,'е').trim()
const fields=(t)=>key(t).split(/\s+/).filter(Boolean)
const labelOf=b=>[b.name,b.author].filter(Boolean).join(' — ')
function splitBooks(text){
 return String(text||'').split(' · ').filter(Boolean).slice(0,100).map(str=>{
   const parts=str.split(' — '),author=parts.length>1?parts.pop():''
   return {name:parts.join(' — '),author,genre:suggestGenre(str),stage:''}
 })
}
function bookRows(r){
 return r.books?.length?r.books:[{name:'',author:'',genre:'',stage:''}]
}
function titleOf(r){
 if(r.folder===0)return bookRows(r).map(labelOf).filter(Boolean).join(' · ')||'Указать книгу'
 return r.title || (r.id.startsWith('short:')?'Короткая ссылка · '+r.url.split('/').at(-2):'TikTok · '+r.id)
}
function selectRows(records,page,text='',genre='',stage=''){
 const words=fields(text),out=[]
 for(let i=0;i<records.length;i++){
   const r=records[i]
   if(page!==-3 && page!==-2 && r.folder!==page)continue
   const books=page===0?bookRows(r):[null]
   for(let j=0;j<books.length;j++){
     const book=books[j]
     if(book && ((genre==='-'?book.genre:genre && key(book.genre)!==key(genre))||(stage && book.stage!==stage)))continue
     const title=book?labelOf(book)||'Указать книгу':titleOf(r)
     if(words.length){
       const stack=key([title,cats[r.folder],sourceName(r),r.caption,r.author,r.id,r.date,book?.genre,book?.stage].join(' '))
       if(!words.every(w=>stack.includes(w)))continue
     }
     out.push({i,j,title})
   }
 }
 return out
}
function assignCaption(r,text){
 const {folder,title}=classifyCaption(text)
 const next={...r,checked:true}
 if(!r.locked && r.folder<0){
    next.folder=folder
    if(folder===0){
      next.books=splitBooks(title)
      if(next.books.length===1 && !next.books[0].genre)next.books[0].genre=suggestGenre(text)
    }else if(title && !next.title)next.title=title
 }
 return next
}
function coverUrl(value){
 if(typeof value!=='string'||value.length>100000)return ''
 if(/^data:image\/jpeg;base64,\/9j\/[A-Za-z0-9+/]+=*$/.test(value))return value
 if(value.length>4096)return ''
 try{
  const u=new URL(value)
  if(u.protocol==='https:'&&!u.port&&!u.username&&!u.password&&/^[a-z0-9.-]+\.tiktokcdn(?:-eu|-us)?\.com$/.test(u.hostname))return u.href
 }catch{}
 return ''
}
function sourceName(r){
 return [r.sources?.like!=null?'Лайк':'',r.sources?.favorite!=null?'Избранное':''].filter(Boolean).join(' · ')
}
function cleanRecord(raw){
 if(!raw||typeof raw.url!=='string')return null
 const [item]=parseShared(raw.url)
 if(!item||item.id!==raw.id)return null
 if(raw.folder!=null&&(!Number.isInteger(raw.folder)||raw.folder < -1||raw.folder>=cats.length))return null
 const r={...item,date:chars(raw.date,20),folder:Number.isInteger(raw.folder)&&cats[raw.folder]?raw.folder:-1,
   title:chars(raw.title),locked:raw.locked===true,checked:raw.checked===true,added:Number(raw.added)||0}
 if(raw.sources)r.sources=Object.fromEntries(['like','favorite'].filter(k=>typeof raw.sources[k]==='string').map(k=>[k,chars(raw.sources[k],20)]))
 if(coverUrl(raw.cover))r.cover=coverUrl(raw.cover)
 if(raw.author)r.author=chars(raw.author,100)
 if(raw.caption)r.caption=chars(raw.caption,2000)
 if(Number.isInteger(raw.duration)&&raw.duration>0)r.duration=raw.duration
 if(Array.isArray(raw.aliases))r.aliases=raw.aliases.filter(a=>typeof a==='string'&&a.startsWith('short:')&&parseShared(a.slice(6))[0]?.id===a)
 if(Array.isArray(raw.books))r.books=raw.books.slice(0,100).map(b=>({
   name:chars(b?.name),author:chars(b?.author,110),genre:chars(b?.genre,48),stage:stages.includes(b?.stage)?b.stage:''
 }))
 return r
}
function parseBackup(text){
 const json=JSON.parse(text)
 if(json?.format!=='likerx:1'||!Array.isArray(json.rows)||json.rows.length>150000)throw Error('Это не резервная копия Likerx.')
 const rows=json.rows.map(cleanRecord)
 if(rows.some(r=>!r))throw Error('Повреждённая копия. Библиотека не изменена.')
 return rows
}
function uniqueRows(rows,existing){
 const seen=new Set(existing.flatMap(r=>[r.id,...(r.aliases||[])]))
 return rows.filter(r=>{if(seen.has(r.id))return false;seen.add(r.id);return true})
}
const sampleTitles=['Атомные привычки — Джеймс Клир','1984 — Джордж Оруэлл','Дюна — Фрэнк Герберт','Обзор мыши WLmouse Beast X Mini Pro','Наушники ZiiGaat Doscinco для CS2','Oud Wood — Tom Ford','Fahrenheit — Dior','Техника подтягиваний','Mazda 6 2.5 Turbo — обзор салона','BMW M5 F90 — обвес CS','Зимние куртки свободного кроя','Кроссовки для бега','Беспроводные наушники для тренировок']
const sampleFolders=[0,0,0,1,1,2,2,3,4,4,5,-1,-1]
let scope=''
function sampleKey(){return 'lxSample5'+scope}
async function currentScope(){
 const response=await fetch('/auth/status',{cache:'no-store'})
 if(!response.ok)throw Error('Сеанс недоступен')
 const state=await response.json()
 if(state.name&&!state.account)throw Error('Не удалось определить профиль')
 return state.account?':'+state.account:''
}
function samples(){
 const old=!scope&&JSON.parse(localStorage.likerx||'null')
 return JSON.parse(localStorage.getItem(sampleKey())||'null')||sampleTitles.map((title,i)=>({
    id:'demo'+i,title,folder:old?.[i]??sampleFolders[i],books:i<3?splitBooks(title):[]
 }))
}
// Keep the previous localStorage snapshot for compatibility. Import it only once.
const storage=(()=>{
 let db
 function run(mode,work){
  return new Promise((ok,fail)=>{
   const tx=db.transaction(['posts','info'],mode),store=tx.objectStore('posts'),info=tx.objectStore('info')
   tx.onabort=()=>fail(tx.error||Error('Не удалось записать библиотеку'))
   let value
   tx.oncomplete=()=>ok(value?.result)
   try{value=work(store,info)}catch(err){tx.abort();fail(err)}
  })
 }
 async function open(){
   db=await new Promise((ok,fail)=>{
     const req=indexedDB.open('Likerx'+scope,1)
     req.onupgradeneeded=()=>{
       req.result.createObjectStore('posts',{keyPath:'id'})
       req.result.createObjectStore('info')
     }
     req.onsuccess=()=>ok(req.result)
     req.onerror=()=>fail(req.error)
   })
   db.onversionchange=()=>db.close()
   if(!await run('readonly',(_,i)=>i.get('migrated'))){
     const legacy=scope?[]:JSON.parse(localStorage.getItem('lx3')||'[]')
     const rows=legacy.map(cleanRecord)
     if(rows.some(r=>!r))throw Error('Не удалось перенести старую библиотеку.')
     await run('readwrite',(posts,info)=>{
       rows.forEach((r,i)=>posts.put({...r,added:rows.length-i,locked:r.folder>=0}))
       info.put(true,'migrated')
     })
   }
   return (await run('readonly',s=>s.getAll())).sort((a,b)=>b.added-a.added)
 }
 const add=rows=>run('readwrite',s=>{for(const r of rows)s.add(r)})
 const put=(r,old)=>run('readwrite',s=>{
   if(old&&old!==r.id){s.delete(old);s.add(r)}else s.put(r)
 })
 const merge=(id,r)=>run('readwrite',s=>{s.put(r);s.delete(id)})
 return {open,add,put,merge}
})()
function pendingOrder(rows,now=Date.now()){
 return rows.flatMap((r,i)=>r.folder<0&&!r.checked&&!r.locked&&!(r.retryAt>now)?[i]:[])
  .sort((i,j)=>(rows[i].failures||0)-(rows[j].failures||0)||(rows[i].retryAt||0)-(rows[j].retryAt||0))
}
function mergeShort(full,short){
 const protectedKeys=['folder','title','books']
 if(full.locked&&short.locked&&protectedKeys.some(k=>JSON.stringify(full[k])!==JSON.stringify(short[k])))return null
 if(full.books?.length&&short.books?.length&&JSON.stringify(full.books)!==JSON.stringify(short.books))return null
 const chosen=short.locked&&!full.locked?short:full
 return {...full,...(short.sources?{sources:{...short.sources,...full.sources}}:{}),folder:chosen.folder,locked:chosen.locked,title:chosen.title||full.title||short.title,
  books:full.books?.length?full.books:short.books,date:full.date||short.date,
  aliases:[...new Set([...(full.aliases||[]),short.id])]}
}
