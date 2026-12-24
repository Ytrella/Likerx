// Source-neutral scheduler. Only normalized events and non-secret positions
// cross this boundary. Credentials and HTTP transport stay with each provider.
globalThis.LikerxConnect=(()=>{
 'use strict'
 const number=n=>Number.isSafeInteger(n)&&n>=0
 const position=n=>number(n)||typeof n==='string'&&/^[a-f0-9]{64}$/.test(n)
 const valid=ok=>{if(!ok)throw fault('invalid')}
 const fault=code=>Object.assign(Error('Connect'),{code})
 const counters=()=>({pages:0,received:0,added:0,changed:0,likes:0,favorites:0,metadata:0,classified:0})
 const initial=epoch=>({epoch,checkpoint:null,cursor:null,round:0,stage:'scan',due:0,errors:0,progress:counters()})
 function status(s){
   if(!s)return {status:'disconnected'}
   return {status:s.problem|| (s.stage==='idle'?'ready':'pending'),stage:s.stage,round:s.round,
     due:s.due,progress:{...s.progress},queued:s.batch?.items.length||0}
 }
 function normalize(page,prev,limit){
   valid(page&&Array.isArray(page.items)&&page.items.length<=limit)
   const more=page.next!=null
   if(more)valid(position(page.next)&&page.next!==prev.cursor&&page.items.length>0&&page.checkpoint==null)
   else valid(position(page.checkpoint))
   valid(prev.progress.pages<10000)
   const items=[]
   for(const raw of page.items){
     valid(raw&&typeof raw.id==='string'&&/^[A-Za-z0-9:_-]{1,128}$/.test(raw.id))
     const item={id:raw.id}
     if(raw.revision!=null){valid(number(raw.revision));item.revision=raw.revision}
     for(const key of ['like','favorite']){
       if(!Object.hasOwn(raw,key))continue
       const date=raw[key]
       valid(date===null?item.revision!=null:typeof date==='string'&&
         (!date||/^\d{4}-\d\d-\d\d(?:[ T]\d\d:\d\d(?::\d\d)?)?$/.test(date)))
       item[key]=date
     }
     if(raw.url!=null){
       valid(typeof raw.url==='string'&&raw.url.length<=512&&!/[?#\s]/.test(raw.url))
       item.url=raw.url
     }
     items.push(item)
   }
   if(page.snapshot!=null)valid(position(page.snapshot))
   if(prev.snapshot!=null&&page.snapshot!==prev.snapshot)throw fault('stale')
   return {items,next:page.next??null,checkpoint:more?null:page.checkpoint,snapshot:page.snapshot??null}
 }
 function finishPage(s,now,interval){
   const {next,checkpoint,snapshot}=s.batch
   delete s.batch
   s.progress.pages++
   s.cursor=next
   s.snapshot=next===null?null:snapshot
   if(next!==null)s.stage='scan'
   else{
     s.checkpoint=checkpoint
     s.stage='idle'
     s.round++
     s.due=now+interval
   }
 }
 function failure(error,now,n){
   const status=error?.status
   if(status===401||status===403||error?.code==='grant')return {problem:'authorization',due:0}
   if(error?.code==='stale')return {problem:'rescan',stage:'scan',cursor:null,snapshot:null,batch:null,due:now+1000}
   if(error?.code==='invalid'||(status>=400&&status<500&&![408,429].includes(status)))return {problem:'invalid',due:0}
   const delay=Math.min(900000,2000*2**Math.min(n-1,9))
   let value=error?.retryAfter??error?.headers?.get?.('Retry-After')
   let wait=/^\d+$/.test(value)?Number(value)*1000:Date.parse(value)-now
   if(!Number.isFinite(wait))wait=0
   const limited=status===429
   if(limited&&wait<=0)wait=60000
   const due=Math.min(Number.MAX_SAFE_INTEGER,now+Math.max(wait,delay))
   return {problem:n>=8?'paused':limited?'limited':'network',due}
 }
 function create({transaction,library,clock=Date.now,timeout=45000,afterCommit=()=>{}}){
   const sources=new Map()
   function register(key,provider){
     valid(/^[a-z][a-z0-9_-]{0,47}$/.test(key)&&!sources.has(key))
     valid(typeof provider?.grant==='function'&&typeof provider.list==='function')
     const limit=provider.pageSize??256
     valid(Number.isInteger(limit)&&limit>=1&&limit<=2048)
     const interval=provider.interval??900000
     valid(number(interval)&&interval>=30000)
     const tx=(rows,fn)=>transaction(key,rows,fn)
     let flight,controller,cancel=0
     const read=()=>tx(false,s=>({reply:status(s)}))
     async function disconnect(){
       cancel++
       controller?.abort()
       try{await provider.revoke?.()}finally{await tx(false,()=>({state:null}))}
     }
     // One durable page of jobs per source. Release the scan cursor only when
     // publication and metadata work has been acknowledged. This bounds RAM.
     async function step(force=false,opening=false){
       const seq=cancel,epoch=provider.grant(),now=clock()
       if(!number(epoch)||!epoch)return tx(false,()=>({state:null,reply:{status:'disconnected'}}))
       const token=crypto.randomUUID()
       const claim=await tx(false,s=>{
         if(cancel!==seq)return {reply:{stop:true}}
         if(!s||s.epoch!==epoch)s=initial(epoch)
         if(s.lease?.until>now)return {reply:{stop:true,busy:s.lease.until}}
         if(s.problem==='authorization')return {reply:{stop:true}}
         if(['paused','invalid'].includes(s.problem)&&!force)return {reply:{stop:true}}
         if(s.due>now&&(!(force||opening)||s.stage!=='idle'))return {reply:{stop:true}}
         if(s.stage==='idle'){
           s.progress=counters();s.stage='scan';s.due=0
         }
         if(force&&s.problem==='paused')s.errors=0
         s.lease={token,until:now+timeout+15000}
         return {state:s,reply:s}
       })
       if(claim.stop){
         const out=await read()
         return claim.busy?{...out,status:'busy',due:claim.busy}:out
       }
       const stage=claim.stage
       const ids=[...new Set(claim.batch?.items.map(x=>x.id))]
       const args={epoch,cursor:claim.cursor,snapshot:claim.snapshot,checkpoint:claim.checkpoint,limit,ids,initial:claim.checkpoint===null}
       const owns=s=>s?.epoch===epoch&&s.lease?.token===token&&seq===cancel
       controller=new AbortController()
       const signal=controller.signal
       const timer=setTimeout(()=>controller.abort(),timeout)
       let data
       try{
         try{
           const load=async()=>{
             if(stage==='scan'){
               const page=normalize(await provider.list({...args,signal}),claim,limit)
               // Check identifiers and canonicalize links before persisting the queue.
               if(library.validate)page.items=page.items.map(library.validate)
               return page
             }
             if(stage==='posts'){
               const missing=[...new Set(claim.batch.items.filter(x=>!x.url).map(x=>x.id))]
               const fetched=missing.length?await provider.publications?.({...args,ids:missing,signal}):[]
               return library.posts(claim.batch.items,fetched,missing)
             }
             if(stage==='metadata')return library.metadata(await provider.metadata({...args,signal}),ids)
             if(stage==='analysis')return library.analyze(claim.batch.jobs,provider.analysis,signal,key,epoch)
             throw fault('invalid')
           }
           data=await Promise.race([load(),new Promise((_,reject)=>signal.addEventListener('abort',()=>reject(fault('timeout')),{once:true}))])
         }finally{clearTimeout(timer)}
         if(provider.grant()!==epoch||cancel!==seq)throw fault('grant')
         const outcome=await tx(stage!=='scan',(s,rows)=>{
           if(!owns(s))return {reply:{status:'superseded'}}
           if(provider.grant()!==epoch)return {state:null,reply:{status:'disconnected'}}
           delete s.lease;delete s.problem;s.errors=0;s.due=0
           let writes=[]
           if(stage==='scan'){
             s.batch=data
             s.progress.received+=data.items.length
             if(data.items.length)s.stage='posts'
             else finishPage(s,clock(),interval)
           }else{
             const result=library.apply({stage,data,rows,key,epoch,now:clock(),progress:s.progress,
               model:provider.analysis?.model,jobs:s.batch.jobs,items:s.batch.items})
             writes=result.writes
             if(stage==='posts'&&provider.metadata&&result.ids.length){
               s.stage='metadata'
               s.batch.items=result.ids.map(id=>({id}))
             }else if(stage==='metadata'&&result.jobs?.length){
               s.stage='analysis'
               s.batch.jobs=result.jobs
             }else finishPage(s,clock(),interval)
           }
           return {state:s,writes,reply:{...status(s),written:writes.length}}
         })
         if(outcome.written)await afterCommit(outcome,key)
         return outcome
       }catch(err){
         // A revoked source must never regain its previous lease or pending page.
         if(cancel!==seq)return {status:'superseded'}
         return tx(false,s=>{
           if(!owns(s))return {reply:{status:'superseded'}}
           if(provider.grant()!==epoch)return {state:null,reply:{status:'disconnected'}}
           delete s.lease
           if(err?.name==='QuotaExceededError')s.problem='paused'
           else Object.assign(s,failure(err,clock(),++s.errors))
           return {state:s,reply:status(s)}
         })
       }finally{controller=null}
     }
     async function run({force=false,steps=16,opening=false}={}){
       valid(number(steps)&&steps>0&&steps<=64)
       if(flight)return flight
       const loop=async()=>{
         let outcome
         for(let i=0;i<steps;i++){
           outcome=await step(force&&i===0,opening&&i===0)
           if(outcome.status!=='pending'||outcome.due>clock())break
         }
         return outcome
       }
       flight=loop().finally(()=>{flight=null})
       return flight
     }
     const handle=Object.freeze({read,run,disconnect})
     sources.set(key,handle)
     return handle
   }
   async function runAll(options={}){
     const results=await Promise.all([...sources].map(async ([key,h])=>{
       try{return [key,await h.run(options)]}
       catch{return [key,{status:'storage'}]}
     }))
     return Object.fromEntries(results)
   }
   return {register,get:key=>sources.get(key),runAll}
 }
 return Object.freeze({create,failure,fault,normalize})
})()
