/** Pure research evidence coordination: no data source, model, persistence, or network. */
const kinds=['ocr','asr'];
const sourceKinds=new Set([...kinds,'caption','publisher_title','user_note','explicit_tag']);
const isKey=x=>typeof x==='string'&&x.length>0&&x.length<=512;
const normalized=x=>x.normalize('NFKC').trim().replace(/\s+/gu,' ').toLowerCase();
const semantic=x=>typeof x==='string'&&/\p{L}/u.test(x.replace(/(?:https?:\/\/|www\.)\S+/giu,''));
function current(s,kind){
  const a=s.asset, analyzer=s.analyzers?.[kind];
  if(!kinds.includes(kind)||!isKey(s.recordId)||!Number.isSafeInteger(s.grantEpoch)||a?.local!==true||a.permission!=='allowed'||!isKey(a.id)||!isKey(a.version)||!isKey(analyzer))return null;
  // Deliberately excludes aggregate revision: OCR and ASR can finish independently.
  const key=JSON.stringify([s.recordId,s.grantEpoch,a.id,a.version,kind,analyzer]);
  return {recordId:s.recordId,grantEpoch:s.grantEpoch,assetId:a.id,assetVersion:a.version,kind,analyzer,key};
}
export function planMedia(s){return kinds.map(kind=>current(s,kind)).filter(j=>j&&s.completed?.[j.kind]!==j.key);}
export function acceptMedia(s,r){
 const reject=status=>({status,state:s});
 const j=r&&current(s,r.kind);
 if(!j||Object.keys(j).some(k=>r[k]!==j[k]))return reject('stale');
 if(s.completed?.[r.kind]===j.key)return reject('duplicate');
 if(r.status!=='ok'||!Array.isArray(r.chunks)||r.chunks.length>500||!Number.isSafeInteger(s.revision)||s.revision>=Number.MAX_SAFE_INTEGER)return reject('invalid');
 const seenId=new Set(), seenText=new Set(), accepted=[];let total=0;
 for(const c of r.chunks){
    if(!c||!isKey(c.id)||seenId.has(c.id)||typeof c.text!=='string'||c.text.length>16000||!Number.isSafeInteger(c.startMs)||!Number.isSafeInteger(c.endMs)||c.startMs<0||c.endMs<c.startMs)return reject('invalid');
    seenId.add(c.id);total+=c.text.length;if(total>100000)return reject('invalid');
    const n=normalized(c.text);if(!semantic(n)||seenText.has(n))continue;seenText.add(n);
    accepted.push({id:JSON.stringify([j.key,c.id]),kind:j.kind,text:c.text,permission:'allowed',sourceKey:j.key,assetId:j.assetId,startMs:c.startMs,endMs:c.endMs});
 }
 // A new successful version replaces the previous output of this channel only; no manual edits.
 const evidence=(s.evidence??[]).filter(e=>e.kind!==j.kind).concat(accepted);
 return {status:'accepted',state:{...s,revision:s.revision+1,evidence,completed:{...s.completed,[j.kind]:j.key}}};
}
export function semanticInputs(s){
 return (s.evidence??[]).filter(e=>e?.permission==='allowed'&&sourceKinds.has(e.kind)&&semantic(e.text)&&(!kinds.includes(e.kind)||current(s,e.kind)?.key===e.sourceKey));
}
