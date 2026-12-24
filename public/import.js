// The only public data is the deduplicated list of links and dates.
// No links are opened, followed or sent to a service as part of parsing.
const likeImport = (() => {
  const maxBytes = 80_000_000, maxZip = 512_000_000, maxItems = 150_000
  const normalize = s => s.toLowerCase().replace(/[\s_()\-.:]/g, '')
  const liked = new Set([
    'like', 'likes', 'likelist', 'likedvideos', 'likedvideolist', 'likedposts',
    'likeditems', 'itemfavoritelist', 'itemlikelist', 'videolikes',
    'лайки', 'списоклайков', 'понравившиесявидео', 'понравившиесяпубликации',
    'понравилось', 'отметкинравится', 'видеокоторыевампонравились'
  ])
  const other = new Set([
    'watchhistory','videobrowsinghistory','browsinghistory','videohistory',
    'favoritevideos','favorites','favoritevideolist','post','posts','comments',
    'searchhistory','directmessages','историяпросмотров','избранное','избранныевидео',
    'комментарии','личныесообщения','историяпоиска'
  ])
  const infoLink = new Set(['link','url','videolink','videourl','ссылка','ссылканавидео'])
  const day = /\d{4}-\d\d-\d\d(?:[ T]\d\d:\d\d(?::\d\d)?)?/
  const hostRule = /^(?:(?:www|m|vm|vt)\.)?tiktok\.com$/i

  function canonical(raw) {
    if (typeof raw !== 'string' || raw.length > 4096) return
    const input = raw.trim()
    // Inspect the authority and path before URL can silently normalize them.
    const rawPath = input.match(/^(?:https?:\/\/)?([^/?#]+)(\/[^?#]*)/i)
    if (!rawPath || /[\s\\]/.test(input)) return
    // Older exported Like List.txt files use www.tiktokv.com. Extract only
    // the numeric share ID and never navigate to the legacy host itself.
    const legacy = /^(?:www\.)?tiktokv\.com$/i.test(rawPath[1]) && /^\/share\/video\/\d{5,24}\/?$/.test(rawPath[2])
    if (!legacy && !hostRule.test(rawPath[1])) return
    const host = rawPath[1].toLowerCase(), path = rawPath[2]
    const short = /^(vm|vt)\./.test(host)
    const code = path.match(short ? /^\/([A-Za-z0-9_-]{3,100})\/?$/ : /^\/t\/([A-Za-z0-9_-]{3,100})\/?$/)
    if (code) {
      const url = 'https://' + (short ? host+'/' : 'www.tiktok.com/t/') + code[1] + '/'
      return {id:'short:'+url, url}
    }
    if (short) return
    const match = path.match(/^\/(?:@[\p{L}\p{N}_.-]{1,100}\/(?:video|photo)|share\/(?:video|photo)|video|v)\/(\d{5,24})(?:\.html)?\/?$/u)
    if (match) return {id:match[1], url:'https://www.tiktok.com'+path}
  }

  function batch(personal=false) {
    const favoriteKeys=new Set(['favoritevideos','favoritevideolist','favouritevideos','favouritevideolist','избранныевидео'])
    const rows = new Map(), stats = {duplicates:0, skipped:0}
    function add(raw, date, kind="like") {
      const item = canonical(raw)
      if (!item) {stats.skipped++; return}
      const savedDate = typeof date === 'string' ? date.match(day)?.[0] || '' : ''
      if (rows.has(item.id)) {
        const old = rows.get(item.id)
        if (!old.date) old.date = savedDate
        if(personal && !old.sources[kind])old.sources[kind]=savedDate
        stats.duplicates++
        return
      }
      if (rows.size >= maxItems) throw Error('Слишком много ссылок. Раздели список на части.')
      rows.set(item.id, {...item, date:savedDate,...(personal?{sources:{[kind]:savedDate}}:{})})
    }
    function json(obj, inLikes, depth = 0, kind='like') {
      if (depth > 48 || !obj) return
      if (Array.isArray(obj)) {
        for (const value of obj) {
          if (inLikes && typeof value === 'string') add(value,'',kind)
          else json(value, inLikes, depth+1,kind)
        }
        return
      }
      if (typeof obj !== 'object') return
      for (const k of Object.keys(obj)) {
        const key = normalize(k), value = obj[k]
        if(personal && favoriteKeys.has(key)){json(value,true,depth+1,'favorite');continue}
        if (other.has(key)) continue
        if (inLikes && infoLink.has(key)) add(value, obj.Date || obj.date || obj.Дата || obj.дата,kind)
        else if (typeof value === 'object') json(value, inLikes || liked.has(key), depth+1,kind)
      }
    }
    function txt(s) {
      let date = '', enabled = true
      for (const row of s.split(/\r?\n/)) {
        const line = row.trim()
        if (!line) continue
        if (line.length < 150) {
          const key = normalize(line)
          if (liked.has(key) || other.has(key)) {
            enabled = liked.has(key)
            date = ''
            continue
          }
        }
        if (!enabled) continue
        if (/^(Date|Дата)\s*[:：]/i.test(line)) {
          date = line
          const sameLine=line.match(/(?:Video\s*(?:Link|URL)|URL|Link|Ссылка(?: на видео)?)\s*[:：]\s*(\S+)/i)
          if (sameLine) {add(sameLine[1],date);date=''}
        }
        else if (/^(?:(?:Video\s*(?:Link|URL)|URL|Link|Ссылка(?: на видео)?)\s*[:：]|https?:\/\/|(?:[\w]+\.)?tiktokv?\.com\/)/i.test(line)) {
          add(line.replace(/^(?:Video\s*(?:Link|URL)|URL|Link|Ссылка(?: на видео)?)\s*[:：]\s*/i, ''), date)
          date = ''
        }
      }
    }
    function parse(raw, {forceJSON=false, allowBare=true, likeFile=false}={}) {
      const s = raw.trim()
      if (forceJSON || /^[\[{]/.test(s)) {
        let obj
        try { obj=JSON.parse(s) } catch {throw Error('Не удалось прочитать JSON. Проверь файл выгрузки.')}
        json(obj, likeFile || (allowBare && Array.isArray(obj)))
      } else txt(s)
    }
    function result() {
      parseLikes.stats = stats
      return [...rows.values()]
    }
    return {add, parse, result}
  }
  function parseLikes(text) {
    const b = batch()
    b.parse(text)
    return b.result()
  }
  function parseShared(text) {
    const b = batch()
    // A genuine share can include a free-form caption. Do not treat query
    // arguments from an unrelated URL as a TikTok share.
    for (const found of String(text).matchAll(/(?:^|[\s(<"'«“，,;])((?:https?:\/\/|(?:[\w]+\.)?tiktokv?\.com\/)[^\s<>"'«»“”]+)/gi)) {
      b.add(found[1].replace(/[.,!?;:，。)\]}…]+$/u,''))
    }
    const items = b.result()
    parseShared.stats = parseLikes.stats
    return items
  }

  // Read only the ZIP central directory, then individual selected members.
  // Never extract names as filesystem paths or read the other export files.
  const crcTable = Uint32Array.from({length:256}, (_, n) => {
    for(let i=0;i<8;i++) n = n & 1 ? 0xedb88320 ^ (n>>>1) : n>>>1
    return n >>> 0
  })
  function checkCRC(bytes) {
    let n=0xffffffff
    for (let i=0;i<bytes.length;i++) n = (n>>>8) ^ crcTable[(n^bytes[i]) & 255]
    return (n^0xffffffff)>>>0
  }
  function requireZip(ok) {
    if (!ok) throw Error('Архив повреждён или формат ZIP не поддерживается. Попробуй распаковать файл на телефоне.')
  }
  function checkedSize(size) {
    if (size>maxBytes) throw Error('Объём данных больше 80 МБ. Выбери отдельный файл лайков.')
  }
  async function view(file, start, size) {
    requireZip(start >= 0 && start + size <= file.size)
    return new DataView(await file.slice(start,start+size).arrayBuffer())
  }
  async function contents(file, entry, end) {
    const {offset, packed, size, method, crc, filename} = entry
    const head = await view(file,offset,30)
    requireZip(head.getUint32(0,true)===0x04034b50 && head.getUint16(8,true)===method)
    const nameSize=head.getUint16(26,true)
    const start=offset+30+nameSize+head.getUint16(28,true)
    requireZip(!(head.getUint16(6,true)&1) && start+packed<=end)
    const localName = await file.slice(offset+30,offset+30+nameSize).text()
    requireZip(filename===localName)
    const data=file.slice(start,start+packed)
    let bytes
    if (method===0) {
      requireZip(size===packed)
      bytes=new Uint8Array(await data.arrayBuffer())
    } else {
      requireZip(method===8)
      let stream
      try {stream=data.stream().pipeThrough(new DecompressionStream('deflate-raw'))}
      catch {throw Error('Распакуй ZIP на телефоне и выбери TXT или JSON. Браузер не поддерживает распаковку.')}
      const reader=stream.getReader()
      bytes=new Uint8Array(size)
      let at=0
      try {
        for (;;) {
          const {value,done}=await reader.read()
          if(done) break
          requireZip(at+value.byteLength<=size)
          bytes.set(value,at)
          at+=value.byteLength
        }
        requireZip(at===size)
      } catch {
        await reader.cancel().catch(()=>{})
        requireZip(false)
      }
    }
    requireZip(checkCRC(bytes)===crc)
    return new TextDecoder().decode(bytes)
  }
  async function readArchive(file, b) {
    const last=Math.min(file.size,65557)
    const tail=await view(file,file.size-last,last)
    let pos=last-22
    while (pos>=0 && !(tail.getUint32(pos,true)===0x06054b50 && pos+22+tail.getUint16(pos+20,true)===last)) pos--
    requireZip(pos>=0 && tail.getUint32(pos+4,true)===0)
    const count=tail.getUint16(pos+10,true)
    const start=tail.getUint32(pos+16,true), length=tail.getUint32(pos+12,true)
    requireZip(count===tail.getUint16(pos+8,true) && count<=8192 && length<=4_000_000 && start+length<=file.size-last+pos)
    const dir=await view(file,start,length)
    const choices=[]
    let cursor=0
    for(let i=0;i<count;i++){
      requireZip(cursor+46<=length && dir.getUint32(cursor,true)===0x02014b50)
      const u16=k=>dir.getUint16(cursor+k,true),u32=k=>dir.getUint32(cursor+k,true)
      const next=cursor+46+u16(28)+u16(30)+u16(32)
      requireZip(next<=length)
      const filename = new TextDecoder().decode(new Uint8Array(dir.buffer,cursor+46,u16(28)))
      const parts=filename.replaceAll('\\','/').split('/'), base=parts.at(-1)
      const ext=base.match(/^(.+)\.(json|txt)$/i)
      if (ext && !filename.includes('\0') && !parts.some(p=>!p || p.startsWith('.') || p==='__MACOSX')) {
        const key=normalize(ext[1]), likeFile=liked.has(key), forceJSON=ext[2].toLowerCase()==='json'
        if (likeFile || forceJSON && /^(?:userdata(?:tiktok)?|tiktok(?:userdata|data|export)?|activity|youractivity|data|export)$/.test(key)) {
          choices.push({filename,likeFile,forceJSON,flags:u16(8),method:u16(10),crc:u32(16),packed:u32(20),size:u32(24),offset:u32(42)})
        }
      }
      cursor=next
    }
    if (!choices.length) throw Error('В ZIP нет файла лайков. Распакуй архив и выбери TXT с лайками или JSON TikTok.')
    const selected=choices.some(v=>v.likeFile)?choices.filter(v=>v.likeFile):choices
    requireZip(selected.length<=32)
    let size=0,packed=0
    for (const e of selected) {
      requireZip(!(e.flags&1) && e.offset<start)
      checkedSize(size+=e.size)
      checkedSize(packed+=e.packed)
    }
    for (const e of selected) {
      const text=await contents(file,e,start)
      b.parse(text,{forceJSON:e.forceJSON,allowBare:e.likeFile,likeFile:e.likeFile})
    }
  }
  async function readLikesFile(file,{personal=false}={}) {
    const b=batch(personal)
    if (!file?.size) throw Error('Файл пуст. Выбери другую выгрузку.')
    if (file.size>maxZip) throw Error('ZIP больше 512 МБ. Распакуй его и выбери отдельный файл лайков.')
    const filename=file.name||''
    const magic=await file.slice(0,2).text()
    if (/\.zip$/i.test(filename) || magic==='PK') await readArchive(file,b)
    else {
      checkedSize(file.size)
      const base=normalize(filename.replace(/\.(json|txt)$/i,''))
      if (other.has(base)) throw Error('Выбери файл с лайками или полный архив TikTok.')
      b.parse(await file.text(),{forceJSON:/\.json$/i.test(filename),likeFile:liked.has(base)})
    }
    const result=b.result()
    readLikesFile.stats=parseLikes.stats
    return result
  }
  return {parseLikes, parseShared, readLikesFile}
})()
Object.assign(globalThis,likeImport)
