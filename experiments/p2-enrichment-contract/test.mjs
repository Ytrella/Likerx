import assert from 'node:assert/strict';
import {plan,accept,effective} from './contract.mjs';
const m={id:"e5-lab",version:"model-test-hash",taxonomy:"tax-v1",calibration:"cal-v1"};
const s={id:"9007199254740993001",revision:1,grantEpoch:1,model:m,manual:null,evidence:[],asset:null,suggestions:null};
const evidence={id:"e1",kind:"caption",value:"local approved text",source:"selected_local",permission:"allowed",revision:1};
const base={...s,evidence:[evidence]};
const job=()=>plan(base)[0];
const response=(j,patch={})=>({...j,status:"ok",labels:[{id:"theme-a",score:.88}],confidence:"accepted",...patch});
const tests={
 "L0 must not issue jobs":()=>assert.deepEqual(plan(s),[]),
 "expired evidence not used":()=>assert.deepEqual(plan({...base,evidence:[{...evidence,permission:"revoked"}]}),[]),
 "valid text enables only L2":()=>assert.deepEqual(plan(base).map(j=>j.level),[2]),
 "local asset permission required":()=>assert.deepEqual(plan({...s,asset:{id:"a",revision:1,permission:"denied"}}),[]),
 "allowed local asset queues L3 and L4":()=>assert.deepEqual(plan({...s,asset:{id:"a",revision:1,permission:"allowed",local:true}}).map(j=>j.level),[3,4]),
 "remote link cannot queue media tasks":()=>assert.deepEqual(plan({...s,asset:{id:"a",revision:1,permission:"allowed",local:false}}),[]),
 "stale evidence revision result rejected":()=>assert.equal(accept({...base,revision:2},response(job())).status,"stale"),
 "revoked grant epoch result rejected":()=>assert.equal(accept({...base,grantEpoch:2},response(job())).status,"stale"),
 "different model version result rejected":()=>assert.equal(accept({...base,model:{...m,version:"new"}},response(job())).status,"stale"),
 "result from missing source not accepted":()=>assert.equal(accept({...base,evidence:[]},response(job())).status,"stale"),
 "matching response accepted":()=>assert.equal(accept(base,response(job())).status,"accepted"),
 "repeat matching response idempotent":()=>{let x=accept(base,response(job()));assert.equal(accept(x.state,response(job())).status,"duplicate")},
 "abstain is empty":()=>{let x=accept(base,response(job(),{confidence:"abstain",labels:[]}));assert.deepEqual(effective(x.state),[])},
 "abstain with labels invalid":()=>assert.equal(accept(base,response(job(),{confidence:"abstain"})).status,"invalid"),
 "NaN score invalid":()=>assert.equal(accept(base,response(job(),{labels:[{id:"a",score:NaN}]})).status,"invalid"),
 "manual category survives":()=>{let x=accept({...base,manual:["owner-choice"]},response(job()));assert.deepEqual(effective(x.state),["owner-choice"])},
 "explicit manual no-category survives":()=>{let x=accept({...base,manual:[]},response(job()));assert.deepEqual(effective(x.state),[])},
 "stale cached auto result not surfaced":()=>{let x=accept(base,response(job()));assert.deepEqual(effective({...x.state,revision:2}),[])},
 "no guessing from URL masquerading as caption":()=>assert.deepEqual(plan({...base,evidence:[{...evidence,value:"https://example.invalid/fitness"}]}),[])
};
let fail=0;for(const [n,f] of Object.entries(tests)){try{f();console.log("PASS",n)}catch(e){fail++;console.log("FAIL",n,e.message)}}console.log(Object.keys(tests).length-fail+"/"+Object.keys(tests).length);if(fail)process.exitCode=1;
