// One user-selected, read-only export. No directory scan and no account login.
globalThis.LikerxFileSource=({grant,open,limit=1024})=>{
 let cached
 const bad=()=>{throw LikerxConnect.fault('invalid')}
 async function snapshot(signal){
   const file=await open(signal)
   if(!file?.size||file.size>32000000)bad()
   const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await file.arrayBuffer())),
     v=>v.toString(16).padStart(2,'0')).join('')
   return {digest,file}
 }
 return {
   grant,pageSize:limit,interval:15*60*1000,
   revoke(){cached=null},
   async list({epoch,cursor,checkpoint,limit,signal}){
     if(cursor===null||cached?.epoch!==epoch){
       cached=null
       const {digest,file}=await snapshot(signal)
       if(cursor===null&&digest===checkpoint)return {items:[],checkpoint:digest}
       let rows
       try{rows=await readLikesFile(file,{personal:true})}catch{bad()}
       // Ambiguous short links are left for the explicit importer.
       rows=rows.filter(row=>/^\d{5,24}$/.test(row.id))
       if(!rows.length)bad()
       if(signal.aborted||grant()!==epoch)throw LikerxConnect.fault('grant')
       cached={digest,rows,epoch}
     }
     const {rows,digest}=cached
     const end=cursor??rows.length
     if(!Number.isInteger(end)||end<=0||end>rows.length)throw LikerxConnect.fault('stale')
     // Apply older blocks first, so newer blocks remain above them in v10.
     const start=Math.max(0,end-limit)
     const items=rows.slice(start,end).map(({id,url,sources})=>({id,url,...sources}))
     if(start===0)cached=null
     return {items,snapshot:digest,...(start?{next:start}:{checkpoint:digest})}
   }
 }
}
