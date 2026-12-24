// Порядок соответствует папкам Likerx. Два совпавших направления требуют решения владельца.
var classifyCaption = (() => {
  const rules = [
    /^(книг(?:а|и|у|е|ой|ам|ами|ах)?|книжн.*|книгиток|букток|booktok|books?|чточитать|чтопочитать)$/,
    /^(laptops?|keyboard|customkeyboard|magnetickeyboard|наушник.*|клавиатур.*|видеокарт.*|процессор.*|смартфон.*|гаджет.*|компьютер.*|ноутбук.*|пк|rtx\d*|ryzen|iphone\d*|xiaomi|wlmouse|airpods.*)$/,
    /^(духи|духов|духам|парфюм.*|аромат(?:а|ы|ов|ом|е|у|ах)?|perfumes?|fragrance.*|одеколон.*)$/,
    /^(спорт|фитнес.*|трениров.*|тренажер.*|бодибилдинг.*|подтягивани.*|приседани.*|упражнени.*|бицепс.*|трицепс.*|gym|workout.*)$/,
    /^(авто|cars?|ferrari|автомобил.*|автотюн.*|автоподбор.*|тюнинг.*|bmw|audi|mercedes|toyota|mazda|skoda|porsche|бмв|мазда|шкода|ауди|мерседес.*)$/,
    /^(стиль|шмотк.*|мода|одежд.*|гардероб.*|аутфит.*|кроссовк.*|куртк.*|джинс.*|худи|streetwear|outfit.*|fashion)$/,
    /^(саморазвити.*|самодисциплин.*|продуктивност.*|самосовершенствовани.*|прокрастинаци.*|таймменеджмент|мотиваци.*)$/,
    /^(аниме|манга|мангу|манги|манхв.*|anime.*|manga|анимеэдит.*)$/,
    /^(рецепт.*|готовим|кулинари.*|аэрогрил.*|выпечк.*|recipes?|cooking)$/,
    /^(crypto|memecoins?|trading|финанс.*|инвестиц.*|инвестировани.*|бюджет.*|накоплени.*|криптовалют.*|биткоин.*|bitcoin|трейдинг.*|доходност.*)$/,
    /^(уход|уходза.*|косметик.*|сыворотк.*|миноксидил.*|прическ.*|укладк.*|стрижк.*|skincare|барбер.*)$/,
    /^(rustgame|oxidegame|игры|видеоигр.*|киберспорт.*|геймпле.*|гейминг.*|кс2|cs2|valorant|deadlock|dota2?|дота2?|gaming|minecraft|майнкрафт.*)$/,
    /^(музык.*|трек[иаову]*|песн[ияюей]*|фонк.*|рэп|хардтек|phonk|hardtek|music|playlist|плейлист.*)$/,
  ]
  const tags = /#[\p{L}\p{M}\d_]+/gu
  const gap = /\s+[-–—]\s+|\s*[,|]\s*|\s+автор\s*:?\s*/iu
  const name = /^[А-ЯЁA-Z][\p{L}’'.-]*(?:\s+(?:(?:де|фон|ван)\s+)?[А-ЯЁA-Z][\p{L}’'.-]*){1,3}$/u

  function books(body) {
    // Без внешнего справочника разбираем только явно указанные пары.
    const pairs = []
    const lines = body.replace(/[,，]\s*(?=[«"“])/g,'\n').split(/[\n;]+/)
    for (let line of lines) {
      line = line.trim().replace(/^(?:📚|📖|\d+[.)])\s*/u,'')
        .replace(/^(?:книга|книги|читаю|советую|рекомендую|название)\s*:?\s*/iu,'')
        .replace(/[.!]+$/,'').trim()
      if (!line || /^[^«“\x22]+:$/u.test(line)) continue
      const quoted = line.match(/[«“"]([^»”"]+)[»”"]/u)
      let title, author
      if (quoted) {
        title = quoted[1].trim()
        const before = line.slice(0,quoted.index).replace(/[\s,|—–:-]+$/,'')
        const after = line.slice(quoted.index+quoted[0].length).replace(/^[\s,|—–:-]+/,'').replace(/^автор\s*:?\s*/iu,'')
        if (/[«“"]/.test(before) || /[«“"]/.test(after)) return ''
        author = after || before
      } else {
        const parts = line.split(gap)
        if (parts.length !== 2) return ''
        ;[title,author] = parts
        if (name.test(author) && name.test(title)) return ''
        if (!name.test(author) && name.test(title)) [author,title] = [title,author]
      }
      if (!name.test(author) || !/[\p{L}\d]/u.test(title) || title.length > 120) return ''
      pairs.push(title+' — '+author)
    }
    return [...new Set(pairs)].join(' · ')
  }

  return function classifyCaption(text) {
    const source = typeof text === 'string' ? text.slice(0,8000).normalize('NFC')
      .replace(/https?:\/\/\S+|@[\p{L}\d_.]+/giu,' ').replace(/\r/g,'') : ''
    const body = source.replace(tags,' ').replace(/[^\S\n]+/g,' ').trim()
    const clean = body.replace(/\s+/g,' ')
    const short = clean.length > 96 ? clean.slice(0,93).replace(/\s+\S*$/,'')+'…' : clean
    const words = source.replace(/[«“"][^»”"]*[»”"]/gu,' ').replace(/#техника(?![\p{L}\d_])/giu,' гаджеты ').toLowerCase().replace(/ё/g,'е').match(/[\p{L}\d]+/gu) || []
    const hardware=words.some(w=>['keyboard','magnetickeyboard','customkeyboard','laptop','ноутбук'].includes(w))
    const matches = rules.flatMap((rule,i)=>words.some(w=>rule.test(w) && !(i===11 && hardware && w==="gaming")) ? [i] : [])
    const unresolved = {folder:-1,title:matches.includes(0) ? '' : short}
    if(!clean && matches.length===1 && [1,11].includes(matches[0]) && words.some(w=>['keyboard','magnetickeyboard','customkeyboard','rustgame','oxidegame'].includes(w)))return {folder:matches[0],title:source.trim().slice(0,96)}
    if (!/[\p{L}\d]/u.test(clean) || matches.length > 1) return unresolved
    if (matches[0] === 0) {
      const title = books(body)
      return title ? {folder:0,title} : {folder:-1,title:''}
    }
    return matches.length ? {folder:matches[0],title:short} : unresolved
  }
})()
