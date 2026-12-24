import w from './dist/server/index.js'
import assert from 'node:assert/strict'
const site='https://likerx-7xf4.smilingporcupine64.chatgpt.site'
const env={TIKTOK_CLIENT_KEY:'test',TIKTOK_CLIENT_SECRET:'fixture'}
const get=(p,cookie='',config=env)=>w.fetch(new Request(site+p,{headers:{cookie}}),config)
assert.equal((await get('/')).status,200)
assert.equal((await (await get('/auth/status','',{})).json()).ready,false)
let r=await get('/auth/tiktok'),state=new URL(r.headers.get('location')).searchParams.get('state')
let cookie=r.headers.get('set-cookie').split(';')[0]
const callback='/auth/tiktok/callback?code=x&state='
assert.equal((await get(callback+'bad',cookie)).headers.get('location'),'/?login=cancel')
globalThis.fetch=async url=>Response.json(url.includes('/token/')?{access_token:'test'}:{data:{user:{open_id:'abc',display_name:'Артём'}}})
r=await get(callback+state,cookie)
assert.equal(r.headers.get('location'),'/?login=ok')
cookie=r.headers.getSetCookie()[1].split(';')[0]
assert.equal((await (await get('/auth/status',cookie)).json()).name,'Артём')
assert.equal((await (await get('/auth/status',cookie.slice(0,-5))).json()).name,null)
r=await w.fetch(new Request(site+'/auth/logout',{method:'POST',headers:{Origin:site,cookie}}),env)
assert.match(r.headers.get('set-cookie'),/Max-Age=0/)
console.log('PASS')
