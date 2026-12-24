// Pinned Dot experiments/p2-enrichment-contract/contract.mjs @ 0fc064e0a2c705e672fdf67b43ad23c75328804e
// Only the module wrapper is adapted for a local classic script in WebView.
globalThis.LikerxEvidence=(()=>{
/** Pure research contract. No IO, network, jobs, DB, or model inference. */
const KINDS=new Set(["caption","publisher_title","user_note","ocr","asr","explicit_tag"]);
const semantic=v=>typeof v==="string"&&/\p{L}/u.test(v.replace(/(?:https?:\/\/|www\.)\S+/giu,""));
const eligible=e=>e&&e.permission==="allowed"&&KINDS.has(e.kind)&&typeof e.id==="string"&&semantic(e.value);
const token=(s,level,inputs)=>JSON.stringify([s.id,s.revision,s.grantEpoch,s.model.id,s.model.version,s.model.taxonomy,s.model.calibration,level,[...inputs].sort()]);
function job(s,level,inputs){
 return {recordId:s.id,revision:s.revision,grantEpoch:s.grantEpoch,modelVersion:s.model.version,level,inputs:[...inputs].sort(),key:token(s,level,inputs)};
}
function plan(s){
 if(typeof s.id!=="string"||!s.model||!Number.isSafeInteger(s.revision)||!Number.isSafeInteger(s.grantEpoch))return [];
 const inputs=[...new Set((s.evidence||[]).filter(eligible).map(e=>e.id))];
 const jobs=[];
 if(inputs.length)jobs.push(job(s,2,inputs));
 if(s.asset?.local===true&&s.asset.permission==="allowed"&&typeof s.asset.id==="string"){
  jobs.push(job(s,3,[s.asset.id]),job(s,4,[s.asset.id]));
 }
 return jobs;
}
const isLabels=ls=>Array.isArray(ls)&&ls.length<=20&&new Set(ls.map(l=>l?.id)).size===ls.length&&ls.every(l=>typeof l?.id==="string"&&l.id.length>0&&l.id.length<=80&&Number.isFinite(l.score)&&l.score>=0&&l.score<=1);
function accept(s,r){
 const reject=status=>({status,state:s});
 // Only L2 classification result modeled; L3/4 outputs are independent evidence transactions.
 if(!r||r.level!==2||!plan(s).some(j=>j.level===2&&j.key===r.key&&j.recordId===r.recordId&&j.revision===r.revision&&j.grantEpoch===r.grantEpoch&&j.modelVersion===r.modelVersion))return reject("stale");
 if(r.status!=="ok"||!isLabels(r.labels)||!["accepted","abstain"].includes(r.confidence)||(r.confidence==="abstain"&&r.labels.length!==0)||(r.confidence==="accepted"&&r.labels.length===0))return reject("invalid");
 if(s.suggestions?.key===r.key)return reject("duplicate");
 return {status:"accepted",state:{...s,suggestions:{key:r.key,labels:r.labels.map(l=>({...l})),confidence:r.confidence}}};
}
function effective(s){
 if(Array.isArray(s.manual))return [...s.manual];
 if(!s.suggestions||!plan(s).some(j=>j.level===2&&j.key===s.suggestions.key)||s.suggestions.confidence!=="accepted")return [];
 return s.suggestions.labels.map(l=>l.id);
}

return Object.freeze({plan,accept,effective})
})()
