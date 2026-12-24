function transition(old,event,now,ctx){
 const s={...old}, e=typeof event==="string"?{type:event}:event;
 const emit=(action="none")=>({state:s,action});
 if(e.type==="auth_revoked"||e.type==="access_denied"){s.phase=e.type==="auth_revoked"?"revoked":"blocked";return emit();}
 if(!ctx.approved||!ctx.consent||ctx.region!=="eligible")return emit();
 if((e.type==="pending"||e.type==="transient")&&s.id&&(s.phase==="pending"||s.phase==="ready")){s.next=Math.max(s.next,now+900);return emit();}
 if(e.type==="rate_limit"){
   s.next=Math.max(s.next,now+Math.max(60,Number.isFinite(e.retryAfter)?e.retryAfter:900));return emit();
 }
 if(e.type==="accepted"&&s.phase==="creating"&&typeof e.id==="string"&&e.id){s.phase="pending";s.id=e.id;return emit();}
 if(e.type==="ready"&&s.phase==="pending"&&s.id){s.phase="ready";return emit();}
 if(e.type==="expired"&&s.id){s.phase="expired";return emit();}
 if(e.type==="partial"&&s.phase==="ready"){return emit();}
 if(e.type==="complete"&&s.phase==="ready"&&s.id){s.phase="idle";s.id=null;s.lastComplete=now;s.next=now+86400;return emit();}
 if(e.type!=="tick"||!ctx.network||now<s.next)return emit();
 if(s.phase==="idle"){s.phase="creating";s.attempts++;return emit("create");}
 if(s.phase==="pending"&&s.id)return emit("check");
 if(s.phase==="ready"&&s.id)return emit("download");
 return emit();
}

function checks(step) {
 const t=[], ok=(name,expr)=>t.push({name,pass:!!expr});
 const fresh=()=>({phase:"idle",id:null,next:0,attempts:0,lastComplete:null});
 const ready={approved:true,consent:true,region:"eligible",network:true};
 const act=(s,e,at=0,c=ready)=>step(s,e,at,c);
 const replay=s=>JSON.parse(JSON.stringify(s));
 ok("blocked region",act(fresh(),"tick",0,{...ready,region:"ineligible"}).action==="none");
 ok("no approval",act(fresh(),"tick",0,{...ready,approved:false}).action==="none");
 ok("offline",act(fresh(),"tick",0,{...ready,network:false}).action==="none");
 let s=act(fresh(),"tick").state;
 ok("durable claim before create",s.phase==="creating");
 ok("ambiguous create after restart not repeated",act(replay(s),"tick").action==="none");
 s=act(s,{type:"accepted",id:"fake-1"}).state;
 ok("persisted request id",s.id==="fake-1");
 ok("check known request",act(replay(s),"tick").action==="check");
 s=act(s,{type:"rate_limit",retryAfter:120},10).state;
 ok("pause persists and respects retry-after",act(replay(s),"tick",129).action==="none"&&act(s,"tick",130).action==="check");
 s=act(s,{type:"ready"},130).state;
 ok("download only known ready",act(s,"tick",130).action==="download");
 s=act(s,{type:"partial"},140).state;
 ok("partial cannot advance completeness",s.lastComplete===null&&s.phase==="ready");
 s=act(s,{type:"complete"},150).state;
 ok("completion checkpoint once",s.lastComplete===150&&act(s,"tick",151).action==="none");
 ok("new cycle only after interval",act(s,"tick",150+86400).action==="create");
 let b=act(fresh(),"tick").state;b=act(b,{type:"auth_revoked"}).state;
 ok("revoked never retries automatically",act(replay(b),"tick",99999).action==="none");
 let c=act(act(fresh(),"tick").state,{type:"accepted",id:"fake-2"}).state;
 c=act(c,{type:"expired"}).state;
 ok("expired pauses; no fresh export automatically",act(c,"tick",99999).action==="none");
 let bad=act(fresh(),"tick").state;bad=act(bad,{type:"rate_limit",retryAfter:60}).state;
 ok("ambiguous create with rate limit has no duplicate",act(bad,"tick",61).action==="none");
 return t;
}

function extra(step){
 const ctx={approved:true,consent:true,region:"eligible",network:true};
 const base={phase:"pending",id:"fake",next:0,attempts:1,lastComplete:null};
 const copy=s=>JSON.parse(JSON.stringify(s));
 const t=[];const ok=(name,pass)=>t.push({name,pass:!!pass});
 let r=step(base,{type:"pending"},100,ctx).state;
 ok("pending status schedules next check", step(copy(r),"tick",999,ctx).action==="none"&&step(r,"tick",1000,ctx).action==="check");
 r=step(base,{type:"transient"},100,ctx).state;
 ok("known request transient waits",step(r,"tick",999,ctx).action==="none"&&step(r,"tick",1000,ctx).action==="check");
 r=step(base,{type:"access_denied"},100,ctx).state;
 ok("access denial freezes", step(copy(r),"tick",99999,ctx).action==="none");
 ok("no consent gate", step(base,"tick",0,{...ctx,consent:false}).action==="none");
 ok("retryafter not available defaults to 15min",step(step(base,{type:"rate_limit"},100,ctx).state,"tick",999,ctx).action==="none");
 return t;
}

const results=[...checks(transition),...extra(transition)];
for(const r of results) console.log((r.pass?'PASS ':'FAIL ')+r.name);
console.log(results.filter(r=>r.pass).length+'/'+results.length);
if(results.some(r=>!r.pass)) throw Error('failed assertions');
