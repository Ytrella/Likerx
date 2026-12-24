import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
const classify=runInNewContext(readFileSync(new URL('../public/classify.js',import.meta.url),'utf8')+'\nclassifyCaption')
test('Порядок папок',()=>{
  const texts=['Книга «Дюна» — Фрэнк Герберт','Мои наушники','Духи Dior','Тренировка рук','Mazda 6','Куртки на зиму','Саморазвитие','Аниме сезона','Рецепт пирога','Инвестиции','Уход за кожей','CS2','Бразильский фонк']
  texts.forEach((s,i)=>assert.equal(classify(s).folder,i,s))
})
test('Никаких выдуманных авторов',()=>{
  for (const s of ['Книга «Дюна»','Мои любимые книги #booktok','Книга 1984','Книги «Дюна» — Фрэнк Герберт; «1984»']) {
    assert.equal(classify(s).folder,-1)
    assert.equal(classify(s).title,'')
  }
})
test('Список книг',()=>{
  const c=classify('Книги:\n1. «1984» — Джордж Оруэлл\n2. Фрэнк Герберт — «Дюна» #booktok')
  assert.equal(c.folder,0)
  assert.equal(c.title,'1984 — Джордж Оруэлл · Дюна — Фрэнк Герберт')
  assert.equal(classify('Атомные привычки — Джеймс Клир #книги').title,'Атомные привычки — Джеймс Клир')
})
test('Неоднозначные и пустые подписи',()=>{
  for(const s of ['Наушники для тренировок','CS2 #музыка','Обзор','https://example.com/bmw','@mazda','#спорт',null,{},'']) assert.equal(classify(s).folder,-1)
})
test('Краткость и очистка',()=>{
  assert.equal(classify('  Обзор  #техника @xyz https://example.com').title,'Обзор')
  assert.ok(classify('Тренировка '+'рук '.repeat(60)).title.length<=96)
})
test('Не угадываем назначение по форме подписи',()=>{
  assert.equal(classify('«Песня» — Иван Иванов').folder,-1)
  assert.equal(classify('«Затмение» — Иван Иванов').folder,-1)
  assert.equal(classify('Техника подтягиваний').folder,3)
  assert.equal(classify('«Дюна» — Фрэнк Герберт #книги #саморазвитие').title,'')
  assert.equal(classify('https://tiktok.com/x #книги').folder,-1)
})
