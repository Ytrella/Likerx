import assert from 'node:assert/strict';
import { planMedia, acceptMedia, semanticInputs } from './ledger.mjs';
const base=()=>({recordId:'9007199254740993001',revision:7,grantEpoch:1,asset:{id:'local-a',version:'bytes-v1',local:true,permission:'allowed'},analyzers:{ocr:'ocr-v1',asr:'asr-v1'},manual:['user-category'],evidence:[],completed:{}});
const chunk=(text,id='c1',startMs=0,endMs=1000)=>({id,text,startMs,endMs});
const result=(s,kind,chunks)=>({...planMedia(s).find(x=>x.kind===kind),status:'ok',chunks});
const a=base();
const cases={
 'non-boolean local flag is invalid':()=>assert.deepEqual(planMedia({...a,asset:{...a.asset,local:'true'}}),[]),
 'unknown source kind cannot become semantic input':()=>assert.deepEqual(semanticInputs({...a,evidence:[{id:'x',kind:'video_id',text:'sports',permission:'allowed'}]}),[]),
 'no local permitted asset means no analysis':()=>assert.deepEqual(planMedia({...a,asset:{...a.asset,local:false}}),[]),
 'OCR and ASR independently scheduled':()=>assert.deepEqual(planMedia(a).map(x=>x.kind),['ocr','asr']),
 'permission revoke invalidates in-flight OCR':()=>assert.equal(acceptMedia({...a,grantEpoch:2,asset:{...a.asset,permission:'revoked'}},result(a,'ocr',[chunk('русский текст')])).status,'stale'),
 'new asset bytes invalidate in-flight ASR':()=>assert.equal(acceptMedia({...a,asset:{...a.asset,version:'bytes-v2'}},result(a,'asr',[chunk('hello')])).status,'stale'),
 'model version invalidates in-flight OCR':()=>assert.equal(acceptMedia({...a,analyzers:{...a.analyzers,ocr:'ocr-v2'}},result(a,'ocr',[chunk('hello')])).status,'stale'),
 'parallel OCR/ASR both accepted after revision changes':()=>{const x=acceptMedia(a,result(a,'ocr',[chunk('субтитры')]));const y=acceptMedia(x.state,result(a,'asr',[chunk('speech')]));assert.equal(y.status,'accepted');assert.equal(y.state.revision,9);assert.deepEqual(semanticInputs(y.state).map(e=>e.kind).sort(),['asr','ocr']);},
 'retry same result is idempotent':()=>{const r=result(a,'ocr',[chunk('text')]);const x=acceptMedia(a,r);assert.equal(acceptMedia(x.state,r).status,'duplicate');},
 'duplicate OCR chunks do not amplify identical evidence':()=>{const x=acceptMedia(a,result(a,'ocr',[chunk('Hello'),chunk('  HELLO  ','c2',1000,2000)]));assert.equal(semanticInputs(x.state).length,1);},
 'URL-only and empty do not become semantic evidence':()=>{const x=acceptMedia(a,result(a,'ocr',[chunk('https://example.invalid/fitness'),chunk('  ','c2')]));assert.equal(x.status,'accepted');assert.deepEqual(semanticInputs(x.state),[]);},
 'empty analysis marks complete without false category':()=>{const x=acceptMedia(a,result(a,'asr',[]));assert.equal(x.status,'accepted');assert.equal(planMedia(x.state).filter(j=>j.kind==='asr').length,0);assert.deepEqual(semanticInputs(x.state),[]);},
 'failed analysis remains retryable':()=>{const r={...result(a,'asr',[]),status:'error'};const x=acceptMedia(a,r);assert.equal(x.status,'invalid');assert.equal(planMedia(x.state).length,2);},
 'manual choice survives analysis':()=>{let x=acceptMedia(a,result(a,'ocr',[chunk('cars')]));assert.deepEqual(x.state.manual,['user-category']);},
 'revoking asset makes stored derived evidence unavailable':()=>{let x=acceptMedia(a,result(a,'ocr',[chunk('text')]));assert.equal(semanticInputs({...x.state,grantEpoch:2,asset:{...a.asset,permission:'revoked'}}).length,0);},
 'new analyzer supersedes previous derived data':()=>{let x=acceptMedia(a,result(a,'ocr',[chunk('old')]));let y={...x.state,analyzers:{...a.analyzers,ocr:'ocr-v2'}};assert.deepEqual(semanticInputs(y),[]);assert.equal(planMedia(y).filter(j=>j.kind==='ocr').length,1);let z=acceptMedia(y,result(y,'ocr',[chunk('new')]));assert.deepEqual(semanticInputs(z.state).map(e=>e.text),['new']);},
 'same ID from different record rejected':()=>assert.equal(acceptMedia({...a,recordId:'other'},result(a,'ocr',[chunk('text')])).status,'stale'),
 'invalid segment times rejected':()=>assert.equal(acceptMedia(a,result(a,'asr',[chunk('text','bad',2000,1000)])).status,'invalid'),
 'manual note independent of media permission':()=>{const note={id:'n',kind:'user_note',text:'sports',permission:'allowed'};assert.deepEqual(semanticInputs({...a,asset:{...a.asset,permission:'revoked'},evidence:[note]}),[note]);},
 'same chunk ID conflict invalid':()=>assert.equal(acceptMedia(a,result(a,'asr',[chunk('a'),chunk('b')])).status,'invalid'),
 'oversized payload rejected':()=>assert.equal(acceptMedia(a,result(a,'ocr',[chunk('x'.repeat(16001))])).status,'invalid'),
 'distinct conflicting channels preserved, no auto category':()=>{let x=acceptMedia(a,result(a,'ocr',[chunk('winter fragrances')]));let y=acceptMedia(x.state,result(a,'asr',[chunk('gaming laptop')]));assert.equal(semanticInputs(y.state).length,2);assert.deepEqual(y.state.manual,a.manual);assert.equal(y.state.category,undefined);}
};
let pass=0;for(const [name,test] of Object.entries(cases)){try{test();console.log('PASS',name);pass++;}catch(e){console.error('FAIL',name,e.message)}}console.log(`${pass}/${Object.keys(cases).length}`);if(pass!==Object.keys(cases).length)process.exitCode=1;
