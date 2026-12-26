// SQLite owns processing. Acknowledge only after the current library transaction commits.
;(()=>{
 if(!window.LocalJobs)return
 let stats={},busy=false,last='',timer,serial=0,hits=[],asked='',ready=false
 window.jobStats=()=>stats
 window.redo=new Set()
 const registering=new Set()
 window.lxRetried=(id,ok)=>{
   registering.delete(id)
   if(!ok){
     redo.delete(id)
     tip('Не удалось поставить анализ в очередь')
     window.updateJobs?.([{id}])
   }
   setTimeout(poll,0)
 }
 function seed(){
   if(!loaded||demo)return
   const json=JSON.stringify(records.filter(r=>/^\d+$/.test(r.id)).map(r=>[r.id,[r.caption,...(!r.analysis?.local?[r.analysis?.speech,r.analysis?.ocr]:[])].filter(Boolean).join(' ').slice(0,1400)]))
   if(json!==last){last=json;LocalJobs.seed(json)}
 }
 window.lxSeed=seed
 function apply(row,x){
   const next={...row,indexed:x.indexed,analysisPhase:x.phase}
   const {token,id,cover,...fields}=x
   if('local' in x){
     next.analysis=fields
     if(x.local&&coverUrl(cover).startsWith('data:')){
       next.cover=cover
       next.coverDeferred=false
     }
   }
   if(x.vectorError)next.vectorError=x.vectorError
   else delete next.vectorError
   // Only explicit topic rules. Model similarity never writes a folder.
   if(!row.locked&&row.folder<0&&(!row.checked||fields.speech||fields.ocr||fields.title)){
     const text=[row.caption,fields.title,fields.ocr,fields.speech].filter(Boolean).join('\n')
     const hint=classifyCaption(text)
     if(hint.folder>=0){
       next.folder=hint.folder
       if(!row.title&&hint.title)next.title=hint.title
       if(hint.folder===0&&!row.books?.length)next.books=splitBooks(hint.title)
       next.autoFolder=true
     }
   }
   return next
 }
 async function poll(){
   if(busy||document.hidden||!loaded||demo)return
   busy=true
   try{
     const activeAtPoll=new Set(redo)
     const s=JSON.parse(LocalJobs.poll())
     if(!s)return
     stats=s
     window.updateJobs?.()
     if(!s.rows.length||(dlg.open&&!dlg.querySelector('#aiPanel,#postPanel')))return
     // Do not mistake a previous, unacknowledged result for the new run.
     const rowsToApply=s.rows.filter(x=>!registering.has(x.id))
     if(!rowsToApply.length)return
     const byId=new Map(rowsToApply.map(x=>[x.id,x]))
     const updated=await storage.connect('analysis12',true,(_,rows)=>{
       const writes=rows.filter(r=>byId.has(r.id)).map(r=>apply(r,byId.get(r.id)))
       return {writes,reply:writes}
     })
     for(const x of rowsToApply){
       LocalJobs.ack(x.token)
       if(x.phase===3&&activeAtPoll.has(x.id)&&!registering.has(x.id)&&redo.delete(x.id)){
         const failed=x.fileError||x.analysisError||x.speechError||x.ocrError||x.vectorError
         tip(failed?'Анализ завершён с ошибкой · открой результаты':'Повторный анализ завершён · открой результаты')
       }
     }
     for(const row of updated){
       const i=records.findIndex(r=>r.id===row.id)
       if(i>=0)records[i]=row
     }
     if(page!==sections.feed)render()
     window.updateJobs?.(updated)
   }catch{if(!dlg.open)tip('Обработка · проверь доступ к хранилищу')}
   finally{busy=false}
 }
 window.lxRetry=i=>{
   const id=records[i].id
   if(redo.has(id))return tip('Анализ уже в очереди')
   registering.add(id)
   redo.add(id)
   LocalJobs.retry(id)
   LocalJobs.start()
   tip('Повторный анализ поставлен в очередь')
   edit(i);postResults()
   setTimeout(poll,400)
 }
 window.jobAction=action=>{
   if(action==='pause')LocalJobs.pause(true)
   else {last='';seed();LocalJobs.start()}
   stats.paused=action==='pause'
   window.updateJobs?.()
   setTimeout(poll,350)
 }
 const select=selectRows
 selectRows=(rows,p,text='',g='',st='',take=Infinity,count=false)=>{
   const term=text.trim()
   if(!term||g||st||p===0)return select(rows,p,text,g,st,take,count)
   const list=select(rows,p,text,g,st)
   const seen=new Set(list.map(x=>x.i)),words=fields(text)
   const mapped=new Map()
   rows.forEach((r,i)=>{
     if(seen.has(i)||lxHidden(r)||(p!==-3&&p!==-2&&r.folder!==p))return
     const a=r.analysis||{}
     const extra=key([a.title,a.author,a.speech,a.ocr].join(' '))
     if(extra&&words.every(w=>extra.includes(w)))list.push({i,j:0,title:titleOf(r)})
     else mapped.set(r.id,i)
   })
   if(ready&&term===asked)for(const id of hits){
     const i=mapped.get(id)
     if(i!==undefined)list.push({i,j:0,title:titleOf(rows[i])+' · по смыслу'})
   }
   const items=list.slice(0,take)
   return count?{items,total:list.length}:items
 }
 q.addEventListener('input',()=>{
   clearTimeout(timer);const ticket=++serial
   asked=q.value.trim();hits=[];ready=false
   window.searchHint?.()
   if(asked.length>1&&/\p{L}/u.test(asked)&&stats.vectors)
     timer=setTimeout(()=>LocalJobs.query(asked,ticket),380)
 })
 window.lxSearchReply=(ticket,ids)=>{
   if(ticket!==serial||q.value.trim()!==asked)return
   if(!ids){tip('Смысловой поиск недоступен. Показаны совпадения текста.');return}
   hits=ids;ready=true;render();window.searchHint?.(hits.length)
 }
 const start=()=>{seed();void poll()}
 window.addEventListener('likerx-open',start)
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)start()})
 dlg.addEventListener('close',start)
 if(loaded)start()
 setInterval(poll,2600)
})()
