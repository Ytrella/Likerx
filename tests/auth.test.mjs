import test from 'node:test'
import assert from 'node:assert/strict'
import worker from '../dist/server/index.js'

const origin='https://likerx-7xf4.smilingporcupine64.chatgpt.site'
const callback=origin+'/auth/tiktok/callback'
const env={TIKTOK_CLIENT_KEY:'example',TIKTOK_CLIENT_SECRET:'fixture'}
const get=(url,cookie='',config=env)=>worker.fetch(new Request(new URL(url,origin),{headers:{cookie}}),config)
function cookie(response,name){
 const value=response.headers.getSetCookie().find(s=>s.startsWith('__Host-lx'+name+'='))
 assert.ok(value)
 return value.split(';')[0]
}
async function start(){
 const r=await get('/auth/tiktok')
 assert.equal(r.status,303)
 const url=new URL(r.headers.get('Location'))
 assert.equal(url.origin+url.pathname,'https://www.tiktok.com/v2/auth/authorize/')
 const params=url.searchParams
 assert.equal(params.get('client_key'),env.TIKTOK_CLIENT_KEY)
 assert.equal(params.get('redirect_uri'),callback)
 assert.equal(params.get('scope'),'user.info.basic')
 assert.equal(params.get('response_type'),'code')
 assert.ok(params.get('state'))
 return {state:params.get('state'),session:cookie(r,'state')}
}
test('Both credentials are required',async()=>{
 for(const config of [{},{TIKTOK_CLIENT_KEY:'example'},{TIKTOK_CLIENT_SECRET:'fixture'}]){
  assert.deepEqual(await (await get('/auth/status','',config)).json(),{ready:false,name:null})
  assert.equal((await get('/auth/tiktok','',config)).headers.get('Location'),'/?login=off')
 }
})
test('Consent declined or expired, no API calls',async t=>{
 const mock=t.mock.method(globalThis,'fetch',async()=>Response.error())
 const {state,session}=await start()
 for(const [query,cookieValue] of [['error=access_denied',session],['code=expired','']]){
  const r=await get(callback+'?state='+state+'&'+query,cookieValue)
  assert.equal(r.headers.get('Location'),'/?login=cancel')
  assert.match(r.headers.get('Set-Cookie'),/Max-Age=0/)
 }
 assert.equal(mock.mock.callCount(),0)
})
test('Token and profile requests, Unicode session and logout',async t=>{
 const calls=[]
 t.mock.method(globalThis,'fetch',async (url,options)=>{
  calls.push(new Request(url,options))
  return Response.json(calls.length===1?{access_token:'sample'}:{data:{user:{open_id:'user1',display_name:'Артём 🏁'}}})
 })
 const {state,session}=await start()
 const code='test+123=/'
 const r=await get(callback+'?'+new URLSearchParams({state,code}),session)
 assert.equal(r.headers.get('Location'),'/?login=ok')
 assert.equal(calls.length,2)
 const [token,profile]=calls
 assert.equal(token.url,'https://open.tiktokapis.com/v2/oauth/token/')
 assert.equal(token.method,'POST')
 assert.deepEqual(Object.fromEntries(await token.formData()),{
  client_key:env.TIKTOK_CLIENT_KEY,client_secret:env.TIKTOK_CLIENT_SECRET,
  grant_type:'authorization_code',code,redirect_uri:callback
 })
 assert.equal(profile.url,'https://open.tiktokapis.com/v2/user/info/?fields=open_id,display_name')
 assert.equal(profile.headers.get('Authorization'),'Bearer sample')
 const user=cookie(r,'user')
 assert.equal((await (await get('/auth/status',user)).json()).name,'Артём 🏁')
 const logout=await worker.fetch(new Request(origin+'/auth/logout',{method:'POST',headers:{Origin:origin,Cookie:user}}),env)
 assert.equal(logout.headers.get('Location'),'/')
 assert.equal(cookie(logout,'user'),'__Host-lxuser=')
 assert.equal(cookie(logout,'state'),'__Host-lxstate=')
})
test('Logout form must preserve same-origin POST Origin',async()=>{
 const html=await get('/')
 assert.doesNotMatch(html.headers.get('Referrer-Policy')||'',/^no-referrer$/i)
})
test('Unavailable TikTok service does not create user session',async t=>{
 t.mock.method(globalThis,'fetch',async()=>new Response('Unavailable',{status:503}))
 const {state,session}=await start()
 const r=await get(callback+'?state='+state+'&code=test',session)
 assert.equal(r.headers.get('Location'),'/?login=error')
 assert.doesNotMatch(r.headers.get('Set-Cookie'),/__Host-lxuser=/)
})
test('Two TikTok identities receive distinct stable storage namespaces and the guest gets none',async t=>{
 let id='user-A'
 t.mock.method(globalThis,'fetch',async url=>url.includes('/token/')?Response.json({access_token:'test'}):Response.json({data:{user:{open_id:id,display_name:'Одинаковое имя'}}}))
 async function logIn(){
 const {session,state}=await start()
 const r=await get(callback+'?code=x&state='+state,session)
 return (await (await get('/auth/status',cookie(r,'user'))).json()).account
 }
 const a=await logIn()
 assert.ok(a);assert.equal(await logIn(),a)
 id='user-B';assert.notEqual(await logIn(),a)
 assert.equal((await (await get('/auth/status')).json()).account,undefined)
})
