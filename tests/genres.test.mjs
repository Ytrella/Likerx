import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
const {bookGenres,genreList,suggestGenre}=runInNewContext(
  readFileSync(new URL('../public/genres.js',import.meta.url),'utf8')+
  '\n;({bookGenres,genreList,suggestGenre})'
)
test('Жанр по названию и автору примеров',()=>{
  assert.equal(suggestGenre('«1984» — Джордж Оруэлл'),'Антиутопия')
  assert.equal(suggestGenre('Дюна — Фрэнк Герберт'),'Фантастика')
  assert.equal(suggestGenre('Атомные привычки — Джеймс Клир'),'Саморазвитие')
  assert.equal(suggestGenre('Фрэнк Герберт — «Дюна» #фантастика'),'Фантастика')
  assert.equal(suggestGenre('Вся серия #фэнтези'),'Фэнтези')
  assert.equal(suggestGenre('Подборка #научная_фантастика'),'Фантастика')
  for(const name of bookGenres) assert.equal(suggestGenre(name),name)
})
test('Смешанный жанр, год и неизвестный жанр остаются без подсказки',()=>{
  for(const item of ['#детектив #фэнтези','1984 — Джордж Оруэлл · Дюна — Фрэнк Герберт',
    'в 1984 году', 'песчаная дюна', 'https://example.com/детектив', '@фэнтези', 'книги', '', null]) {
    assert.equal(suggestGenre(item),'',String(item))
  }
})
test('Пользовательские жанры без дублей и лишних пробелов',()=>{
  const list=Array.from(genreList([{genre:'  фэнтези '},{genre:'Космическая   опера'},
    {genre:'космическая опера'}, {}, {genre:' '}, null,{genre:2}]))
  assert.equal(list.length,bookGenres.length+1)
  assert.ok(list.includes('Космическая опера'))
  assert.ok(list.includes('Фэнтези'))
  assert.deepEqual(list,[...list].sort((a,b)=>a.localeCompare(b,'ru')))
  assert.equal(genreList().length,bookGenres.length)
})
