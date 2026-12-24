// Жанр уточняет раздел «Книги» и не меняет папку ролика.
const bookGenres = Object.freeze([
  'Антиутопия', 'Бизнес', 'Биография', 'Детектив', 'Драма', 'История',
  'Классика', 'Комиксы', 'Манга', 'Мистика', 'Научпоп', 'Нон-фикшн',
  'Поэзия', 'Приключения', 'Психология', 'Романтика', 'Саморазвитие',
  'Триллер', 'Ужасы', 'Фантастика', 'Философия', 'Фэнтези', 'Юмор'
])

const suggestGenre = (() => {
  const hints = new Map([
    ['антиутопии','Антиутопия'], ['детективы','Детектив'], ['триллеры','Триллер'],
    ['хоррор','Ужасы'], ['хорроры','Ужасы'], ['фентези','Фэнтези'],
    ['научнаяфантастика','Фантастика'], ['нонфикшн','Нон-фикшн'],
    ['фантастика','Фантастика'], ['fantasy','Фэнтези'], ['horror','Ужасы'],
    ['детективный','Детектив'], ['биографии','Биография']
  ])
  for (const genre of bookGenres) hints.set(genre.toLowerCase(), genre)
  return function suggestGenre(text) {
    if (typeof text !== 'string' || !text.trim()) return ''
    const plain = text.slice(0,8000).normalize('NFC').toLowerCase()
      .replace(/https?:\/\/\S+|@[\p{L}\d_.]+/gu,' ')
      .replace(/_/g,'').replace(/нон[\s-]+фикшн/g,'нонфикшн')
      .replace(/[^\p{L}\d]+/gu,' ').trim()
    const words = new Set(plain.split(' '))
    const found = new Set()
    for (const word of words) if (hints.has(word)) found.add(hints.get(word))
    // Число может быть годом, а «Дюна» — частью другой фразы.
    if (plain === '1984' || (words.has('1984') && words.has('оруэлл'))) found.add('Антиутопия')
    if (plain === 'дюна' || (words.has('дюна') && words.has('герберт'))) found.add('Фантастика')
    if ((' '+plain+' ').includes(' атомные привычки ')) found.add('Саморазвитие')
    return found.size === 1 ? found.values().next().value : ''
  }
})()

function genreList(records = []) {
  const unique = new Map(bookGenres.map(g=>[g.toLowerCase(),g]))
  for (const row of records) {
    if (typeof row?.genre !== 'string') continue
    const name = row.genre.normalize('NFC').trim().replace(/\s+/gu,' ')
    const key = name.toLowerCase()
    if (name && !unique.has(key)) unique.set(key,name)
  }
  return [...unique.values()].sort((a,b)=>a.localeCompare(b,'ru'))
}
