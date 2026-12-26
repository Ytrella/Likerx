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
// Records are replaced on edit. Only cache normalized text for annotated rows.
const indexedText=new WeakMap()
const plainLabels=['tiktok ·','tiktok · лайк','tiktok · избранное','tiktok · лайк избранное']
function matchesRow(r,words){
 if(r.folder===-1&&r.sources?.share==null&&!r.caption&&!r.author&&!r.title&&!r.id.startsWith('short:')){
   const tags=plainLabels[(r.sources?.like!=null?1:0)+(r.sources?.favorite!=null?2:0)]
   for(const w of words)if(!tags.includes(w)&&!r.id.includes(w)&&!r.date?.includes(w))return false
   return true
 }
 let stack=indexedText.get(r)
 if(stack===undefined){
   stack=key([titleOf(r),cats[r.folder],sourceName(r),r.caption,r.author,r.id,r.date].join(' '))
   indexedText.set(r,stack)
 }
 return words.every(w=>stack.includes(w))
}
function selectRows(records,page,text='',genre='',stage='',take=Infinity,countAll=false){
 const words=fields(text),out=[]
 let total=0
 for(let i=0;i<records.length;i++){
   const r=records[i]
   if(page!==-3 && page!==-2 && r.folder!==page)continue
   if(page!==0){
     if(words.length&&!matchesRow(r,words))continue
     if(total++<take)out.push({i,j:0,title:titleOf(r)})
     if(!countAll&&total>=take)break
     continue
   }
   const books=bookRows(r)
   for(let j=0;j<books.length;j++){
     const book=books[j]
     if((genre==='-'?book.genre:genre && key(book.genre)!==key(genre))||(stage && book.stage!==stage))continue
     const title=labelOf(book)||'Указать книгу'
     if(words.length){
       const stack=key([title,cats[r.folder],sourceName(r),r.caption,r.author,r.id,r.date,book.genre,book.stage].join(' '))
       if(!words.every(w=>stack.includes(w)))continue
     }
     if(total++<take)out.push({i,j,title})
     if(!countAll&&total>=take)return out
   }
 }
 return countAll?{items:out,total}:out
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
 return [r.sources?.like!=null?'Лайк':'',r.sources?.favorite!=null?'Избранное':'',r.sources?.share!=null?'Поделиться':''].filter(Boolean).join(' · ')
}
function cleanRecord(raw){
 if(!raw||typeof raw.url!=='string')return null
 const [item]=parseShared(raw.url)
 if(!item||item.id!==raw.id)return null
 if(raw.folder!=null&&(!Number.isInteger(raw.folder)||raw.folder < -1||raw.folder>=cats.length))return null
 const r={...item,date:chars(raw.date,20),folder:Number.isInteger(raw.folder)&&cats[raw.folder]?raw.folder:-1,
   title:chars(raw.title),locked:raw.locked===true,checked:raw.checked===true,added:Number.isSafeInteger(raw.added)?raw.added:0}
 for(const k of ['retryAt','failures'])if(Number.isSafeInteger(raw[k])&&raw[k]>=0)r[k]=raw[k]
 if(typeof raw.available==='boolean')r.available=raw.available
 if(!r.locked&&r.folder>=0&&raw.autoFolder===true)r.autoFolder=true
 const status=raw.availability
 if(status&&['available','private','deleted','missing','region','network','temporary','unchecked'].includes(status.state)&&
    Number.isSafeInteger(status.at)&&status.at>0){
   r.availability={state:status.state,at:status.at,reason:chars(status.reason,200)}
 }
 if(raw.sources)r.sources=Object.fromEntries(['like','favorite','share'].filter(k=>typeof raw.sources[k]==='string').map(k=>[k,chars(raw.sources[k],20)]))
 const cover=coverUrl(raw.cover)
 if(cover){
   r.cover=cover
   // Restoring a backup must not contact a CDN on behalf of its author.
   if(cover.startsWith('https:'))r.coverDeferred=true
 }
 // Preserve portable evidence only. A backup cannot prove an Android file grant.
 if(raw.analysis&&typeof raw.analysis==='object'){
   const a=raw.analysis
   r.analysis={}
   for(const k of ['title','author','width','height','speech'])if(typeof a[k]==='string')r.analysis[k]=chars(a[k],1400)
   if(a.filtered===true&&typeof a.ocr==='string'){r.analysis.ocr=chars(a.ocr,1100);r.analysis.filtered=true}
   if(Number.isSafeInteger(a.duration)&&a.duration>0)r.analysis.duration=a.duration
   if(typeof a.audio==='boolean')r.analysis.audio=a.audio
 }
 if(raw.author)r.author=chars(raw.author,100)
 if(raw.caption)r.caption=chars(raw.caption,2000)
 if(Number.isInteger(raw.duration)&&raw.duration>0)r.duration=raw.duration
 if(Array.isArray(raw.aliases))r.aliases=raw.aliases.filter(a=>typeof a==='string'&&a.startsWith('short:')&&parseShared(a.slice(6))[0]?.id===a)
 if(Array.isArray(raw.books))r.books=raw.books.slice(0,100).map(b=>({
   name:chars(b?.name),author:chars(b?.author,110),genre:chars(b?.genre,48),stage:stages.includes(b?.stage)?b.stage:''
 }))
 return r
}
function parseLibraryCopy(text){
 const json=JSON.parse(text)
 if(!['likerx:1','likerx:2'].includes(json?.format)||!Array.isArray(json.rows)||json.rows.length>150000)throw Error('Это не резервная копия Likerx.')
 const rows=json.rows.map(cleanRecord)
 if(rows.some(r=>!r))throw Error('Повреждённая копия. Библиотека не изменена.')
 if(json.format==='likerx:1')return {rows}
 const ids=new Set(rows.map(r=>r.id))
 if(ids.size!==rows.length||json.count!==rows.length)throw Error('Неполная копия')
 for(const r of rows)for(const alias of r.aliases||[])ids.add(alias)
 return {rows,profile:cleanProfile(json.profile,ids)}
}
function parseBackup(text){return parseLibraryCopy(text).rows}
function emptyProfile(){return {stars:[],follows:[],done:[],topic:-1,lists:[]}}
function cleanProfile(raw,ids){
 const check=ok=>{if(!ok)throw Error('Повреждены коллекции или настройки копии')}
 const numbers=(a,allowed)=>{
   check(Array.isArray(a)&&a.every(x=>Number.isSafeInteger(x)&&x>=0&&allowed(x)))
   return [...new Set(a)]
 }
 const media=a=>numbers(a,n=>n<films.length)
 check(raw&&Array.isArray(raw.lists)&&Number.isInteger(raw.topic)&&raw.topic>=-1&&raw.topic<films.length)
 const lists=raw.lists.map(list=>{
   check(list&&typeof list.name==='string'&&list.name.length>0&&list.name.length<=256)
   const links=list.sources??[]
   check(Array.isArray(links)&&links.every(id=>typeof id==='string'&&ids.has(id)))
   return {name:list.name,ids:media(list.ids),sources:[...new Set(links)]}
 })
 return {stars:media(raw.stars),follows:numbers(raw.follows,n=>n<people.length),
   done:numbers(raw.done,n=>n%10<programs[Math.floor(n/10)]?.[3].length),topic:raw.topic,lists}
}
// Collections with identical names are paired by occurrence, not collapsed.
function mergeProfile(local,copy){
 const union=(a,b)=>[...new Set([...(a||[]),...(b||[])])]
 const lists=local.lists.slice(),byName=new Map()
 for(const [i,l] of lists.entries()){
   if(!byName.has(l.name))byName.set(l.name,[])
   byName.get(l.name).push(i)
 }
 const seen=new Map()
 for(const l of copy.lists){
   const n=seen.get(l.name)||0,index=byName.get(l.name)?.[n]
   seen.set(l.name,n+1)
   if(index==null)lists.push(l)
   else{
     const old=lists[index]
     lists[index]={name:l.name,ids:union(old.ids,l.ids),sources:union(old.sources,l.sources)}
   }
 }
 return {stars:union(local.stars,copy.stars),follows:union(local.follows,copy.follows),
   done:union(local.done,copy.done),topic:local.topic===-1?copy.topic:local.topic,lists}
}
function uniqueRows(rows,existing){
 const seen=new Set(existing.flatMap(r=>[r.id,...(r.aliases||[])]))
 return rows.filter(r=>{if(seen.has(r.id))return false;seen.add(r.id);return true})
}
// Adapted from Dot's enrich/plan in experiments/archive-v10/CONNECT-v10.patch.
// In v10 an empty date still denotes membership. Only a missing key means absent.
function enrichImport(old,incoming){
 let next=old
 for(const name of ['like','favorite','share']){
   const date=incoming.sources?.[name],known=old.sources?.[name]
   if(typeof date==='string'&&(known==null||(!known&&date))){
     next={...next,sources:{...next.sources,[name]:date}}
   }
 }
 for(const field of ['date','author','caption','duration']){
   if(!old[field]&&incoming[field])next={...next,[field]:incoming[field]}
 }
 if(!old.cover&&incoming.cover){
   next={...next,cover:incoming.cover}
   if(incoming.coverDeferred)next.coverDeferred=true
 }
 return next
}
// Only fill gaps on a matching original ID from a validated v2 backup.
// Never bind a device URI, reuse an index or mix evidence from a local MP4.
function restoreMissing(old,row){
 let next=old
 if(!old.locked&&old.folder<0&&!old.title&&!old.books?.length&&row.folder>=0){
   next={...next,folder:row.folder,title:row.title,locked:row.locked,checked:old.checked||row.checked}
   if(row.autoFolder)next.autoFolder=true
   if(row.folder===0&&row.books?.length)next.books=row.books
 }
 if(!old.availability&&row.availability)next={...next,availability:row.availability}
 if(!old.analysis?.local&&row.analysis){
   const evidence={...old.analysis}
   let changed=false
   for(const k of ['title','author','duration','width','height','speech','audio','ocr']){
     if(k==='ocr'&&row.analysis.filtered!==true)continue
     if((evidence[k]==null||evidence[k]==='')&&row.analysis[k]!=null&&row.analysis[k]!==evidence[k]){
       evidence[k]=row.analysis[k]
       if(k==='ocr')evidence.filtered=true
       changed=true
     }
   }
   if(changed)next={...next,analysis:evidence}
 }
 return next
}
function planImport(existing,incoming,start=Date.now()*1000,{preview=false,restore=false}={}){
 const byId=new Map()
 const aliases=new Map()
 const added=new Map(),updated=new Map()
 function remember(row){
   for(const alias of row.aliases||[])if(!aliases.has(alias))aliases.set(alias,row.id)
 }
 for(const row of existing){byId.set(row.id,row);remember(row)}
 for(const row of incoming){
   // Never resolve an unknown short link over the network during an import.
   const id=byId.has(row.id)?row.id:aliases.get(row.id)
   if(id==null){
     const fresh=preview?row:{...row,folder:row.folder??-1,
       added:restore&&!existing.length?row.added:start-added.size}
     added.set(row.id,fresh);byId.set(row.id,fresh);remember(fresh)
     continue
   }
   const old=byId.get(id),basic=enrichImport(old,row)
   const next=restore&&id===row.id?restoreMissing(basic,row):basic
   if(next===old)continue
   byId.set(id,next)
   if(added.has(id))added.set(id,next)
   else updated.set(id,next)
 }
 const rows=preview?null:[...byId.values()].sort((a,b)=>b.added-a.added)
 return {added:[...added.values()],updated:[...updated.values()],rows}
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
 let db,profile=emptyProfile()
 function run(mode,work){
  return new Promise((ok,fail)=>{
   const tx=db.transaction(['posts','info','pages'],mode),store=tx.objectStore('posts'),info=tx.objectStore('info')
   let cause
   tx.onabort=()=>fail(cause||tx.error||Error('Не удалось записать библиотеку'))
   const abort=err=>{
     cause=err
     try{tx.abort()}catch{fail(err)}
   }
   let value
   tx.oncomplete=()=>ok(value?.result)
   try{value=work(store,info,abort)}catch(err){abort(err)}
  })
 }
 async function open(){
   db=await new Promise((ok,fail)=>{
     const req=indexedDB.open('Likerx'+scope,2)
     req.onupgradeneeded=e=>{
       if(e.oldVersion===0){
         req.result.createObjectStore('posts',{keyPath:'id'})
         req.result.createObjectStore('info')
       }
       req.result.createObjectStore('pages')
     }
     req.onblocked=()=>alert('Закрой другие вкладки Likerx для обновления хранилища.')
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
   await run('readwrite',(_,info,abort)=>{
     const req=info.get('profile')
     req.onsuccess=()=>{
       try{
         profile=req.result
         if(!profile){
           const legacy=JSON.parse(localStorage.getItem('studio1'+scope)||'{}')
           profile={...emptyProfile(),...legacy}
           info.put(profile,'profile')
         }
       }catch(e){abort(e)}
     }
   })
   return (await snapshot()).rows
 }
 async function mutate(fn){
   let next
   await run('readwrite',(_,info,abort)=>{
     const req=info.get('profile')
     req.onsuccess=()=>{
       try{next=req.result;fn(next);info.put(next,'profile')}catch(e){abort(e)}
     }
   })
   profile=next
 }
 async function refresh(){profile=await run('readonly',(_,i)=>i.get('profile'))}
 // Bulk imports are stored in pages. The original v1 store remains readable
 // as individual rows and takes precedence for edits between bulk writes.
 function readRows(posts,info,abort,callback){
   const profile=info.get('profile')
   const pages=posts.transaction.objectStore('pages').getAll()
   const edits=posts.getAll()
   edits.onsuccess=()=>{
     try{
       const rows=[]
       if(pages.result.length){
         const changes=new Map()
         for(const r of edits.result)changes.set(r.id,r)
         for(const page of pages.result)for(const r of page){
           if(!changes.has(r.id))rows.push(r)
         }
       }
       for(const r of edits.result)if(!r.deleted)rows.push(r)
       callback(rows,profile.result)
     }catch(e){abort(e)}
   }
 }
 async function snapshot(){
   let copy
   await run('readonly',(s,i,abort)=>readRows(s,i,abort,(rows,profile)=>{
     copy={format:'likerx:2',count:rows.length,profile,rows}
   }))
   copy.rows.sort((a,b)=>b.added-a.added)
   return copy
 }
 // No clears are visible until commit. Abort restores every old page and edit.
 function compact(posts,rows){
   const pages=posts.transaction.objectStore('pages')
   pages.clear();posts.clear()
   let page=[],size=0,key=0
   function flush(){pages.add(page,key++);page=[];size=0}
   for(const r of rows){
     size+=(r.cover?.length||0)+(r.caption?.length||0)
     page.push(r)
     if(page.length===256||size>=512000)flush()
   }
   if(page.length)flush()
 }
 const receipt=()=>run('readonly',(_,i)=>i.get('import-v2'))
 async function importRows(rows,copy,receipt){
   let plan,next
   await run('readwrite',(posts,info,abort)=>readRows(posts,info,abort,(current,settings)=>{
     plan=planImport(current,rows,Date.now()*1000,{restore:!!copy})
     next=copy?mergeProfile(settings,copy):settings
     if(copy)info.put(next,'profile')
     if(receipt)info.put(receipt,'import-v2')
     else info.delete('import-v2')
     if(plan.added.length+plan.updated.length>=512)compact(posts,plan.rows)
     else{
       for(const r of plan.added)posts.add(r)
       for(const r of plan.updated)posts.put(r)
     }
   }))
   profile=next
   return plan
 }
 // Connect never holds a database transaction across a provider call. A job
 // acknowledgement and its library writes must either both commit or both roll back.
 async function connect(name,withRows,apply){
   const key=['connect-v1',name]
   let result
   await run('readwrite',(posts,info,abort)=>{
     const req=info.get(key)
     req.onsuccess=()=>{
       const finish=rows=>{
         try{
           const change=apply(req.result,rows)
           if(!change||change.then)throw Error('Invalid synchronous checkpoint')
           if(change.state===null)info.delete(key)
           else if(change.state)info.put(change.state,key)
           if(change.writes?.length){
             info.delete('import-v2')
             for(const row of change.writes)posts.put(row)
           }
           result=change.reply
         }catch(e){abort(e)}
       }
       if(withRows)readRows(posts,info,abort,finish)
       else finish()
     }
   })
   return result
 }
 const put=(r,old,base)=>run('readwrite',(s,info,abort)=>{
   if(old&&old!==r.id){info.delete('import-v2');s.put({id:old,deleted:true});s.add(r)}
   else if(base){
     // The editor may have opened before a background sync changed this record.
     const read=s.get(r.id)
     read.onsuccess=()=>{
       try{
         const latest=read.result
         if(latest?.deleted)throw Error('Record changed')
         if(latest?._cx||latest?.sources?.share!=null){
           const edits=Object.fromEntries(Object.entries(r).filter(([k,v])=>k!=='_cx'&&v!==base[k]))
           r={...latest,...edits}
         }
         s.put(r)
       }catch(e){abort(e)}
     }
   }else s.put(r)
   return {get result(){return r}}
 })
 const merge=(id,r)=>run('readwrite',(s,info)=>{info.delete('import-v2');s.put(r);s.put({id,deleted:true})})
 return {open,importRows,put,merge,mutate,snapshot,refresh,receipt,connect,profile:()=>profile}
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
 return {...enrichImport(full,short),folder:chosen.folder,locked:chosen.locked,title:chosen.title||full.title||short.title,
  books:full.books?.length?full.books:short.books,date:full.date||short.date,
  aliases:[...new Set([...(full.aliases||[]),short.id])]}
}
