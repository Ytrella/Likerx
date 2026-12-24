async function profileBox(result){
 dlg.innerHTML='<section><b>Профиль TikTok</b><button aria-label="Закрыть" onclick="dlg.close()">×</button></section><p id="status">Проверяю подключение…</p><p><small>Вход подтверждает профиль. Лайки добавляются через «Импорт». Для гостя и каждого профиля на этом устройстве хранится отдельная библиотека.</small></p>'
 dlg.showModal()
 const msg=dlg.querySelector('#status')
 try{
 const {name,ready}=await (await fetch('/auth/status')).json()
 if(!msg.isConnected)return
 msg.textContent=name?'Выполнен вход · '+name:ready?'Подключи профиль через официальный сайт TikTok.':'Вход пока недоступен. Для Likerx ещё не настроены ключи TikTok Login Kit.'
 if(result==='cancel'||result==='error')msg.textContent=result==='cancel'?'Вход отменён или запрос устарел.':'Не удалось подтвердить профиль. Попробуй ещё раз.'
 if(name)dlg.insertAdjacentHTML('beforeend','<form method="post" action="/auth/logout"><button>Выйти из профиля</button></form>')
 else if(ready)dlg.insertAdjacentHTML('beforeend','<button onclick="location.assign(\'/auth/tiktok\')">Войти через TikTok</button>')
 }catch{msg.textContent='Не удалось проверить подключение.'}
}
const resultCode=new URLSearchParams(location.search).get('login')
if(resultCode){history.replaceState(null,'','/');profileBox(resultCode)}
