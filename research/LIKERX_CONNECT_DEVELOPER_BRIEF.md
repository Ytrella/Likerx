# ТЗ: проверить источник Likerx Connect, не переписывать приложение

24.12.2026 · P0 · Базовая версия Likerx v10 не менялась. Полное исследование — `LIKERX_CONNECT_DEEP_RESEARCH.md`. Не считать существующий локальный импорт/собственный плеер автоматическим доступом TikTok.

## Вывод и выбор

**Новая наиболее перспективная не-DPA гипотеза:** Android-приложение с локальным видимым WebView, при необходимости GeckoView со встроенным WebExtension. Без ПК и передачи web cookies. Доказательство отдельных компонентов:

- [LikeDrop](https://play.google.com/store/apps/details?id=com.unlike.likeremove) заявляет сканирование лайков/избранного и CSV; [политика](https://cheryl1511.github.io/likedrop_privacy.html) упоминает локальный WebView. [WipeTok](https://play.google.com/store/apps/details?id=com.appnox.wipetok) заявляет такой же scan-first, [политика](https://wipetok.com/android/privacy) подтверждает сессию в WebView, обновление 24.12.2026 исправляет сбой сканирования. Они не доказывают разрешение, полноту либо постоянный фон.
- [Firefox Android tiktok-to-ytdlp](https://addons.mozilla.org/en-US/firefox/addon/tiktok-to-ytdlp/) — реально опубликованное расширение, [MIT исходник](https://github.com/Dinoosauro/tiktok-to-ytdlp/tree/1f3e7389b6c1a50cd223d5dadae5fdd89506d7b1). [GeckoView native messaging](https://mozilla.github.io/geckoview/consumer/docs/web-extensions) — официальный мост к Kotlin. Не переносить механизм сбора без прав платформы.
- [Socials Organizer](https://socialsorganizer.com/support/connect-your-accounts) получает TikTok favourites/collections через desktop extension, но требует ПК и Sync, использует платформенный player. [LikeVault, GPL-3.0](https://github.com/netCrunch/LikeVault/blob/2c99d6770be5a8638951969bdfd726b8b8129c70/extension/lib/db-core.js#L103-L143) хранит один savedType; исполнение mergeRecord доказало утрату like при поступлении favorite. Делать независимые memberships.
- CRX myfaveTT 1.13.13 содержит локальный файловый контур, а также внешние iframe; TikTap 1.0.4 передаёт IDs/URL во внешний сервис. Не использовать их как доверенные локальные API. TT Saver исходник не получен, HTTP 204.

**Gate 0:** сначала установить разрешённый TikTok способ для региона аккаунта и конкретного scope. [Developer Terms](https://t.tiktok.com/legal/page/global/tik-tok-developer-terms-of-service/en) ограничивают автоматическое взаимодействие документированным разрешённым способом. Локальный WebView сам по себе ничего не разрешает; не использовать частные API, подмену, скрипты обхода, извлечение cookies, APK реверс TikTok, DRM/CAPTCHA. При невозможности согласовать способ — STOP, подтверждённого полностью автоматического решения нет. Запуск live-теста только при правомерности, согласии и отдельном тестовом профиле.

## 1. Минимальная проверка разрешённого browser-source (не выпуск)

Kotlin, AndroidX WebKit или GeckoView, Room/SQLite, coroutines, WorkManager, Media3. Видимый вход на самой платформе, движок хранит собственную сессию; не читать пароль, не передавать cookies, не извлекать cookies из другого браузера. Origin-checked bridge только для данных разрешённого источника. WorkManager не может гарантировать, что WebView с закрытым приложением читает TikTok: фон проверять отдельно; для источника GUI допустим запуск пользователем, честно отмеченный как ограничение.

Модель: `Post(postId TEXT, canonicalUrl, metadata, availability)`, `Membership(account, postId, like|favorite, savedAt?, discoveredAt)`, `Collection` + `CollectionItem`, `SyncRun(cursor?, status, lastGoodRun, nextAllowedAt)` и `MediaGrant` отдельно. Не перезаписывать ручные категории и заметки.

Первый проход: `provider.approvedPage(cursor)` (только подтверждённый способ), атомарный upsert страницы + checkpoint; вывод счётчиков и `complete/partial/paused`. Остановка при 429/2005, 403, CAPTCHA, отсутствии согласия, недостоверном завершении или повторном курсоре. `hasMore=false` при несовпадающем количестве = partial. Не считать пустой HTTP 200 успехом.

Инкремент: watermark только по последнему полному/успешному проходу. Прерванный проход сохраняет записи, но не двигает watermark. Ранний stop на известном ID только при документированной сортировке; переставляемые коллекции требуют полной сверки. Исчезновение записи не равно удалению. См. [Linkosh sync semantics](https://github.com/sabyasachi/linkosh/blob/4c6c9d188a42a90811973e92e8e1ad96cc757e19/docs/sync-and-refresh.md).

**Acceptance:** 10 реальных разрешённых ID, отдельно like/favorite. Добавить один лайк/избранное; повтор, прерывание, закрытие, восстановление; нет дубликатов, ручное поле сохранено. Приложение не требует повторного входа при действующей сессии. Если не выполнено — указать конкретный blocker. Без доказательства стабильности 10 ID не масштабировать. Не повторять тест 100 embed.

## 2. Официальная альтернатива

[Data Portability API](https://developers.tiktok.com/products/data-portability-api/) — ЕЭЗ/UK, отдельное одобрение приложения/scopes, **sandbox не поддерживает** ([docs](https://developers.tiktok.com/docs/en/add-a-sandbox)). В [Data Types](https://developers.tiktok.com/docs/en/data-portability-data-types) Like List + Favourite Videos есть в **All Data**, не Activity; нужна `portability.all.ongoing` с явным согласием на широкий scope, минимизацией обработки. Это не подтверждает коллекции или оригиналы понравившихся публикаций. [WhoLiked, референс OAuth/request lifecycle](https://github.com/khalyl-b/WhoLiked_game/blob/0dd81a5a58508f81e493853b54b142a274acd06e/docs/TIKTOK_DATA_FLOW.md) сам ждёт согласования.

Flow: Login Kit PKCE/state → собственный одобренный backend обменивает code, хранит зашифрованные официальные токены (не пароли/web cookies), атомарно rotatе refresh token → Add all_data/json → persist точный request ID (int64) → Check/webhook → Download streaming ZIP, готовый 4 дня → обрабатывать только Like/Favourite, не хранить прочее. Ongoing возвращает полный снимок, diff локально; продление согласия требуется. При запрете даже официальных OAuth-токенов на собственном backend не применять этот вариант. После approval повтор с одним новым лайком, без ручного ZIP.

## 3. Медиа — отдельный критерий go/no-go

[Save video permissions](https://support.tiktok.com/en/using-tiktok/exploring-videos/video-downloads), [Media3](https://developer.android.com/media/implement/playback-app), SAF. На 3–5 предоставленных владельцем разрешённых файлах: `content://` + start/≥2с/seek/перезапуск/revoke. Не извлекать скрытые CDN URL или защищённое аудио/видео; нет гранта — оставить link-only. Истёкшая ссылка обновляется документированным способом только с правом. Не считать плеер доказательством доступности файла.

**До gate**: только research, не редизайн, не APK большого проекта, не покупка сервера, не изменение v10. Если разрешённый automated-source не подтверждён, резерв — официальный экспорт + локальная автоматическая обработка. Пользователь всё ещё запрашивает и скачивает файл, поэтому это НЕ Connect по ТЗ. Для следующего решения нужен один фактически разрешённый и проверенный источник, отчёт count/coverage/elapsed/actual spend/cause of partial run, а не новый демонстрационный интерфейс.
