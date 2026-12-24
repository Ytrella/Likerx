// A stable digest is necessary before parsing. A digest is acknowledged
// ONLY when the engine returns it as the last committed checkpoint.
globalThis.LikerxInbox=({grant,transaction,scan,read,clock=Date.now})=>{
 let next=0,note='',active
 const later=ms=>{next=next?Math.min(next,ms):ms}
 const reset=()=>{active=null;next=0;note=''}
 const tx=fn=>transaction('folder-receipts',false,fn)
 const hex=s=>typeof s==='string'&&/^[a-f0-9]{64}$/.test(s)
 async function list(args){
   const {epoch,signal,checkpoint,cursor,snapshot}=args
   if(cursor!==null&&active?.digest===snapshot&&active.epoch===epoch)return active.source.list(args)
   reset()
   const keys=await scan(signal)
   if(!Array.isArray(keys)||keys.length>64||!keys.every(hex))throw LikerxConnect.fault('invalid')
   const saved=await tx(s=>({reply:s?.epoch===epoch?s.entries:{}}))
   const entries={}
   let choice,failed=0
   for(const key of keys){
     const old=saved[key]
     if(old?.done||old&&old.digest===checkpoint){
       entries[key]={digest:old.digest,done:true}
       continue
     }
     if(old?.bad&&clock()-old.bad<900000&&clock()>=old.bad){entries[key]=old;failed++;continue}
     if(old&&clock()>=old.time&&clock()-old.time<30000){
       entries[key]=old;later(30000-(clock()-old.time));continue
     }
     if(choice){if(old)entries[key]=old;later(500);continue}
     if(signal.aborted||grant()!==epoch)throw LikerxConnect.fault('grant')
     let file
     try{file=await read(key,signal)}catch(e){
       if(e?.status===403||signal.aborted)throw e
       later(60000);failed++;continue
     }
     if(!file.size||file.size>32000000){failed++;continue}
     const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await file.arrayBuffer())),
       v=>v.toString(16).padStart(2,'0')).join('')
     if(digest===checkpoint||Object.values(saved).some(x=>x.done&&x.digest===digest)){
       entries[key]={digest,done:true};continue
     }
     if(!old||old.digest!==digest||clock()<old.time){
       entries[key]={digest,time:clock()};later(30000);continue
     }
     entries[key]=old
     if(cursor===null||digest===snapshot)choice={key,digest,file}
   }
   const save=()=>tx(()=>grant()===epoch&&!signal.aborted?{state:{epoch,entries}}:{})
   await save()
   if(!choice){
     if(cursor!==null)throw LikerxConnect.fault('stale')
     note=failed?'Пропущено файлов · '+failed:next?'Проверяю стабильность файлов…':!keys.length?'В папке нет подходящих выгрузок':'Папка проверена'
     return {items:[],checkpoint:checkpoint??0}
   }
   const source=LikerxFileSource({grant,open:()=>choice.file})
   active={source,epoch,digest:choice.digest}
   try{
     const page=await source.list(args)
     if(page.checkpoint!=null){active=null;later(500)}
     return page
   }catch(e){
     active=null
     if(e.code!=='invalid'||cursor!==null)throw e
     entries[choice.key].bad=clock()
     await save()
     note='Пропущена повреждённая выгрузка'
     later(1000)
     return {items:[],checkpoint:checkpoint??0}
   }
 }
 return {list,get delay(){return next},get note(){return note},
   async clear(){reset();await tx(()=>({state:null}))}}
}
