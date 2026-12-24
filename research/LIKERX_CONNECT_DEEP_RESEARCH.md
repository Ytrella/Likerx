# Likerx Connect: техническое расследование и ТЗ на проверку механизма

**Дата:** 24 декабря 2026. **Назначение:** передача ИИ-разработчику, не реализация приложения. В этой итерации исходники Likerx, сайт, v10 и пользовательская библиотека не изменялись. Не создавались новые адаптеры, не скачивались ролики TikTok, не запускались массовые запросы, сторонние расширения или приложения не авторизовывались. Исследован исходный код внешних проектов и опубликованные пакеты расширений; выполнена изолированная проверка одного реального алгоритма. Затраты на API/серверы: 0 ₽. Субагенты недоступны в текущем сеансе; независимая агентская проверка не проводилась.

## 0. Решение для команды

**Подтверждённого решения, одновременно обеспечивающего все требования Артёма, не найдено. Это не доказательство технической невозможности.** Доступ, право автоматизировать, право получить файл и способность его проиграть — четыре разные проверки.

Главные новые находки, которых не было в предыдущем отчёте:

1. На Android уже существуют LikeDrop и WipeTok, публично описывающие сканирование личных лайков и избранного через WebView с локальной сессией. LikeDrop заявляет CSV-экспорт. Это значительно усиливает гипотезу об Android-коннекторе без ПК, но не доказывает действующий API, полноту, безнадзорную работу или разрешение TikTok. Не устанавливать их на основной аккаунт только ради исследования.
2. Firefox официально распространяет Android-совместимое MIT-расширение **tiktok-to-ytdlp**. Его исходник подтверждает механизм чтения списка из открытой страницы, а не необходимость настольной системы. Mozilla также предоставляет **GeckoView со встроенным WebExtension и native messaging**, что позволяет создать одно Android-приложение, а не заставлять пользователя отдельно устанавливать расширение и вручную передавать JSON. Это наиболее интересный второй вариант для POC, если TikTok допускает такой способ.
3. Получены реальные CRX-пакеты myfaveTT 1.13.13 и TikTap 1.0.4 непосредственно из службы обновлений Chrome. Первый реально содержит механизм работы с браузерной сессией, пагинацией и локальными файлами, но также содержит внешние iframe и механизм обмена сообщениями. Второй **передаёт идентификаторы публикаций и URL на сторонний сервер** для метаданных/разбора и использует учёт квот. TikTap не является полностью локальной архитектурой, несмотря на локальный файл результата.
4. В исходнике LikeVault доказана потеря принадлежности к двум спискам: при одном ID `favorite` имеет приоритет над `like`. Проверено исполнением его чистой функции с обоими порядками. Схему нельзя копировать как модель полной библиотеки.
5. В актуальной документации DPA, обновлённой 16.12.2026, **Like List и Favourite Videos перечислены в Full Archive, а не в отдельной категории Activity**. Для автоматических лайков нужен подтверждённый `portability.all.ongoing`, не `portability.activity.ongoing`. Существующий проект WhoLiked независимо пришёл к такому же выводу. Архив содержит чувствительные посторонние данные, поэтому это серьёзное требование к согласованию и минимизации обработки.
6. Найден почти точный аналог продукта **Socials Organizer**: Chrome-коннектор переносит избранное и коллекции TikTok, первоначально проходит список, для последующих обновлений останавливается на уже известных элементах, показывает всё на телефоне. Но для TikTok его пользователю нужно запускать Sync на компьютере, а просмотр использует плеер платформы. Это не доказательство автоматического мобильного импорта лайков и оригиналов.

**Рекомендация:** для исследования «без ожидания DPA» первым проверять **локальный видимый Android WebView** с разрешённым TikTok механизмом, вторая реализация того же контракта — **GeckoView + встроенное расширение**. Не тратить время на отдельный desktop-клиент, если Android может пройти тот же gate. Для промышленной фоновой синхронизации, если регион и условия позволяют, наиболее устойчивым документированным источником остаётся Data Portability API. Разрешённость браузерного сбора должна быть установлена *до* запроса к реальному аккаунту, а не после удачного теста. Пока она отсутствует, реально работающий безопасный резерв — официальный ручной экспорт с максимально автоматической обработкой на устройстве. Он не выполняет запрет ручного получения архива и потому не называется основным Connect.

## 1. Шкала доказательств

- **Подтверждён:** официальное описание возможности либо исполненный изолированный эксперимент в заявленных условиях; не обязательно проверен с личным аккаунтом. У каждого результата уточняется граница.
- **Частично подтверждён:** исходник, официальный магазин, политика автора или работающий компонент есть, но E2E, разрешение, регион, полнота либо фоновая работа не доказаны.
- **Гипотеза:** технически правдоподобное сочетание компонентов, не испытано именно для TikTok.
- **Неработоспособен для требований:** соответствующее ограничение архитектуры доказано; не означает, что все варианты в мире невозможны.

## 2. Углублённый аудит прямых аналогов

### A. myfaveTT — частично подтверждён (desktop)

