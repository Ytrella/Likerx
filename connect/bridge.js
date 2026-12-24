// Likerx v10 adapter. Transport, source names, and polling stay in engine.js.
globalThis.LikerxBridge=(()=>{
 'use strict'
 const ensure=x=>{if(!x)throw LikerxConnect.fault('invalid')}
 const safeId=id=>typeof id==='string'&&/^\d{5,24}$/.test(id)
 function link(id,url){
   ensure(safeId(id)&&typeof url==='string'&&url.length<=512&&!/[?#\s]/.test(url))
   const list=parseShared(url)
   ensure(list.length===1&&list[0].id===id)
   return {id,url:list[0].url}
 }
 function posts(items,extra,missing){
   ensure(Array.isArray(extra)&&extra.length===missing.length)
   const lookup=new Map(extra.map(e=>[e.id,link(e.id,e.url)]))
   return items.map(item=>({...item,...link(item.id,item.url||lookup.get(item.id)?.url)}))
 }
 function validate(item){
   ensure(safeId(item.id))
   if(item.url)item.url=link(item.id,item.url).url
   return item
 }
 function metadata(list,ids){
   ensure(Array.isArray(list)&&list.length<=ids.length)
   const allowed=new Set(ids),output=[]
   for(const r of list){
     ensure(safeId(r?.id)&&allowed.delete(r.id))
     // Permission for ephemeral analysis is not permission to keep a caption.
     if(r.permission!=='allowed'||r.retention!=='library')continue
     ensure(Number.isSafeInteger(r.revision)&&r.revision>=0)
     const t={id:r.id,revision:r.revision}
     for(const [field,size] of [['caption',2000],['author',100]]){
       const clean=chars(r[field],size)
       if(clean)t[field]=clean
     }
     if(Number.isSafeInteger(r.duration)&&r.duration>0&&r.duration<86400)t.duration=r.duration
     if(t.author||t.caption||t.duration)output.push(t)
   }
   return output
 }
 function update(old,item,key,epoch){
   const sources={...old?.sources},rev=item.revision
   const last=old?._cx?.origins?.[key]
   const same=last?.epoch===epoch
   if(same&&rev!=null&&last.revision!=null&&last.revision>rev)return old
   const net={...old?._cx}
   const origin=same?{...last}:{epoch}
   if(rev!=null)origin.revision=rev
   const origins={...net.origins,[key]:origin}
   let changed=false
   for(const kind of ['like','favorite']){
     if(!Object.hasOwn(item,kind))continue
     const date=item[kind]
     if(rev!=null&&same&&rev===last.revision&&Object.hasOwn(last,kind))continue
     // Archives supply positive observations only. An explicit tombstone is
     // authoritative only for the matching provider, never for another source.
     if(date===null){
       if(!same||last[kind]==null){origin[kind]=null;continue}
       origin[kind]=null
       const fallback=[net.base,...Object.values(origins)].map(x=>x?.[kind]).filter(x=>x!=null).sort().pop()
       if(fallback==null)delete sources[kind]
       else sources[kind]=fallback
     }else{
       if(!net.origins&&old)net.base={...old.sources}
       if(!same&&last?.[kind]!=null)net.base={...net.base,[kind]:last[kind]}
       origin[kind]=rev==null&&last?.[kind]>date?last[kind]:date
       if(sources[kind]==null||date>sources[kind])sources[kind]=date
     }
     if(sources[kind]!==old?.sources?.[kind])changed=true
   }
   if(!old&&!Object.keys(sources).length)return
   if(!changed&&same&&['like','favorite','revision'].every(k=>last[k]===origin[k]))return old
   if(!old&&item.like==null&&item.favorite==null)return
   const date=old?.date||sources.like||sources.favorite||''
   return {...(old||{id:item.id,url:item.url,folder:-1}),date,sources,_cx:{...net,origins}}
 }
 function evidence(row,key,epoch,model){
   const meta=row?._cx?.metadata
   if(!model||meta?.key!==key||meta.epoch!==epoch||!meta.caption||row.caption!==meta.caption)return
   return {id:row.id,revision:meta.revision,grantEpoch:epoch,model,
     evidence:[{id:'caption',kind:'caption',permission:'allowed',value:row.caption}],
     manual:row.locked?[String(row.folder)]:undefined}
 }
 function apply({stage,data,rows,key,epoch,now,progress,model,jobs=[],items}){
   const byId=new Map(rows.map(r=>[r.id,r]))
   const initial=new Map(),writes=new Map(),ids=new Set(),scheduled=[]
   const touch=row=>{
     if(!initial.has(row.id))initial.set(row.id,byId.get(row.id))
     byId.set(row.id,row);writes.set(row.id,row)
   }
   if(stage==='posts'){
     let stamp=Math.max(now*1000,1)
     for(const r of rows)if(r.added>=stamp)stamp=r.added+data.length
     for(const input of data){
       const old=byId.get(input.id),next=update(old,input,key,epoch)
       if(!next||next===old)continue
       if(!old)next.added=stamp--
       touch(next)
     }
     for(const [id,r] of writes){
       const old=initial.get(id)
       if(!old)progress.added++
       else if(['like','favorite'].some(k=>r.sources[k]!==old.sources?.[k]))progress.changed++
       if(r.sources.like!=null&&old?.sources?.like==null)progress.likes++
       if(r.sources.favorite!=null&&old?.sources?.favorite==null)progress.favorites++
       if(Object.keys(r.sources).length)ids.add(id)
     }
   }else if(stage==='metadata'){
     for(const m of data){
       const row=byId.get(m.id),prev=row?._cx?.metadata
       if(!row||!Object.keys(row.sources||{}).length)continue
       const own=prev?.key===key&&prev.epoch===epoch
       if(own&&m.revision<=prev.revision)continue
       const meta={key,epoch,revision:m.revision},next={...row}
       for(const field of ['caption','author','duration']){
         if(!m[field])continue
         if(!row[field]||(own&&prev[field]===row[field]))next[field]=meta[field]=m[field]
       }
       if(!meta.caption&&!meta.author&&!meta.duration)continue
       next._cx={...row._cx,metadata:meta}
       delete next._cx.suggestions
       touch(next);progress.metadata++
       const state=evidence(next,key,epoch,model)
       if(state&&!next.locked){
         for(const job of LikerxEvidence.plan(state))if(job.level===2)scheduled.push(job)
       }
     }
   }else if(stage==='analysis'){
     for(const result of data){
       const row=byId.get(result.recordId)
       if(!row||row.locked||!Object.keys(row.sources||{}).length)continue
       const state=evidence(row,key,epoch,model)
       if(!state||!jobs.some(j=>j.key===result.key&&j.recordId===row.id))continue
       const response=LikerxEvidence.accept(state,result)
       if(response.status!=='accepted')continue
       const suggestions=response.state.suggestions
       // Suggestions are separate. They never assign a category, including
       // while confidence or the model's real-world calibration is unknown.
       const clean={key:suggestions.key,confidence:suggestions.confidence,
         labels:suggestions.labels.map(({id,score})=>({id,score}))}
       touch({...row,_cx:{...row._cx,suggestions:clean}})
       progress.classified++
     }
   }
   return {writes:[...writes.values()],ids:[...ids],jobs:scheduled}
 }
 function bridge(transaction){
   return {validate,posts,metadata,apply,async analyze(jobs,analysis,signal,key,epoch){
     if(!analysis||!jobs.length)return []
     const input=await transaction(key,true,(s,rows)=>{
       if(s?.epoch!==epoch)return {reply:[]}
       const index=new Map(rows.map(r=>[r.id,r]))
       const valid=[]
       for(const job of jobs){
         const r=index.get(job.recordId)
         if(!r||r.locked)continue
         const state=evidence(r,key,job.grantEpoch,analysis.model)
         if(state&&new TextEncoder().encode(r.caption).length<=4096&&
            LikerxEvidence.plan(state).some(x=>x.key===job.key))valid.push({job,text:r.caption})
       }
       return {reply:valid}
     })
     const out=[]
     for(let i=0;i<input.length;i+=4){
       if(signal.aborted)throw LikerxConnect.fault('timeout')
       const group=input.slice(i,i+4)
       const batch=await analysis.run(group,signal)
       ensure(Array.isArray(batch)&&batch.length<=group.length)
       const keys=new Set(group.map(x=>x.job.key))
       for(const value of batch)if(value&&keys.delete(value.key))out.push(value)
     }
     return out
   }}
 }
 // Narrow bridge for an Opus implementation when available. Only reviewed
 // provider methods receive a request. Never pass a browser session into JS.
 function opus(port){
   ensure(typeof port?.grant==='function'&&typeof port.readChanges==='function')
   return {grant:()=>port.grant(),list:request=>port.readChanges(request),
     publications:port.getPublications?request=>port.getPublications(request):undefined,
     metadata:port.getMetadata?request=>port.getMetadata(request):undefined,
     revoke:()=>port.disconnect?.(),pageSize:128}
 }
 // Install only trusted modules compiled into the package. Do not look up
 // provider code from a URI, archive, HTML attribute or persisted job.
 function install(core,modules){
   if(modules.document)core.register('document',modules.document)
   if(modules.opus){
     const adapter=opus(modules.opus)
     if(modules.dot){
       ensure(modules.dot.model&&typeof modules.dot.run==='function')
       adapter.analysis=modules.dot
     }
     core.register('opus',adapter)
   }
   return core
 }
 return Object.freeze({bridge,opus,install})
})()
