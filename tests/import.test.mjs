import test from 'node:test'
import assert from 'node:assert/strict'
import {deflateRawSync,crc32} from 'node:zlib'
import '../public/import.js'

const {parseShared, parseLikes, readLikesFile}=globalThis
const id='7312345678912345678', date='2026-03-08 12:34:56'
const url='https://www.tiktok.com/share/video/'+id+'/'
const link2='https://www.tiktok.com/@demo/video/'+id
const ignored='https://www.tiktok.com/@demo/video/7300011122223333444'
const txt='Date: '+date+'\r\nVideo Link: '+url+'?s=foo'
const all=JSON.stringify({'Your Activity':{
  'Like List':{ItemFavoriteList:[{date,link:url}]},
  'Video Browsing History':{VideoList:[{date,link:ignored}]},
  'Favorite Videos':{FavoriteVideoList:[{date,link:ignored}]}
}})
const expected=[{date,url,id}]

// Synthetic ZIPs exercise both Android-compatible stored and raw-deflate paths.
function zip(files) {
  const local=[], central=[]
  let offset=0
  for (const [file,source,method=8,opts={}] of files) {
    const name=Buffer.from(file), data=Buffer.from(source)
    const packed=method===8?deflateRawSync(data):data
    const h=Buffer.alloc(30)
    h.writeUInt32LE(0x04034b50)
    h.writeUInt16LE(20,4)
    h.writeUInt16LE(opts.flags||0,6)
    h.writeUInt16LE(method,8)
    h.writeUInt32LE(opts.crc??crc32(data),14)
    h.writeUInt32LE(packed.length,18)
    h.writeUInt32LE(opts.size??data.length,22)
    h.writeUInt16LE(name.length,26)
    local.push(h,name,packed)
    const c=Buffer.alloc(46)
    c.writeUInt32LE(0x02014b50)
    h.copy(c,6,4)
    c.writeUInt32LE(offset,42)
    central.push(c,name)
    offset+=h.length+name.length+packed.length
  }
  const end=Buffer.alloc(22)
  end.writeUInt32LE(0x06054b50)
  end.writeUInt16LE(files.length,8)
  end.writeUInt16LE(files.length,10)
  end.writeUInt32LE(Buffer.concat(central).length,12)
  end.writeUInt32LE(offset,16)
  return new File([...local,...central,end],'TikTok.zip')
}
test('TXT and JSON likes only, dates and repeated links', async()=>{
  assert.deepEqual(parseLikes(txt+'\nLink: '+link2+'\nLink: garbage'),expected)
  assert.deepEqual(parseLikes.stats,{skipped:1,duplicates:1})
  assert.deepEqual(parseLikes('Дата: '+date+'\nСсылка на видео: '+url),expected)
  assert.deepEqual(parseLikes('Date: '+date+' Video Link: https://www.tiktokv.com/share/video/'+id+'/'), expected)
  assert.deepEqual(parseLikes('Date: '+date+'\nVideo Link: www.tiktokv.com/share/video/'+id+'/'), expected)
  assert.deepEqual(parseShared('https://www.tiktokv.com/@bogus/video/'+id), [])
  assert.deepEqual(parseLikes(all),expected)
  assert.deepEqual(await readLikesFile(new File([txt],'Like List.txt')),expected)
  assert.deepEqual(await readLikesFile(new File([all],'user_data_tiktok.json')),expected)
  await assert.rejects(readLikesFile(new File([txt],'Watch History.txt')))
  assert.deepEqual(parseLikes(JSON.stringify([{Date:date,Link:url}])),expected)
})
test('links pasted from mobile, tracking removed, short links preserved',()=>{
  const text='Смотри! '+link2+'?x=abc (https://vm.tiktok.com/ZAbCD/?test=1), vt.tiktok.com/Q12345/ www.tiktok.com/t/ZQ777/ '+url
  const items=parseShared(text)
  assert.deepEqual(items.map(i=>i.id),[id,'short:https://vm.tiktok.com/ZAbCD/','short:https://vt.tiktok.com/Q12345/','short:https://www.tiktok.com/t/ZQ777/'])
  assert.equal(items[0].url,link2)
  assert.equal(parseShared.stats.duplicates,1)
  assert.equal(parseShared('https://www.tiktok.com/@x/photo/'+id)[0].id,id)
})
test('no nested, credential, port, spoofed or unrelated URLs',()=>{
  for (const raw of ['http://tiktok.com.evil.test/v/123456','https://foo@www.tiktok.com/share/video/123456','https://www.tiktok.com:8001/v/123456','https://a.com/?href='+url,'https://vm.tiktok.com/%22','ftp://www.tiktok.com/v/123456','https://www.tiktok.com/@x/video/123456/../987654','https://www.tiktok.com/@x%22/video/123456']) {
    assert.deepEqual(parseShared(raw),[])
    assert.deepEqual(parseLikes('Link: '+raw),[])
  }
})
test('ZIP JSON plus irrelevant files and malicious names',async()=>{
  assert.deepEqual(await readLikesFile(zip([
    ['user_data_tiktok.json',all],
    ['../Like List.txt',ignored],
    ['Direct Messages/messages.json',JSON.stringify([{link:ignored}])],
    ['Your Activity/Watch History.txt',ignored,0,{crc:123}]
  ])),expected)
})
test('ZIP with deflated or stored TXT, UTF-8 filenames and duplicate entries',async()=>{
  for (const method of [0,8]) {
    const file=zip([['Activity/Like List.txt',txt,method],['Активность/Лайки.txt',link2],['Activity/Favorite Videos.txt',ignored]])
    assert.deepEqual(await readLikesFile(file),expected)
    assert.equal(parseLikes.stats.duplicates,1)
  }
})
test('invalid ZIPs fail without returning partial results',async()=>{
  for (const f of [
    new File(['nope'],'bad.zip'),
    zip([['activity/Favorites.txt',txt]]),
    zip([['likes.txt',txt,8,{crc:42}]]),
    zip([['likes.txt',txt,8,{size:100_000_000}]]),
    zip([['likes.txt',txt,8,{size:1}]]),
    zip([['likes.txt',txt,8,{flags:1}]]),
    zip([['likes.txt',txt,91]]),
    zip([['likes.txt',txt],['Лайки.txt',txt,8,{crc:7}]])
  ]) await assert.rejects(readLikesFile(f))
})
test('8,000 unique IDs remain exact across import formats',async()=>{
  const rows=Array.from({length:8000},(_,i)=>'https://www.tiktok.com/share/video/731234567891234'+String(i).padStart(4,'0')+'/')
  const file=zip([['Activity/Like List.txt',rows.join('\n')]])
  const items=await readLikesFile(file)
  assert.equal(items.length,8000)
  assert.equal(items.at(-1).id,'7312345678912347999')
})