[Официальный магазин](https://chromewebstore.google.com/detail/myfavett-download-all-tik/gmajiifkcmjkehmngbopoobeplhoegad), [сайт](https://myfavett.com/), [отчёт автора о двух годах поддержки](https://www.reddit.com/r/DataHoarder/comments/18hp3io/). Статически разобран опубликованный CRX 1.13.13, 67 415 байт, SHA-256 `102ee88a815eb1dbddbde9bbb03a4154cfa64c1a0580715fdca2b6c718f501e1`. Это распространяемый скомпилированный JavaScript, не лицензия на исходный код. Не устанавливался.

- `manifest.json`: MV3, `webRequest`, ограничение хоста TikTok, content script `c.js`, background `b.js`. В `s.js` видно вызовы File System Access (`showDirectoryPicker`, `getDirectoryHandle`, `getFileHandle`), IndexedDB, обработку курсоров и признака продолжения списка, обработчик Retry-After и ошибки 429. Это подтверждает локальный файловый контур, а не только рекламное обещание.
- `r.js` содержит два удалённых iframe `ui.myfavett.com` и `resync.myfavett.com` и relay сообщений; `b.js` открывает UI сайта при установке. Поэтому проверка «полностью офлайн, никаких внешних обращений» не пройдена. Из статического наличия этих хостов нельзя делать вывод об утечке cookies: содержимое и runtime-трафик удалённых iframe не исследованы и не установлено, какие данные передаются.
- Пользователь входит на сайт TikTok в Chrome, выбирает каталог. Автор заявляет загрузку Likes, Favorites и Following, повторную синхронизацию и отметку исчезнувших публикаций. Скрипт имеет структуру для сохранения результатов и обработки курсоров, но из минифицированного кода не выводим гарантию полноты, автозапуск при закрытом Chrome, возможность Android, точное представление коллекций или разрешение скачивать конкретный файл.
- MP4 и архив HTML подтверждаются документацией и историей проекта; реальные медиа не получали. Файловая папка — хорошая независимая граница между сбором и плеером. Нельзя переносить закрытый код или полагаться на внешние iframe для Likerx; только независимо реализованный интерфейс совместимости при разрешении.

### B. TT Saver — частично подтверждён (документы, не исходник)

[Chrome Web Store](https://chromewebstore.google.com/detail/tt-saver/iajhokjfmedanbmnojibmjljajpncfll). По описанию разработчика: локальная папка, MP4/слайдшоу, режим Only new, запись уже удалённых постов, локальная библиотека и совместимость с папками/myfaveTT. Две попытки получить опубликованный пакет через службу обновлений Chrome не дали тела, последняя HTTP 204/0 байт. Поэтому разрешения manifest, технология хранения, точный курсор, дедуп, срок ссылок, фон, серверные обращения и лицензия **не проверены**. Обещание «без серверов» не выдавать за сетевой аудит. Не искать неофициальные APK/CRX-зеркала и не давать расширению пароль.

### C. TikTap — частично подтверждён (не локальный источник)

[Chrome Web Store](https://chromewebstore.google.com/detail/tiktap-video-backup-expor/dkjlendekclhpigabncepbcafpdoakil). CRX 1.0.4, 81 579 байт, SHA-256 `3bdf1401df51b181694791feb37cee295a2afd5f82f11eb98b1ef5f280a06545`.

- `manifest.json`: MV3, downloads/storage, хосты TikTok и внешние `api-ext.tiktap.app`, `tiktap-ext-api.huangyunbin900.workers.dev`; `page-bridge.js` в контексте страницы; `content.js`, `bulk.js`, `export.js`, `downloader.js`, `track.js`; `background.js`.
- `page-bridge.js`, строки 10–89, связывает видимые элементы и модель данных страницы; `bulk.js` 46–180 сохраняет состояние/собирает элементы. Это объясняет пакетную обработку без собственного открытого API пользователя; внутренняя техника страницы не является разрешённым API TikTok.
- `export.js` 480–482 отправляет UID расширения и список ID постов во внешний сервис метаданных. `downloader.js` 121–123 отправляет UID, URL публикации и режим обработки во внешний сервис. `track.js` и `background.js` имеют передачу событий; в `bulk.js` существуют проверка квоты, paywall, retry. Файлы с результатом сохраняются локально, но обработка не полностью локальная. Не утверждаем, что в этих запросах обнаружена передача пароля или cookies: такого факта не установлено. Даже если сторонний сервер не получает сессию, передача истории сохранений нежелательна без явного согласия владельца.
- Частично подтверждена реализация пакетной логики. Не проверены правомерность получения файлов, полнота, качество, восстановление на Android. Для Likerx не брать серверный механизм; экономику внешнего сервиса не переносить без договора.

### D. LikeVault — частично подтверждён, с воспроизводимым дефектом

[Repo, GPL-3.0](https://github.com/netCrunch/LikeVault), исследован commit `2c99d6770be5a8638951969bdfd726b8b8129c70` (07.05.2026).

| Файл с закреплённым коммитом | Что установлено |
|---|---|
| [manifest.base.json](https://github.com/netCrunch/LikeVault/blob/2c99d6770be5a8638951969bdfd726b8b8129c70/extension/manifest.base.json) | local extension, разрешения storage/tabs/scripting/alarms, ограничение TikTok |
| [content_script.js, 404–505](https://github.com/netCrunch/LikeVault/blob/2c99d6770be5a8638951969bdfd726b8b8129c70/extension/content_script.js#L404-L505) | читает видимые записи, повторяет сбор до плато новых элементов; технический признак плато, не доказательство конца списка |
| [service_worker.js, 398–455](https://github.com/netCrunch/LikeVault/blob/2c99d6770be5a8638951969bdfd726b8b8129c70/extension/service_worker.js#L398-L455) и [463–490](https://github.com/netCrunch/LikeVault/blob/2c99d6770be5a8638951969bdfd726b8b8129c70/extension/service_worker.js#L463-L490) | перенос состояния job в локальное хранилище, попытка найти прежнюю вкладку, ошибка при потере доступа или прогресса. Закрытие вкладки/браузера ≠ гарантированное продолжение |
| [lib/db-core.js, 30–40](https://github.com/netCrunch/LikeVault/blob/2c99d6770be5a8638951969bdfd726b8b8129c70/extension/lib/db-core.js#L30-L40), [103–143](https://github.com/netCrunch/LikeVault/blob/2c99d6770be5a8638951969bdfd726b8b8129c70/extension/lib/db-core.js#L103-L143) | ключ videoId, один savedType, favorite побеждает like |
| [lib/shared-core.js, 129–150](https://github.com/netCrunch/LikeVault/blob/2c99d6770be5a8638951969bdfd726b8b8129c70/extension/lib/shared-core.js#L129-L150), [service_worker.js, 977–1005](https://github.com/netCrunch/LikeVault/blob/2c99d6770be5a8638951969bdfd726b8b8129c70/extension/service_worker.js#L977-L1005) | нормализация карточки и формат JSON/CSV. `discoveredAt` — не дата лайка; нет структуры коллекций или разрешённого файла |

Сеанс остаётся в браузере. Источник объединяет информацию из интерфейса и уже загруженных ответов; файлы видео не сохраняет. GPL-3.0 требует соблюдения условий при использовании/распространении производной работы. Использовать только архитектурные выводы, не код краулинга. Плато, число элементов и сигналы сети нельзя считать стопроцентной полнотой. Полезная идея — отдельный job state и локальная база, но разделить идентичность публикации и принадлежность к списку.

## 3. Android и менее очевидные референсы

### E. tiktok-to-ytdlp — частично подтверждён, самая важная находка для Android

[AMO — доступен на Firefox для Android](https://addons.mozilla.org/en-US/firefox/addon/tiktok-to-ytdlp/), [GitHub, MIT](https://github.com/Dinoosauro/tiktok-to-ytdlp), commit `1f3e7389b6c1a50cd223d5dadae5fdd89506d7b1` (23.01.2026, v1.4.1). [Manifest](https://github.com/Dinoosauro/tiktok-to-ytdlp/blob/1f3e7389b6c1a50cd223d5dadae5fdd89506d7b1/extension/code/manifest.json): tiktok.com, storage, content script. [script.js 41–94](https://github.com/Dinoosauro/tiktok-to-ytdlp/blob/1f3e7389b6c1a50cd223d5dadae5fdd89506d7b1/script.js#L41-L94): управление загрузкой видимого списка по состоянию страницы; [script.js 102–170](https://github.com/Dinoosauro/tiktok-to-ytdlp/blob/1f3e7389b6c1a50cd223d5dadae5fdd89506d7b1/script.js#L102-L170): сбор уникальных ссылок из карточек. Результат TXT/JSON, не подтверждён механизм автоматической синхронизации после остановки приложения. Автор прямо предупреждает о рисках. Файлы медиа не нужны для доказательства этого этапа. Не запускался на TikTok, хотя поддержка устройства подтверждена в официальном магазине. Mozilla документирует [Firefox Android extensions](https://support.mozilla.org/en-US/kb/find-and-install-add-ons-firefox-android), а [Chrome Web Store](https://support.google.com/chrome_webstore/answer/1698338) исключает установку desktop-расширений в мобильном Chrome.

### F. LikeDrop, WipeTok, Favly и другие — частично подтверждены (описание продукта)

- **[LikeDrop Google Play](https://play.google.com/store/apps/details?id=com.unlike.likeremove)**, обновлён 12.06.2026: заявляет автоматически найденные лайки/избранное, меню фильтрации, количество и CSV. [Политика автора](https://cheryl1511.github.io/likedrop_privacy.html) прямо говорит о локальной сессии Android WebView; серверной передачи не обещает. Закрытый код; не подтверждены ни реальный экспорт, ни актуальная полнота, ни работа без запуска, ни права платформы. Это утилита удаления, поэтому тест на основном аккаунте несёт дополнительный риск; не использовать как подрядчика синхронизации автоматически.
- **[WipeTok Google Play](https://play.google.com/store/apps/details?id=com.appnox.wipetok)**, [политика Android от 12.10.2026](https://wipetok.com/android/privacy): прямо описывает видимый WebView и локальные cookies, предварительное сканирование, остановку и проверку выбранных действий. В записи обновления 24.12.2026 автор сообщает о исправлении сбоев сканирования сохранённых элементов. Это свидетельство существования WebView-подхода в актуальной разработке, одновременно сигнал нестабильности. Не доказаны непрерывный фон после смерти процесса, коллекции, экспорт, отсутствие всех сетевых обращений (в политике есть другие сервисы для аналитики/оплаты), право на автоматический сбор. Не запускать операции удаления.
- [Favly](https://play.google.com/store/apps/details?id=dev.easyaspie.favtok) хранит ссылки, папки, теги и описание; прямо не скачивает видео, последняя доступная запись обновления 2022. [TagPanda](https://play.google.com/store/apps/details?id=io.tagpanda.app) требует экспорт файлов платформы, [FeedSort](https://play.google.com/store/apps/details?id=com.feedsort.toksort) сортирует публикации профиля по просмотрам/лайкам, не личную карту лайков. [FixMyTok](https://play.google.com/store/apps/details?id=com.rafacst.fixmytok) заявляет сканирование аккаунта, но также внешнюю обработку и операции удаления; не подтверждает нужный read-only API. Эти примеры не превосходят LikeDrop/WipeTok по доказательству локального импорта.

### G. MyTikTokBackup (.NET desktop, WebView2) — частично подтверждён

[Repo](https://github.com/tmk907/MyTikTokBackup), `8c180699dce9d3f7c0930bc906297e8c37d528b5` (01.11.2026). В [TikTokBrowserPage.xaml.cs, 45–50](https://github.com/tmk907/MyTikTokBackup/blob/8c180699dce9d3f7c0930bc906297e8c37d528b5/MyTikTokBackup.Desktop/Views/TikTokBrowserPage.xaml.cs#L45-L50) используется WebView2 с событием получения ответов, [DownloadService.cs](https://github.com/tmk907/MyTikTokBackup/blob/8c180699dce9d3f7c0930bc906297e8c37d528b5/MyTikTokBackup.Core/Services/DownloadService.cs) — очередь скачивания и локальное хранение. Это конкретный исходник гибридной архитектуры. Не путать WebView2 Windows с Android WebView: Android `shouldInterceptRequest` позволяет предоставить собственный ответ, но не возвращает тело обычного ответа браузера. Прямое копирование интерфейса невозможно. Лицензия не найдена в дереве проверенного коммита, поэтому исходный код не переносить. Живую проверку не проводили.

### H. hyperlynkxx/tiktok-archive-x-collections — частично подтверждён, исключён как готовый способ

[Repo MIT](https://github.com/hyperlynkxx/tiktok-archive-x-collections), `a05c99bec1e1320e908181428dd38dd816291084` (23.10.2026). Исходник и README описывают извлечение коллекций из авторизованной web-страницы, манифест по ID/названию и элементы, отдельную программу для медиа. Автор сообщает, что интерфейс иногда завершает выдачу раньше: 77 из 236 и 240 из 410, а запросы вне страницы встречают защитные проверки. [extract.js, строки 73–85](https://github.com/hyperlynkxx/tiktok-archive-x-collections/blob/a05c99bec1e1320e908181428dd38dd816291084/extract.js#L73-L85) подтверждает попытку сверки множеств, не полноту результата. Механизм зависит от внутренних маршрутов/сессии и последующего переноса файлов; не воспроизводить способы обхода защит и не экспортировать cookies. Важный архитектурный вывод: коллекция — отдельная many-to-many связь, число элементов отличный контроль, `hasMore=false` недостаточен при противоречии видимому счётчику. Нельзя повторять запросы до бесконечности.

### I. Joyscroller (Rust) и Linkosh (TypeScript) — частично подтверждённые образцы состояния синхронизации

[Joyscroller](https://github.com/sergiotapia/joyscroller), `d03a28b237e191aaa4f746ec69c6d02dfa0ba4c6` (19.12.2026), нестандартная лицензия MITNC-1.0, не обычный MIT. `src/tiktok.rs` реализует получение лайков страницами и проверку курсора; проект зависит от существующих браузерных логинов и desktop-компонентов, в том числе доступа к браузерному хранилищу. Это противоречит требованию не вытаскивать сессии; нельзя переносить такой подход. [src/db/syncs.rs](https://github.com/sergiotapia/joyscroller/blob/d03a28b237e191aaa4f746ec69c6d02dfa0ba4c6/src/db/syncs.rs) отдельно ведёт состояние полного прохода. Не копировать код, не запускать downloader, не отправлять интересы в публичную соцсеть.

[Linkosh, LGPL-3.0](https://github.com/sabyasachi/linkosh), `4c6c9d188a42a90811973e92e8e1ad96cc757e19` (25.08.2026), для других соцсетей, **не TikTok**. [docs/sync-and-refresh.md](https://github.com/sabyasachi/linkosh/blob/4c6c9d188a42a90811973e92e8e1ad96cc757e19/docs/sync-and-refresh.md) и [src/core/sync.ts 117–122](https://github.com/sabyasachi/linkosh/blob/4c6c9d188a42a90811973e92e8e1ad96cc757e19/src/core/sync.ts#L117-L122), [248–262](https://github.com/sabyasachi/linkosh/blob/4c6c9d188a42a90811973e92e8e1ad96cc757e19/src/core/sync.ts#L248-L262) демонстрируют полезную логику: ранняя остановка только на записях предыдущей **успешной** синхронизации; частичный проход не обновляет watermark. Иначе при первом перерыве появится вечная дыра в архиве. Для переставляемых списков нужна полная сверка. Эта логика переносима независимо от платформы и разрешённого API.

### J. Архиваторы, Python, JS и действующий конкурент

- [JackB296/tiktok-favorites-archiver MIT](https://github.com/JackB296/tiktok-favorites-archiver), commit `e465ba929009ad92704c7ff66d3cd27dbfb224f3` (28.09.2026). Исходник [core/importer.py 16–29](https://github.com/JackB296/tiktok-favorites-archiver/blob/e465ba929009ad92704c7ff66d3cd27dbfb224f3/core/importer.py#L16-L29) подтверждает импорт файла, [core/sync.py 207–250](https://github.com/JackB296/tiktok-favorites-archiver/blob/e465ba929009ad92704c7ff66d3cd27dbfb224f3/core/sync.py#L207-L250) — очередь архивации уже известных записей и восстановление заданий. Мониторит публичных авторов, не пользовательскую приватную библиотеку. Использовать только идеи очереди и индекса, не загрузки/подмены звука.
- [Tiktok-dl](https://github.com/dhillrigo/Tiktok-dl), [FaveSave](https://github.com/joeycato/tiktok-favesave), [tiktok-bulk-downloader](https://github.com/scrooop/tiktok-bulk-downloader), [tiktok-collection-manager](https://github.com/ahhhdum/tiktok-collection-manager) — работа после официального архива или пользовательских файлов. Последний даже просит вручную сохранить HTML коллекций. Они автоматизируют обработку после ввода, не первичный доступ. [ArchiveBox](https://github.com/ArchiveBox/ArchiveBox) — аналог разделения источника URI, файлового хранилища, индекса и периодической обработки, не TikTok-авторизация. [Social Archiver](https://docs.social-archive.org/en/guide/browser-extension) поддерживает клип TikTok, но пакетный импорт документирован для других платформ. [UnplugMe](https://chromewebstore.google.com/detail/unplugme-%E2%80%94-download-insta/gmmigjclpkconkljpafdecolmhghmblp) также использует исходный официальный экспорт.
- [TikTok-Api Python](https://github.com/davidteather/TikTok-Api) предоставляет неофициальную функцию user.liked, однако публичность списка и текущая защита критичны. [Issue #1311](https://github.com/davidteather/TikTok-Api/issues/1311) показывает пустые HTTP 200 после изменений авторизации запросов, [#273](https://github.com/davidteather/TikTok-Api/issues/273) — историческую ошибку подсчёта, [#1193](https://github.com/davidteather/TikTok-Api/issues/1193) — нестабильность выдачи. TypeScript-реализации с анонимными сессиями явно не умеют приватные маршруты. Не использовать обход подписей, подмену трафика или неофициальные запросы. Kotlin-механизма, который легально читает приватную базу нативного TikTok, не найдено. Поиск в GitHub/GitLab и магазинах не исчерпывает все закрытые реализации.
- **[Socials Organizer: подключение](https://socialsorganizer.com/support/connect-your-accounts), [синхронизация](https://socialsorganizer.com/support/syncing), [политика данных](https://socialsorganizer.com/privacy), [мобильное приложение](https://socialsorganizer.com/support/install-the-app).** Desktop extension получает TikTok favourites и отношения коллекций; открывает вкладку при синхронизации, заканчивает на известных, повторяет полный проход если первый не завершён. Архив и классификация доступны как PWA на телефоне. Для TikTok требуются ПК и Sync; для Reddit/YouTube — официальные server-side интеграции. Сервис хранит метаданные и транскрипты, временно обрабатывает видео, не сохраняет оригинал для плеера; для воспроизведения используется платформенный плеер. Цена и права не проверялись, исходник не опубликован. Считать продукт конкурентом и подтверждением востребованности гибридного UX, но не подтверждением всех возможностей Likerx.

## 4. Документированные интеграции: конкретная схема, а не общий вывод

### A. DPA — подтверждён на уровне спецификации; частично подтверждён как решение Likerx

[Продукт](https://developers.tiktok.com/products/data-portability-api/), [Data Types](https://developers.tiktok.com/docs/en/data-portability-data-types), [Get Started](https://developers.tiktok.com/docs/en/data-portability-api-get-started), [Sandbox](https://developers.tiktok.com/docs/en/add-a-sandbox), [FAQ](https://developers.tiktok.com/docs/en/data-portability-api-faq).

- Доступ для пользователей ЕЭЗ/Великобритании; страна разработчика сама по себе не меняет регион пользователя. Регион конкретного аккаунта Артёма не установлен. Не использовать VPN/подмену региона ради доступа. Sandbox не поддерживает DPA, нужен Production Draft/Staging и одобрение Login Kit + соответствующих portability scopes; это не бесплатная песочница для live-теста.
- На 16.12.2026 таблица Activity показывает watch history, searches, shares, login/status и т. п.; список Like List и Favourite Videos расположен в All Data. Даты и ссылки есть; файлы лайкнутых публикаций, названия/состав пользовательских Collections и их разрешения **не документированы**. Число коллекций у собственных фото-постов — не то же, что папки избранного. Для опубликованных пользователем постов отдельный scope Posts and Profile документирует ссылку на MP4/JPG; это не разрешение на оригиналы чужих роликов.
- Нужно `portability.all.ongoing` после проверки прав и одобрения именно этой широкой области, с прозрачным согласованием обработки полного архива. Не просить `all` под видом «только лайки». Если TikTok предлагает более узкий новый scope, использовать его после подтверждения. Регулярные запросы возвращают **полный доступный снимок**, не delta. Новые лайки вычисляются локальной разницей множеств, никаких обязательных ручных ZIP действий. Это асинхронное обновление, не гарантированный live-event. Webhook [portability.download.ready/authorization.removed](https://developers.tiktok.com/docs/en/webhooks-events) сообщает о результате экспорта или отзыве, не о каждом лайке. По [DMA-отчёту ByteDance 2026, стр. 29](https://sf16-va.tiktokcdn.com/obj/eden-va2/zayvwlY_fjulyhwzuhy%5B/ljhwZthlaukjlkulzlp/2026%20DMA/Bytedance%20DMA%20Compliance%20Report%20Public%20Overview%202026.pdf#page=29) повторяющееся разрешение действует год, затем надо вновь запросить согласие. Нельзя обещать «один вход навсегда».
- [Login Kit Android v2](https://developers.tiktok.com/docs/en/login-kit-android-quickstart-v2), [обзор](https://developers.tiktok.com/docs/en/login-kit-overview), [token exchange](https://developers.tiktok.com/docs/en/oauth-get-a-user-access-token), [refresh](https://developers.tiktok.com/docs/en/oauth-refresh-a-user-access-token): SDK, OAuth, PKCE, проверка state/redirect URI. Code и verifier передаются только своему одобренному backend, обмен с TikTok выполняется серверно с client_secret; refresh token ротируется. В текущей версии документации access token указан как 2-часовой; использовать `expires_in`/`refresh_expires_in` из ответа и атомарную замену токена, не фиксировать срок. Пароль и web cookies не покидают TikTok. OAuth access/refresh — тоже чувствительные делегированные полномочия. Если владелец запрещает хранение даже этих официальных токенов на собственном backend, DPA в этой конфигурации не подходит; не встраивать client_secret в APK и не передавать стороннему брокеру.
- Пример реального исходника: [WhoLiked_game, 0dd81a5a58508f81e493853b54b142a274acd06e](https://github.com/khalyl-b/WhoLiked_game/blob/0dd81a5a58508f81e493853b54b142a274acd06e/README.md) использует `all.single` и не утверждает approval. [docs/TIKTOK_DATA_FLOW.md](https://github.com/khalyl-b/WhoLiked_game/blob/0dd81a5a58508f81e493853b54b142a274acd06e/docs/TIKTOK_DATA_FLOW.md), [src/server/tiktok/portability.ts 44–60](https://github.com/khalyl-b/WhoLiked_game/blob/0dd81a5a58508f81e493853b54b142a274acd06e/src/server/tiktok/portability.ts#L44-L60), [118–181](https://github.com/khalyl-b/WhoLiked_game/blob/0dd81a5a58508f81e493853b54b142a274acd06e/src/server/tiktok/portability.ts#L118-L181), [182–279](https://github.com/khalyl-b/WhoLiked_game/blob/0dd81a5a58508f81e493853b54b142a274acd06e/src/server/tiktok/portability.ts#L182-L279) показывают жизненный цикл запросов, ограничение размера архива, 64-битный request_id без округления, импорт. В [parser](https://github.com/khalyl-b/WhoLiked_game/blob/0dd81a5a58508f81e493853b54b142a274acd06e/src/features/social/tiktok-archive.ts) только Like List, избранное намеренно исключено. Лицензия не подтверждена, не копировать код. [TIKTOK_NEXT_STEPS.md](https://github.com/khalyl-b/WhoLiked_game/blob/0dd81a5a58508f81e493853b54b142a274acd06e/TIKTOK_NEXT_STEPS.md) требует держать реальный режим выключенным до одобрения.
- [Niimport Aalto](https://github.com/digitraceslab/niimport), MIT, `a19cb3e407aebc3e5013177ebfe5f61f819542f3` (16.12.2026): институциональная [политика](https://portability.cs.aalto.fi/privacy/) описывает официальный перенос, но [donations/models/tiktok_portability.py, 382–400](https://github.com/digitraceslab/niimport/blob/a19cb3e407aebc3e5013177ebfe5f61f819542f3/donations/models/tiktok_portability.py#L382-L400) в проверенной версии оставляет production-загрузку TODO; есть OAuth и обработка вручную предоставленных архивов. Не считать публичную политику подтверждением живой автоматической загрузки, не использовать академический сервис для коммерческого проекта. [Social SDK](https://social-sdk.dev/docs/platforms/tiktok) документирует обёртки TypeScript для Add/Check/Download; это библиотека, не продаёт разрешение TikTok. Готового одобренного поставщика, который законно отдаёт приватные likes/favorites/collections Likerx без своей регистрации и без передачи сессии, в поиске не подтверждено.

### B. Прочие официальные продукты — неработоспособны именно для личной библиотеки

[Display API](https://developers.tiktok.com/docs/en/display-api-get-started/) — профиль и публичные собственные публикации, не список сохранённых чужих публикаций. [Research API Query User Liked Videos](https://developers.tiktok.com/docs/en/research-api-specs-query-user-liked-videos) действительно имеет отдельный liked endpoint (важно!), но [Eligibility](https://developers.tiktok.com/products/research-api/) ограничивает его одобренными исследователями и некоммерческими задачами общественного интереса; [Codebook](https://developers.tiktok.com/docs/en/research-api-codebook) говорит о публичных аккаунтах и доступных данных взрослых. Не использовать исследовательскую регистрацию как лазейку. Share Kit / Content Posting API не считывают личную библиотеку. Accounts/Business API предназначены для утверждённых business use cases, не доказан доступ к лайкам/избранному; счётчик likes/favorites не список ID. TikTok Mini App silent login даёт идентификатор/ограниченный токен, не разрешение на личные данные. Официальный [ручной экспорт](https://support.tiktok.com/en/account-and-privacy/personalized-ads-and-data/requesting-your-data) остаётся резервом.

## 5. Архитектурный выбор и сравнение

| Вариант | Лайки/избранное | Коллекции | Оригиналы | Фон / ПК | Статус для Likerx |
|---|---|---|---|---|---|
| DPA all.ongoing, Login Kit | По официальной схеме даты/ссылки, требуется доступ | Не документированы | Для собственных Posts документированы, чужие понравившиеся нет | Backend может работать без телефона/ПК | Частично подтверждён, лучший устойчивый источник при одобрении и поддерживаемом регионе |
| Видимый Android WebView | LikeDrop/WipeTok показывают подход, не E2E у нас | Не проверены | Не доказаны разрешённые файлы | ПК не нужен; видимая сессия/продолжение, автоматический фон не доказан | Частично подтверждён технически, правовой gate |
| Android GeckoView+встроенный WebExtension | Android-совместимый референс, GeckoView native bridge официально есть | Гипотеза | Не доказаны | Встроенный браузер, без ПК; закрытый процесс требует восстановления | Гипотеза полноценного объединения, технически сильная альтернатива WebView |
| Firefox Android extension | Публично доступно расширение, выгрузка ссылок | Нет доказательств | Нет | Нужно открыть Firefox; E2E bridge к APK не доказан | Частично подтверждён, условный диагностический путь |
| Desktop Chrome + локальный companion + Android | Расширения подтверждают механизм и часть данных | Социальный Organizer заявляет, LikeVault нет | Ряд архиваторов заявляет, права не доказаны | ПК должен быть включён на время получения; отдельное безопасное pairing без переноса сессий | Частично подтверждён; резерв только при разрешении; предпочтение низкое из-за ПК |
| Локальная служба/WorkManager без источника | Ничего не получает сама | Нет | Нет | Может планировать доступный API/импорт | Неработоспособна как самостоятельный источник |
| Web automation/headless/частные API/перенос cookies | Технические примеры есть, устойчивость и дозволенность не установлены | Есть частичные скрипты | Не доказаны | Опасные секреты и ограничения | Не использовать: нарушает ограничения поставленной задачи, не предлагать bypass |
| SAF/Share + экспорт из TikTok | Известный архив; инкремент локального чтения | Обычно нет в данном архиве | Только файлы, полученные пользователем с правами | Без ПК, после grant можно обрабатывать фоновые задачи | Подтверждённый резерв; требуется ручной запрос/скачивание, поэтому цель Connect не закрывает |

### Выбранная не-DPA архитектура для проверки: локальный браузерный источник + нативная база

```
Пользователь на телефоне
    │ видимый вход самой платформы (не форма Likerx, не копирование cookie)
    ▼
Android WebView [или GeckoView: встроенный WebExtension]
    │  Только разрешённый TikTok контракт чтения, согласованный scope
    │  Канал с проверкой origin; только нормализованные записи
    ▼
Local SourceAdapter ──→ SQLite / Room (posts, memberships, collections, jobs)
    │                   │
    │                   └── WorkManager: повтор разрешённых задач / индекс / восстановление
    ▼
MediaGrantResolver → только предоставленные разрешённые URI → Media3 Player
```

Почему не сразу GeckoView? Он даёт WebExtension/native messaging из коробки ([официальное руководство GeckoView](https://mozilla.github.io/geckoview/consumer/docs/web-extensions), [WebExtensionController](https://mozilla.github.io/geckoview/javadoc/mozilla-central/org/mozilla/geckoview/WebExtensionController.html)), но тяжелее по размеру APK и обновлению движка. Сначала минимальный видимый WebView без любых секретов и активных скрытых запросов; GeckoView выбрать, если разрешённый источник реально требует интерфейса расширения. Не путать Android GeckoView и Firefox Sync. У GeckoView собственный профиль, cookie из стороннего браузера не должен переноситься. Никакой accessibility-автоматизации, root, чтения `Android/data`, обхода CAPTCHA/DRM, скрытых browser flags.

**Gate 0, до реализации обращения к живому TikTok:** получить от платформы подтверждённый способ/разрешение на автоматизированное чтение личных списков в применимом регионе, включая условия/сроки, частоту, media rights. [Developer Terms](https://t.tiktok.com/legal/page/global/tik-tok-developer-terms-of-service/en), [условия США](https://t.tiktok.com/legal/page/us/terms-of-service/en) прямо ограничивают недокументированный автоматизированный сбор, причём региональные условия могут отличаться. Разрешение пользователя читать его данные не равно разрешению платформы использовать любой механизм автоматизации. Наличие расширений в магазине не доказывает согласование. Если разрешение отсутствует/маршрут требует обхода, остановить этот кандидат. Обращение в поддержку подготовить, но не отправлять без решения Артёма. Не использовать логин разработчика для входа в пользовательский аккаунт.

**Безопасность моста:** только разрешённые HTTPS-origin, строго типизированные сообщения, локальный allowlist полей, отзыв разрешения, блокировка посторонних фреймов и переходов; не использовать широкий `addJavascriptInterface` на произвольном контенте и не давать странице файловый/сетевой доступ за пределами выданного. [Android WebView native bridge security](https://developer.android.com/privacy-and-security/risks/insecure-webview-native-bridges), [origin-checked messaging](https://developer.android.com/develop/ui/views/layout/webapps/native-api-access-jsbridge). Запретить логирование содержимого сессии, PII из неожиданных полей, стороннюю телеметрию. [Android Sandbox](https://source.android.com/docs/security/app-sandbox) и [Android 11 storage](https://developer.android.com/about/versions/11/privacy/storage) исключают чтение хранилища установленного TikTok. Видимый браузерный вход — отдельная сессия. [WorkManager docs](https://developer.android.com/develop/background-work/background-tasks/persistent/getting-started/define-work) дают минимальный период 15 мин, выполнение неточное, система может откладывать. WorkManager *не* гарантирует запуск WebView/обход политики фона. Разрешённое чтение в видимой Activity, восстановление после закрытия при новом запуске без повторного ввода пароля *если сессия всё ещё действительна*. Пока не доказано — не обещать полностью безнадзорный сбор.

## 6. ТЗ: контракт источника, пагинация и целостность, без частных API

Это самостоятельное задание разработчику, не добавлять файлы в v10 до решения о внедрении. Сначала небольшой исследовательский POC в пустом профиле. Языки: Kotlin, coroutines/Flow, Jetpack Room/SQLite, WorkManager; AndroidX WebKit или GeckoView *только при подтверждённом источнике*; для документированных запросов OkHttp/нужный HTTP SDK; Media3; SAF. Desktop резерв: TypeScript WebExtensions + локальная база IndexedDB/SQLite, Native Messaging / явно авторизованный обмен данными с Android. Не использовать облачный relay с cookie. Если нужно парное устройство, обмен только нормализованными данными и правами на файл, аутентифицированный локальный канал, пользователь явно связывает устройства; телефон при этом не зависит от ПК для просмотра уже полученного, но новые данные не получит при выключенном ПК.

### 6.1. Модель хранения

- `Post(postId TEXT, canonicalUrl, caption?, author?, postedAt?, coverRef?, availability, firstSeen, lastSeen)`; ID 64-bit/decimal string, не JavaScript Number. Короткая ссылка — alias, не склеивать без подтверждения; URL не является разрешением видео.
- `Membership(accountId, postId, kind=LIKE|FAVORITE, sourceEventAt?, discoveredAt, activeState, lastSeenRun)` — отдельная уникальность `(accountId,postId,kind)`.
- `Collection(accountId, sourceCollectionId, sourceName, revision?)` и `CollectionItem(collectionId, postId)`. Если источник не отдаёт коллекции, статус `not_supported`, не имитировать категории AI как папки TikTok. Локальные категории/ручные поля/прогресс отдельны и не перезаписываются.
- `SyncRun(accountId, source, listKind, runId, mode, status, cursor?, lastGoodRun, nextAllowedAt, coverage, expectedCount?, consentRevision)`; атомарно сохранять страницу и её checkpoint. `MediaGrant` отдельная таблица: owner, grantSource, rightToUse, localUri, expiresAt?, rightsRevision, state. Не хранить cookies/пароли/подписи или сторонние bearer в модели. Не загружать всё подряд по одному факту лайка.

### 6.2. Псевдокод первого прохода (только разрешённый provider)

```
assert provider.isDocumentedOrExplicitlyApproved(account, requiredScopes)
assert ownerConsent.isActive and localAccountMatches
run = repository.resumeOrCreate(mode=FULL, scope=LIKE/FAVORITE/COLLECTION)
while run.notFinished():
    if cancel or not consent: markPaused(); stop
    page = provider.nextAuthorizedPage(run.cursor)  // интерфейс, НЕ частный endpoint
    if page.rateLimited: persistPause(page.retryAfter); stop
    if page.accessDenied or challenge or sessionExpired: persistStop(reason); stop
    if page.isEmptyButNotDefinitiveEnd or repeatedCursor: markPartial(); stop
    transaction:
        validate account, IDs, schema; merge posts + separate memberships
        save nextCursor and counts/provenance, preserve local edits
    if page.confirmedEnd:
        if expectedCount exists and mismatch: markPartial(); stop
        markCompleteOnlyForReturnedScope(); saveWatermark(run); stop
```

`nextAuthorizedPage` реализовать только после gate в терминах разрешённого интерфейса. Для DOM-based чтения нельзя считать плато/временное отсутствие карточек гарантированным концом; нет подтверждённого окончания — результат `partial/coverage unknown`. Не повторять запросы с изменённой сессией/сетевым адресом; отказ или CAPTCHA завершают проход. Не автоматически удалять несовпадения. При потере вкладки/процесса восстановить сохранённое состояние, если cursor валиден и документирован; иначе полный повтор безопасно с дедупом. Истечение сессии — `needs_login`, не попытка обхода.

### 6.3. Инкремент (для источника с подтверждённым newest-first порядком)

```
baseline = IDs from last truly complete run, per account + membership kind
if no completed run or list can reorder:
    schedule permitted complete reconciliation; no early stop
else:
    fetch permitted pages in normal order
    upsert each page atomically
    stop early only if documented ordering/stability permits and overlap is adequate
    after a *successful* run advance watermark
on interruption: keep pages, but not new successful watermark
periodic full reconciliation only if authorized, within allowed interval
```

Новые лайки не определять по `postedAt`, даты обнаружения и публикации не равны savedAt. Дедуп не скрывает лайк + избранное одного ID. Полная сверка отличает unliked, missing/not returned, private, deleted и unavailable; отсутствие в одном частичном снимке не основание объявить удалённым. Новые/недоступные не позволяют восстановить старые данные, не придумывать отсутствующее. Для коллекций с произвольным порядком ранний stop небезопасен. Предусмотреть немедленную паузу 429/2005, Retry-After, stop при 403/401 или CAPTCHA, неизвестный сбой записать как partial. Запросы только с согласованным интервалом, объемом и политикой повторов.

### 6.4. DPA: реализуемый документированный алгоритм, если получено одобрение `all.ongoing`

Это альтернативный source-adapter для официального экспорта: соответствующие endpoints [Add](https://developers.tiktok.com/docs/en/data-portability-api-add-data-request), [Check](https://developers.tiktok.com/docs/en/data-portability-api-check-status-of-data-request), [Download](https://developers.tiktok.com/docs/en/data-portability-api-download). Последовательность:

1. Владелец нажимает Connect, внешняя OAuth-авторизация TikTok через Login Kit, соглашается именно на полный ongoing архив; PKCE/state, redirect URI. Backend получает только authorization code + verifier, меняет на OAuth-токен. Зашифрованное хранилище с изоляцией профилей, token rotation под lock. Не передавать токены устройствам/сторонним службам и не помещать secret в APK. Сначала тестовый аккаунт, одобрение TikTok, лимит согласован.
2. При согласии запускается единственный job, сохраняется 64-битный request ID; не округлять в JS. Add с `category_selection_list=[all_data]` и JSON. Повтор при неопределённом исходе запрещён до сверки состояния; webhook дублируется, проверять подпись/свежесть, `request_id`, `client_key`, owner; polling как документированный резерв. Для запроса могут потребоваться секунды, часы или больше — не обещать немедленно.
3. Когда Check возвращает готовность, Download — поток ZIP; окно выдачи четыре дня. Не хранить все категории и исходный архив на постоянном диске. Ограничить compressed/uncompressed sizes, количество entries, глубину, ZIP traversal, исключить path traversal. Чтение только нужных разделов, закрытие/отмена остального. Никаких DM, IP history, платежей, адресов в логах, ИИ или БД Likerx. Удалить staging после импорта/ошибки. Не принимать архив частичного/непроверенного происхождения за полный снимок. Если scope `all` слишком широк для политики владельца, запросить у TikTok более узкий scope; не выдавать `activity` за likes.
4. JSON: независимо распознать `Likes and Favourites / Like List` и `Favourite Videos`, short links как alias; учитывать локализацию и различия схем. Разница membership rows с последним успешным снимком — новые/отсутствующие записи; отсутствующие помечать неподтверждёнными до валидации. Запрос каждого обновления возвращает полный снимок; не использовать cursor/дельту, которых в DPA нет.
5. Backend планирует обновление (начать редко, после согласования интервалов), Android получает только минимально необходимый результат в локальный Room. Работает без ПК и без открытого приложения; после отзыва токена прекращает запросы, revoke + удаление локальных/серверных данных согласно политике. Истекшее разрешение требует нового consent. Истёкший ZIP/ошибка — новый запрос только в пределах consent, не бесконечный retry.

```
resume job from persistent DB
if not valid approved grant: stop NEEDS_CONSENT
if no request_id: create one export (persist id; ambiguous => reconcile)
if pending: wait for trusted ready event or allowed status poll
if ready: stream bounded ZIP; keep ONLY allowed like/favorite entries
if valid complete snapshot: transaction diff memberships and commit checkpoint
else: record partial/expired; never mark complete
```

Коллекции и получение чужих оригиналов этим путём не обещать. Метаданные enrich только официально доступными и разрешёнными публичными превью, если есть право; не открывать все 2 475 ссылок без разрешения. DPA может давать caption в Watch History, но это не надёжное соответствие всей библиотеке и другой чувствительный источник; не использовать history сверх consent.

## 7. Разрешённое медиа: независимый Gate 2

[Справка TikTok о скачивании](https://support.tiktok.com/en/using-tiktok/exploring-videos/video-downloads), [Media3 Player](https://developer.android.com/media/implement/playback-app), [форматы](https://developer.android.com/media/media3/exoplayer/supported-formats), [DefaultDataSource](https://developer.android.com/reference/androidx/media3/datasource/DefaultDataSource), [SAF](https://developer.android.com/training/data-storage/shared/documents-files). Наличие лайка/превью/ссылки не является разрешением на копирование. Публикации автора могут содержать музыку с отдельными правами. Не извлекать скрытые CDN-ссылки, подписи, ключи, оригиналы без предоставления прав, не обходить ограничения загрузки; не восстанавливать отсутствующий звук.

```
resolve(postId):
    grant = localRightsRegistry.get(postId)
    if not grant.validForThisUser: return LINK_ONLY or UNAVAILABLE
    if grant.expired or revoked: return NEEDS_AUTHORIZED_REFRESH
    if grant.localContentUri accessible: return Media3 local media item
    if provider exposes authorized file for this exact post/right:
         use documented transfer into quota-limited staging; verify checksum/format
         commit file and grant; return Media3 item
    return LINK_ONLY
```

В Android POC использовать только 3–5 собственных/явно разрешённых локальных файлов, переданных владельцем. Media3 может играть файл `content://`, MP4/HLS/DASH в поддерживаемых форматах при законном источнике. Для ссылок сохранять срок только если официальный провайдер его сообщил; при истечении не вычислять новый URL, обращаться к разрешённому refresh, иначе остановка. Удалённый/приватный/недоступный пост — разные статусы, без ложного диагноза. Пользователь сам выбирает сохранение или удаление допустимой локальной копии в пределах прав. Тест фактического продвижения на ≥2 с + seek + перезапуск + отзыв доступа. Рабочий player не означает доступ к оригиналу TikTok. Для пользовательской библиотеки из 2 475 ID при среднем 5–20 МБ на файл гипотетическое хранение 12,4–49,5 ГБ (если все разрешены; фактический охват и размер неизвестны). Метаданные гораздо дешевле; не покупать хранилище до проверки.

## 8. Эксперименты и воспроизводимость: реальные наблюдения, не выдуманные live-тесты

| Проверка | Условия / результат | Граница |
|---|---|---|
| CRX-аудит | Публичная служба обновлений Chrome, разбор заголовка CRX3 и ZIP-текстовых файлов без исполнения. Найдены версии, manifest и хеши в §2; внешние iframe myfaveTT, выход TikTap UID+IDs/URL во внешний сервис подтверждены статически. | Никакой реальный трафик TikTok или расширений не запускался; не утверждаем утечку пароля или факты успешной загрузки. |
| TT Saver | Два запроса пакета к службе обновлений; последний ответ 204/0 байт. | Это не доказательство, что расширение не работает; код недоступен для этого исследования. |
| LikeVault merge | В Node VM выполнена **только чистая** функция mergeRecord из `db-core.js` 99–144 заданного коммита, без сети и браузерных API. Поданы два синтетических объекта с тем же ID, один like, другой favorite; оба порядка. | В обоих случаях `savedType=favorite`; исходный discoveredAt сохранён. Функция реально исполнялась, доказан дефект модели, не работоспособность live-импорта. |
| Доказательство Android пути | Проверены AMO карточка и manifest/source Firefox; WipeTok и LikeDrop Play/политики авторов; Android SDK и Mozilla GeckoView native messaging документация. | Подтверждена доступность браузерного механизма на Android и свидетельства реализаций. Не устанавливались приложения, не проверены личный аккаунт, полнота и фон. |
| DPA-различие | Сверены первичная таблица Data Types/Scopes и исходник WhoLiked. Проверен публичный Niimport source, production TODO. | Схема endpoint подтверждена; approval/real-response/token не проверены. Sandbox не предоставляет DPA, поэтому не имитировать «успешный» сетевой тест. |
| Исторические поломки | GitHub Issues TikTok-Api, исходник коллекций и сегодняшний changelog WipeTok. | Установлены конкретные известные сбои: пустота/ограничения, ранний конец, сессия/переход страницы. Не повторять обходы или массовый embed тест. |

## 9. Пошаговый эксперимент для следующего ИИ (Go/No-Go)

1. Получить подтверждённый регион аккаунта, схему платформы и разрешение на автоматизированный доступ к **собственным** like/favorite/collections, отдельно возможность получить разрешённый файл. Без этого никаких live-краулеров. При отсутствии подхода для EEA/UK и отказе платформы признать неизвестным, не объявлять невозможным. Допустима независимая разработка контракта на *controlled local page* для безопасности, но не считать это P0.
2. При разрешённой браузерной схеме: взять одно тестовое устройство и отдельный согласованный профиль, видимый WebView, без сторонних SDK и без сохранения cookies за пределами движка. Первый проход: 10 известных владельцу ID (пересечение like/favorite, две коллекции по возможности), сравнить с собственным видимым списком. Фиксировать `seen`, `accepted`, `unique`, `membership`, `unavailable`, `status`, latency; никаких запросов по недокументированным или закрытым маршрутам. GeckoView повторять только если есть новый технический факт и утверждённый interface, а не новый способ обхода.
3. Если и только если первый проход разрешён и подтверждён: владелец добавляет один лайк и один favorite, приложение закрывается штатно и заново открывается. Проверка, что появился ровно один новый ID/нужные связи без повторного импорта, и что предыдущий job state пережил закрытие. Повтор после прерывания в середине, отсутствие дубликатов, явная ошибка при revoked consent/истёкшей сессии. Не обещать автоматический фон по одному успеху foreground. Отдельно проверить WorkManager с разрешённым API после выгрузки процесса и перезагрузки. При необходимости ручного запуска указывать его в UX/итогах.
4. При DPA-разрешении: реальная production/staging проверка `all.ongoing`, один полный экспорт, один дополнительный лайк, повторный экспорт спустя допустимый интервал. Подтверждение соответствия ID, полноты и периода, наличие/отсутствие collections, никаких лишних данных, отклонения отмечены. При `403/429/CAPTCHA` остановка; не обходить. SDK sandbox-only не подходит для этого теста.
5. Gate медиа: тест только с предоставленными и разрешёнными файлами. Не повторять прежние 100 embed тестов. Отдельно считать playable/available/authorized из всего множества — не скрывать недоступные.
6. Масштабировать 10 → 50 → реальный размер библиотеки только после успешных gate, по разрешённому лимиту, с измерением запросов/времени/объёма/сбоев. 100% от доступных не означает 100% от исторических лайков; фиксировать знаменатель. Прежде чем миграция в основную библиотеку, независимый QA проверяет полный export/restore включая закладки/коллекции/прогресс и ручные изменения. Не менять визуал и не покупать серверы в рамках исследования.

### Остаточные действия пользователя и финальное решение

- При разрешённой WebView/GeckoView схеме пользователь однажды входит на видимой странице, согласует scope; при истечении и отзыве повторно входит. Пока не подтверждён фон, может потребоваться открыть Likerx и нажать Sync; не обещать бесшовную фоновую синхронизацию. Компьютер не нужен *если* физический Android подтвердит источник.
- При одобренном DPA пользователь авторизуется и выдаёт ongoing consent, затем обычное обновление не требует скачивать ZIP руками. Нужен ежегодный пересмотр consent, аккаунт поддерживаемого региона, официальные токены в согласованном собственном backend; отсутствие collections и media блокирует остальные части цели.
- При отсутствии разрешённого источника: официальный экспорт + локальный Share/SAF. Пользователь всё ещё инициирует новый экспорт, ждёт готовности и предоставляет файл (можно дать доступ к отдельной избранной папке/документу, но корень Downloads ограничен Android 11). Не копирует каждую ссылку; существующие 2 475 уже можно использовать как личный резерв. Это ближайший *подтверждённый* вариант сейчас, но не Connect по ТЗ.

**Решение о расходах:** ни сервер, ни подписка, ни установка стороннего APK не решают вопрос прав доступа. Стоимость исследования 0 ₽; локальный POC может использовать имеющиеся устройства без платных API. Действующая стоимость инфраструктуры официального backend зависит от одобрения, размера/частоты полных архивов и хранения, не оценивать как 0 ₽ автоматически. Не брать платные решения без измерений. Рекомендуемый следующий ответ разработчика — один конкретный разрешённый источник с указанием документа/прав, тест 10 ID, повтор +1 и воспроизводимый результат, либо честный stop. Всё остальное остаётся исследованием.
