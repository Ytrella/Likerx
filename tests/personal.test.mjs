import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import worker from '../dist/server/index.js'
import '../public/import.js'
const {parseBackup,selectRows,coverUrl}=Function(readFileSync('public/library.js','utf8')+';return {parseBackup,selectRows,coverUrl}')()
const id='7000000000000000001',url='https://www.tiktok.com/share/video/'+id+'/'
test('Personal separates dates and keeps both lists on a shared ID, excludes sounds',async()=>{
 const data={'Likes and Favorites':{'Favorite Sounds':{FavoriteSoundList:[{Link:url.replace(id,'77777')}]},'Like List':{ItemFavoriteList:[{link:url,date:'2025-01-01'}]},'Favorite Videos':{FavoriteVideoList:[{Link:url,Date:'2025-02-02'},{Link:url.replace(id,'88888'),Date:'2025-03-03'}]}}}
 const rows=await readLikesFile(new File([JSON.stringify(data)],'user_data_tiktok.json'),{personal:true})
 assert.equal(rows.length,2)
 assert.deepEqual(rows[0].sources,{like:'2025-01-01',favorite:'2025-02-02'})
 const restored=parseBackup(JSON.stringify({format:'likerx:1',rows}))
 assert.equal(selectRows(restored,-3,'избранное').length,2)
 assert.equal(selectRows(restored,-3,'лайк').length,1)
 assert.equal(coverUrl('https://cdn.tiktokcdn.com.example.com/x'),'')
})
test('Personal validates public item ID and accepts anonymous export redirects',async t=>{
 let itemId=id
 t.mock.method(globalThis,'fetch',async target=>{
  if(target===url)return Response.redirect('https://www.tiktok.com/@/video/'+id+'/')
  if(target.includes('/oembed?'))return Response.json({embed_product_id:id})
  const data={__DEFAULT_SCOPE__:{'webapp.video-detail':{statusCode:0,itemInfo:{itemStruct:{id:itemId,desc:'description',video:{duration:15,cover:'https://test.tiktokcdn.com/image'}}}}}}
  return new Response('<script id="__UNIVERSAL_DATA_FOR_REHYDRATION__">'+JSON.stringify(data)+'</script>')
 })
 const lookup=async()=> (await worker.fetch(new Request('https://localhost/api/post',{method:'POST',headers:{'X-Likerx':'lookup','Content-Type':'application/json'},body:JSON.stringify({url})}),{})).json()
 const item=await lookup()
 assert.equal(item.caption,'description')
 assert.equal(item.duration,15)
 assert.equal(parseShared(item.url)[0].id,id)
 itemId='99999'
 assert.equal((await lookup()).caption,undefined)
})
