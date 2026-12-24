# Likerx — компактная передача разработчику (24.12.2026)

## 25.12.2026 · физический Share Inbox 0.2

**25.12.2026 02:12 МСК, физический Android:** Founder сообщил «Все гучи» и прислал числовой экран Share Inbox 0.2. PackageManager: SEND/MULTIPLE text да/да, video да/да (4/4 регистрация). Последний вход 02:11:45 SEND_MULTIPLE/text: 2 текста, URI 0, новых ссылок 1, дубли 1, пропущено 0, файлов 0. Библиотека 1, ссылок 1, short pending 0, media 0. Подтверждена реальная доставка группового системного Share Intent, локальная запись и дедуп exact-ID двух вариантов контрольной ссылки. Надпись «Открытие передано установленному TikTok» подтверждает package handoff, не само совпадение видео. На скрине не доказан вход непосредственно из TikTok ShareSheet, приём одиночного SEND и video payload (регистрация ≠ получение), сохранение после kill/reboot и short resolver; не выдавать 0 файлов за успешный video import. Этот flow дополнительный; P0 live auto likes/прямой video source остаются нерешёнными. Astra пока не задействовать. [Отчёт](../experiments/p0-share-inbox/REPORT.md).

## 25.12.2026 02:04 — Share Inbox 0.2

**Founder 02:04:** Share Probe 0.1 физически не прошёл: открытие браузер→TikTok, отправка не сработала; входящая ссылка/файл неизвестны. В 0.1 найдены unrestricted chooser и отсутствие SEND_MULTIPLE, причина TikTok button не доказана. Dot собрал независимый Share Inbox 0.2 (24997 B, подписан/no permissions), прямой ACTION_VIEW с official package, системная проверка четырёх intent filters; persistent SQLite SHARE_LINK (exact ID / short pending), SHARE_MEDIA отдельно по SHA256, дедуп/Toast после commit. Сценарий user Share→локальная библиотека утверждён как дополнительный, не sync лайков. Host LinkKey на реальном публичном ID проверен; Android receiver/SQLite физически ещё нет, APK отправлен. [Отчёт/исходники](../experiments/p0-share-inbox/REPORT.md). Astra/основную ветку не трогали. Apify не оплачен, Founder продолжает без покупки; прямой источник 0/1, не повторять облачный запрос.

## 25.12.2026 01:56 — физический share и API gate

**Founder 01:56:** не повторять облачный прямой запрос; исследовать браузер/Android/API только без компрометации аккаунта. Dot самостоятельно собрал отдельный Share Probe 0.1 (16 805 B, подписан, no permissions), проверяет штатный share реального видео vs ссылки в обычном Chrome/TikTok, без сети и плеера; передан Founder. Физический тест ожидается; это не автоматическое разрешение URL. Изучены сторонние API: Apify Clockworks $98.90/23k и ParseBird $68.77/23k по free-plan цене, claims unverified; TikAPI 300/day $29/mo; Cobalt self-host, TikWM нет подтверждённого SLA. Не отправляли URL библиотеки/сессии и ничего не покупали; upstream authorization отсутствует. [Отчёт и исходники](../experiments/p0-android-share-source/REPORT.md). Astra/основное приложение не трогали, direct 0/1 сохраняется, 10 не запущено.

## 25.12.2026 01:49 МСК — прямой TikTok source, Astra на паузе

Founder: Commons — только контроль, не решение; не искать зеркала, не поручать Astra сборку, не запускать другие исследования. Практическая попытка открыть точную обычную TikTok ссылку публичной речевой публикации 7558116309083475230 через web lookup остановилась на non-retryable robots.txt. Это ограничение автоматизированного инструмента, не установленный HTTP status TikTok/CDN и не доказательство недоступности ролика. Прямой источник не получен (0/1; 10 не запущено). Новый аудит upstream: текущий yt-dlp автоматически пытается решать JS/WAF challenge, TSun зависит от TikWM, ttsorter использует браузерные сессии и перехватывает данные страницы. Не запускались за пределами разрешений. [Подробности](../experiments/p0-real-video-source/REPORT.md). Живой эксперимент продолжать только с подтверждённым допустимым прямым источником; не обходить блокировку. Никакого поручения Astra до подтверждения механизмa.

## 25.12.2026 · Connect 0.6 — единственный текущий P0: реальный файл

**Founder: 0.6 физически не прошёл** (встроенный плеер Server error). Остальные исследования, включая likes/status/AI, временно остановлены до реального видео. Новый независимый разрешённый источник: Commons exact TikTok ID → video file metadata → HTTP 200, 3,600,634 B, SHA1 verified, HTTP 206 4096 B exact; полные 442 кадра и отдельный прямой HTTPS decode 90 кадров/3 s. Реальная речь из публичной TikTok публикации, зеркало Commons public domain, НЕ TikTok CDN и НЕ личная библиотека. Android ещё не проверен, 10 публикаций ещё не проверены; прямой источник для произвольной TikTok ссылки остаётся блокером. Никаких новых адаптеров, WebView, синтетических тестов. Astra: один фиксированный разрешённый WebM URL через существующий Media3, критерий first frame + движение ≥3 s + seek на реальном Android; затем 9 дополнительных разрешённых exact-ID источников только после успеха. [Эксперимент и исходник](../experiments/p0-real-video-source/REPORT.md). Cobalt/yt-dlp/Seal/YTDLnis статически проверены, не доказательство разрешённого доступа.

## 25.12.2026 · Connect 0.5 Android: источник и доступность

**25.12.2026 01:26 — Connect 0.5 Android:** владелец подтверждает открытие целевых TikTok публикаций и внешнее воспроизведение для проверенного случая; запрос metadata и встроенный player не работают. Количество постов/конкретный error неизвестны; не выдавать оценку «половина» за статистику и не повторять старый 0/100 test. [Аудит pinned dev/local-merge e5bcbedd…](../experiments/p0-connect05-boundary/REPORT.md): неизменённый PublicData.java прошёл 9/9 синтетических JVM fixtures (независимый повтор); detail nonzero→null, HTML shell/redirect/HTTP/source errors не доказывают removed, ID-only/empty fields не metadata success; нативный WebView 0.5 не измеряет playing, VideoView прикреплён к локальному файлу. Фактическая первопричина отказа на телефоне не установлена.

- **Доступность:** [Java reducer + Lookup05 adapter](../experiments/p0-publication-availability/REPORT.md) 25/25 host, независимо повторено. External handoff, explicit original visible for exact scoped ID, metadata/inner error, embed, native local, cover expiry, owned webhook, reference, carousel — независимые источники. HTTP 403/404/429/5xx/network, 2005, 1001, missing caption, expired URL и ready-only не означают удаление. Removed/private/region/temporary только при надёжной явной scoped notice с exact binding и freshness; иначе unknown. Сбой metadata не отменяет независимые подтверждённые поля, local pause ≠ HTTP 429; user report без ID не создаёт per-post labels. Скрытие только обратимое, scoped и подтверждённое, unknown не удалять.
- **Нативный плеер:** [Media3 lease/DataSource](../experiments/p0-native-playable-source-next/REPORT.md) compiled against pinned official Media3 1.8.0/API36, Window 13/13 JVM и 15/15 real loopback Range tests независимо повторены. Один собственный silent H264 контейнер 1780 B: 8 кадров/0 audio после 7 validated ranges; начало+хвост 500 B/2 calls. Expiry/revoke/MIME/container/hash/206/redirect/429 fail-closed, 0 redirect sentinel contacts. Условно GO для заранее подтверждённого источника с grant+same-version lease, NO-GO универсального automatic discovery по liked ID. Это хост HTTP/FFmpeg и compile, не Android playback runtime/реальный TikTok файл. [ТЗ Astra](../experiments/p0-native-playable-source-next/ASTRA_TASK.md).

**Astra:** подключать проверенные typed diagnostics и conservative reducer в отдельном пилоте; для Media3 только разрешённый source lease, не подставлять произвольные CDN URL, не ослаблять защиту WebView и не скрывать записи по сетевой ошибке. Connect live библиотека и разрешённые оригиналы всё ещё P0. AI/OCR/ASR/semantic search остаются заморожены. No costs, no user credential/ID or TikTok requests; основная ветка Astra не менялась.

## 25.12.2026 · новый публичный crosswalk и UI gate

**Новый допустимый публичный crosswalk (25.12 00:36 МСК):** [MediaWiki exturlusage](../experiments/p0-wikimedia-external-index/REPORT.md). Реальный документированный API, не обращения к TikTok. Первые 10 raw → 2 exact video IDs, 100 → 39 unique, 1000 raw → 450 exact relations / 430 distinct IDs / 378 citing articles. Bulk stage 4 serial HTTP 200, 24,13s, 1 248 raw доставлено и хвост 248 отброшен; префиксы совпали. Первый малый цикл остановлен собственным лимитом 16 запросов на 442 rows (181 unique), не rate-limit. 0 original captions, 0 медиа, 0 пользовательских запросов/IDs, 0 доказательств текущей доступности/даты лайка. 4/4 local tests независимо повторены Dot. Поле external_reference отдельно от editorial_context, post title и темы; не считать 430 попаданиями личной библиотеки. Ни один этап live авторизации/лайков не закрыт.

**UI automation:** [ограничения Android](../decisions/ANDROID_UI_AUTOMATION_GATE.md): accessibility rules разрешают ограниченную детерминированную автоматизацию при соблюдении политики, не произвольное самостоятельное управление/обход. Android permission не заменяет TikTok authorization. Не строить новый скрипт массового чтения до подтверждения права использования и стабильного источника; MediaProjection не обходит FLAG_SECURE.

## 25.12.2026 · новый приоритет Connect — P0

**Смена стратегии Founder/William 25.12.2026 00:26 МСК — имеет приоритет над прежними разделами:** Opus больше не участвует; Dot — главный исследователь Connect: P0 получение библиотеки лайков/избранного/коллекций/истории и P0 содержимое по ID, P1 надёжность/auth/фон/Android. Astra разрабатывает основное приложение. AI/OCR/ASR/semantic search временно остановлены, предыдущие результаты сохранены; не повторять старые тесты. [Актуальная AUTOMATION_MATRIX](../AUTOMATION_MATRIX.md). Отдельного нового результата Opus в проверенных GitHub branches/ChatGPT history не найдено; прежний исторический v10 известен, но автоматический live импорт не подтверждён.

- [Новый P0 content resolver](../experiments/p0-content-resolver-module/REPORT.md): 14/14 локально. Реальный старый разрешённый cache по 10/100/1000/2475 ID: 8/31/31/31 metadata, captions 8/30/30/30, остальные unknown (не deleted); warm 0 source calls. Независимый пересчёт Dot совпал. Это не retrieval TikTok; все временные личные inputs удалены.
- [Library reconciliation](../experiments/p0-authoritative-library-reconcile/REPORT.md): 21/21, реальные локальные prefixes +10/+90/+900/+1475, повтор +0, снижение до 10 removed=0; synthetic 25k/50k, 25k reconcile 221ms/2500 removals, 50k 436ms/5000 removals, region change no removals, explicit tombstone exactly one, peak RSS 21MiB host. Actual user like/unlike event ещё не подтверждён.
- [Auth/DPA receipt](../experiments/p0-connect-android-auth-next/REPORT.md): 11/11 offline, ready payload может не содержать user_openid, match только ранее доверенная связка request_id + consent generation или точная create receipt; quarantine unmatched. Нет real auth, РФ gate остаётся закрыт. QR, Mini Apps не дают scope лайков.
- [Sources](../experiments/p0-content-acquisition-sources/REPORT.md): 23 exact public IDs PT editorial index, 10/10 source-positive и 0/10 independent public controls, 0 captions; не массовый TikTok provider. [Web index](../experiments/p0-web-index/REPORT.md): tool domain non-retryable robots block, 10 public-key terms in 4 grouped calls, ни одного поля, stop; не масштабировать. Стандартный Brave API storage restrictions и $5/1k gross, Google new signups closed, Bing retired; no paid setup.
- [File resolver](../experiments/p0-authorized-media-resolver/REPORT.md) 18/18 host: exact ID + grant/hash/revoke/expiry/availability; 2 кадра собственного technical silent файла decoded offline. 10/100/1000 synthetic manifest classification без file opens; не реальный массовый media source. Android local playback ранее подтверждён; direct originals пока BLOCKED.

- [Дополнительные проекты](../experiments/p0-connect-alternative-library-next/REPORT.md): 8 OSS/public projects + 2 extensions, Lightpile claims favorites/named collections через запросы сайта, права для consumer Likerx РФ не подтверждены. JackB296 periodic own creator check ≠ лайки; Karakeep импорт Favorites JSON; FaveSave noncommercial. Upstream Tiktok-dl 7 frozen modules, synthetic characterization: 11→12 relation vs 10→10 per-ID dedup, перестановка секций меняет relation, Comments misparsed. Независимый повтор агента; не переносить этот код. Не запускать session automation без documented authority.

**Вердикт:** готово для изолированных пилотов Astra: локальный источник/field evidence, reconciliation и conditional DPA safety gate, permission-scoped media binding. Не включать автоматический Connect или платный provider без фактического разрешённого source и успешных контрольных этапов. Следом продолжить новые разрешённые библиотечные источники/проектные анализы; 10→100→1k live только при доказанном допуске; все тесты с реальными архивами/фикстурами отделить от live. Main/dev не менялись.


## 25.12.2026 · физический ORT queue smoke/reopen

**Физический smoke/reopen подтверждён 25.12.2026 00:20 МСК:** ORT Queue Lab 0.1, model=1, ABI/page=1, 8/25 000, checkpoint 2, background 0, mode 1, code 12, последний batch 4, wall 485 ms, encode 248 ms, max thermal status 0. Владелец выполнил 1→2→3, закрыл, открыл и ещё раз 3. Это реальный локальный JNI/ORT + SQLite с сохранением прогресса при обычном закрытии; не force-stop/process death/reboot, не 16 минут, не end-to-end 25k. Не повторять этот smoke. [Протокол](../experiments/p2-android-real-queue/PHYSICAL_SMOKE.md).

## 24.12.2026 · 16 KiB runtime — ограничение среды

**16 KiB runtime — BLOCKED_ENV:** [предварительная проверка](../experiments/p2-tokenizer-page16k-runtime/REPORT.md). Официальный Google ARM64 API35 ps16k rev5 доступен в каталоге, но текущий cloud только x86_64, Linux page 4096, /dev/kvm и SDK/emulator/adb отсутствуют; штатный x86_64 launcher отвергает ARM64 AVD API≥28. 1,78 GB образ не скачивали, Android запусков 0. Публикация 0.4 подтверждает ELF/ZIP и host parity, не Android runtime. Следующий тест при появлении совместимого ARM64 QA-стенда: guest ABI arm64, PAGE_SIZE 16384, 256×2 и 40/40 parity + произвольная строка. Не отправлять владельцу новый APK/запрос на второй телефон и не повторять принятый 0.2 benchmark.

## 24.12.2026 · контроль миграции

**Важная граница миграции:** [проверка dev/local-merge](../decisions/MIGRATION_GATE.md). Astra уже документировала 12/12 чистых Chromium restore без потерь для новых `likerx:2` (1k–100k synthetic, сравнение реального скачанного файла после reopen), в старом сравнении 12/12 имели 3 потери. Это не физический Android и не перенос текущего сайта. Нельзя восстановить отсутствующие в `likerx:1` данные. Перед фактическим переносом сохранить исходный профиль и локальный полный снимок; проверить ID/избранное, ручную категорию, коллекцию, закладку и прогресс в отдельном пустом профиле после reopen; не очищать сайт/приложение и не откатывать старый код поверх upgraded IndexedDB. Не повторять benchmark и не требовать от владельца действий до реальной миграции.

## 22:29 МСК — E5-small: ARM функциональная проверка

**E5-small ARM кандидат (22:29):** [протокол](../experiments/p2-e5-arm-quantization/REPORT.md). ARM-названный ONNX из закрытого неслитого PR #11 побайтно совпал с опубликованным main INT8 AVX512-VNNI, 118 346 824 B, SHA256 dd476dd0… . Linux AArch64 ORT 1.23.2 CPU под QEMU cortex-a53 и max (без SVE) реально выполнил [4,18,384] с min cosine 0,997704 vs x86; независимый повтор Dot совпал побайтно с первым A53. В 40 новых synthetic строках graph vs FP32 mean/min cosine 0,99660/0,99460, top1 согласие 9/12 (не релевантность; FP32 и INT8 оба 3/12 по заранее размеченной узкой задаче). Generic re-quantization тоже работает, fidelity ниже; не заменять исходный граф по имени файла. ARM эмуляция не физический Android, APK E5 не доставлялся, speed/PSS телефона не измерены. Готовы fingerprint, tokenizer/query:/passage: и golden fixtures для будущего A/B на одном телефоне. MiniLM по-прежнему baseline; сравнение реальных 30 подписей не обосновывает автокатегории.

## 22:26 МСК — реальная очередь и 16KiB native backend

- **Настоящая native ORT очередь, не fixture:** [протокол](../experiments/p2-android-real-queue/REPORT.md). Изолированный APK 13,87 MB, реальный DJL+MiniLM, без INTERNET, 4KiB gate. На x86 после настоящего JNI/ORT + SQLite 3 аварийных выхода и восстановление: 8 уникальных векторов, 2 checkpoints, dirty=0, integrity OK (независимый повтор Dot), v3/ZIP/DEX/SQL проверены. APK передан владельцу для нового smoke/reopen 4→8; физические JobScheduler/16 мин idle-work/нагрев/энергия ожидаются и не подтверждены. При низком заряде длинный прогон не делать.
- **16KiB release blocker по упаковке локализован и устранён в отдельном 0.4:** [протокол](../experiments/p2-tokenizer-page16k/REPORT.md). Rust 1.88 + pinned HF 0.21.4 JNI, NDK r28b API28, 3/3 ARM64 SO PT_LOAD 16KiB, ZIP offsets 16KiB; подпись v3; host parity 256×2 +40/40, независимый повтор Dot. Чистая offline пересборка ELF совпала побайтно. SBOM 84 crates, notices; нет DJL/libc++_shared. Физический запуск на Android 16KiB не проверен, 0.4 не заменяет 0.3 у владельца, текущая real queue ещё DJL 4KiB. Astra: оценить новый backend и test на 4/16KiB устройстве до release; не считать поддержкой всех телефонов.

## 22:25 МСК — проверка реальных сохранённых подписей

**22:25 МСК — реальная малая текстовая выборка:** [протокол](../experiments/p2-real-caption-sample/REPORT.md). Найдены 30 непустых сохранённых TikTok captions в прежней разрешённой локальной копии Likerx (30/2475, 1,21%; не новое получение с платформы). После минимизации (2 строки с редактированием) отдельный агент вслепую разметил 26, 4 отказа, 24 уверенных, 2 многотемных. MiniLM Hit@1/3/5 13/18/21 из 26; E5 12/19/24. Перенос фиксированных conservative thresholds: принято 2/30 и 1/30, остальные отказ; 0/4 ложных назначений вне таксономии, слишком мало для гарантии. На 24 уверенных MiniLM 13/18/19, E5 12/17/22. Не видео и не independent corpus: один аннотатор, старый пилот, 17 latin-only/10 mixed-script/3 Cyrillic-only (письменность не язык). 5/5 тестов; независимый повтор JSON совпал побайтно. Временная копия и минимизированные подписи/метки удалены; только агрегаты/исходники в GitHub. Astra: подсказки 2–3 тем с ручным подтверждением, не авто; нужен новый независимый корпус и calibration, не занижать пороги по этим 30.

## 22:09 МСК — интеграционные задачи, не продукт

1. [Native tokenizer и encoder](../experiments/p2-android-tokenizer/INTEGRATION.md): pinned MiniLM ARM64 INT8 + DJL 0.33.0 (4 KiB-only) + ORT 1.23.2. Host parity 256/256 в двух режимах + 40/40, физический 0.3 ожидается. Не дублировать завершённый 0.2. 16 KiB сборка требует отдельной приёмки.
2. [Durable очередь](../experiments/p2-durable-embedding-queue/ASTRA_TASK.md) — 15/15 SQLite, 24/24 JVM, 5/5 static; 4 hard exit, indexed dirty queue; fixture only. Подключить реальный encoder на отдельном стенде, проверять recovery и реальные device metrics, не обещать фоновую работу без этого.
3. [Bridge и хранение](../experiments/p2-integration-bridge/REPORT.md): IDB v2 master, exact appassets origin/main frame, bounded async запросы, native sidecar; revision + grant + model/tk fingerprint; outbox/invalidate/purge. Не мигрировать library, не менять визуал и ручные метки. [L3/L4 ledger](../experiments/p2-fusion-ledger/REPORT.md) 22/22 host.
4. [Поиск](../experiments/p2-search-clustering/REPORT.md): MiniLM semantic candidate retrieval + verified facets tri-state; без полей unknown. Не автокатегоризировать: near-negative и language clustering мешают. [OCR](../experiments/p2-ocr-detector/REPORT.md), [ASR](../experiments/p2-asr-vad/REPORT.md) — selective evidence после Android/published-license приёмки; не массовое декодирование.
5. [P0](../experiments/p0-content-sources-next/REPORT.md): exact licensed editorial context 7 examples, не source captions, не масштабировать. Реальный TikTok RU/EN corpus ещё требуется; не подменять MASSIVE или synthetic. Connect отдельно у Opus.

## 22:12 МСК — независимые результаты L3/L4

**22:12 МСК — промежуточный R&D:** [дополнение журнала OCR/ASR](../experiments/p2-fusion-ledger/REPORT.md): 22/22 host Node теста, плюс прежний L0–L5 19/19. Независимые задания OCR и ASR принимаются после обновления aggregate revision, но устаревшие по версии файла/модели или grant epoch отклоняются. Дубликаты строк внутри канала не усиливают evidence, пустой результат не назначает тему. Ручные метки неизменны. Готово как контракт для Astra; реальная SQLite CAS/удаление производных данных/Android и качество multimodal fusion ещё не проверены.


## 22:06 МСК · готово к отдельному интеграционному пилоту: Android embeddings

**Подтверждено на физическом Android 14 (22:06 МСК):** AI Lab 0.2 запускается, MiniLM INT8 / ORT 1.23.2 arm64 CPU 2 threads, min cosine 0,998141 (порог 0,99). 9 024 операций за 120 с, 75,14 коротких текстов/с; PSS до/макс. наблюдаемый 97,39/207,14 MiB. Расчёт 23k/100k — 5,10/22,18 мин только для инференса. Это фиксированные повторяемые токены, не реальные уникальные видео, не токенизация, I/O, классификация или WorkManager. [Физический протокол](../experiments/p2-android-ai/PHYSICAL_TEST.md).

- Зависимость `com.microsoft.onnxruntime:onnxruntime-android:1.23.2`, pinned MiniLM L12 v2 ARM64 INT8 (118 412 398 B, SHA-256 в [отчёте](../experiments/p2-android-ai/REPORT.md)), CPU baseline 2 threads.
- Вход: только доступный содержательный текст с evidence revision; отдельный точный tokenizer, затем masks/IDs, mean pooling по маске и L2. Выход: 384D + model/tokenizer version, source revision; отсутствие evidence → abstain. [Исходники и тесты](../experiments/p2-android-ai/).
- Приёмка: token IDs и cosine ≥0,99 по golden fixtures RU/EN/mixed; измерить произвольные тексты, p50/p95, sampled PSS, сохранение векторов, повтор после отмены и прогон фоновой очереди; проверить качество и пороги отдельно. Не считать производительность фиксированных токенов скоростью полной классификации. Ручные метки не меняются.

## Проверенное решение

**Автоматический импорт TikTok пока не подтверждён.** Не реализовывать WebView-сборщик или GeckoView-интеграцию на основании гипотез. Сохранить работающий ручной импорт. Подтверждён только принцип локального объединения реальных исторических записей: SQLite 10→11, повтор +0, запись переживает перезапуск, ручные метки не теряются. Отдельная диагностическая WebView-сборка v0.2 прошла физический локальный самотест JS/Storage/DOM-клика на Android 14. TikTok видим частично и получает касания, но кнопка открытия внешнего приложения закрыта политикой пробника; авторизация и доступ к библиотеке не проверены. Внешний официальный embed уже дал 0/100 (2005); не повторять.

## Технологии и зависимости

Существующий формат фронтенда/хранилища Likerx сохранять. Для нативного Android локального хранилища допустимы Room/SQLite (не внедрялись в основном Likerx в этой фазе). Исследовательский пробник использует стандартные `android.webkit.WebView`, `WebViewClient`, `WebChromeClient`, `CookieManager`, Android SDK API 36; без сторонних библиотек, только INTERNET, отдельный пакет `lab.connect.diag`. Исследовательский APK не включать в Likerx.

## Алгоритм реализации локального merge (проверенный принцип, адаптация к текущей схеме — задача разработчика)

- Нормализовать существующие ID, хранить один объект на ID, отдельные связи/флаги liked, favorite, collection, с сохранением пользовательских меток. Не использовать один общий перезаписываемый тип like/favorite (такой дефект проверен в LikeVault).
- Транзакционно upsert по уникальному ID; не заменять пустыми данными существующие метаданные/ручные категории. Пагинацию/синхронизацию источника не реализовывать до подтверждения разрешённого интерфейса.
- При неполном результате не удалять отсутствующие записи. Только подтверждённый завершённый снимок или явное удаление через разрешённый источник может менять принадлежность. Отмечать недоступность отдельно.
- Если существует соответствующая реализация ручного импорта, не переписывать её, лишь сверить эти инварианты. Изолированные тесты не должны менять реальные данные.

```text
transaction:
  for item in authorized_import:
    upsert metadata by item.video_id (meaningful fields only)
    merge membership independently (like, favorite, collection)
    preserve local user labels
  commit
```

## Ограничения и приёмка

1. На разрешённом локальном архиве принять 10 уникальных ID; после закрытия и нового импорта 11 уникальных ID, повтор +0, ручная метка сохранена. Данные не покидают устройство. Отдельный тест на один ID сразу в лайках и избранном. После неполного импорта существующие записи не удаляются.
2. WebView диагностический блокер: в первом тесте Android14/WebView159 навигация видна, лента чёрная, касания не работают, авторизация не состоялась. v0.2 самотест прошёл, TikTok DOWN/UP 2/2, семь Console ERROR, один прочий 4xx ресурса; внешний переход заблокировал сам пробник. Следующий контроль — штатное «Не сейчас» и профиль; никаких изменений защиты. Переход к Connect только после подтверждения работоспособности и разрешения автоматического источника; остановка при ограничении доступа, TLS, CAPTCHA или rate limit. Не подменять User-Agent, не извлекать cookies, не переносить сессии, не использовать чужие приватные endpoints.
3. Для будущего разрешённого источника критерии (ещё не пройдены): 10 live публикаций; +1 реальный новый лайк при повторном разрешённом импорте; возобновление после перезапуска; независимые liked/favorite; воспроизведение разрешённого оригинала через нативный плеер. Без этого не заявлять P0 решённым.
4. Классификацию можно исследовать отдельно на разрешённых локальных файлах; модели/точность ещё не измерены на телефоне. Не выдавать план за реализованную функцию.

## Подробные исследования

[HANDOFF.md](../HANDOFF.md), [физический тест v0.2](../experiments/WEBVIEW_PHYSICAL_TEST_04.md), [полный отчёт по диагностике](../experiments/WEBVIEW_DIAGNOSTIC_TECHNICAL_REPORT.md), [ANDROID_CONNECT_EXPERIMENT_02.md](../experiments/ANDROID_CONNECT_EXPERIMENT_02.md), [LIKERX_CONNECT_DEEP_RESEARCH.md](../research/LIKERX_CONNECT_DEEP_RESEARCH.md), [протокол классификации](../research/LIKERX_OFFLINE_CLASSIFICATION_PILOT.md).

## Обновление исследовательского цикла 24.12.2026

- [P0_NEXT_EXPERIMENT.md](P0_NEXT_EXPERIMENT.md) — ручная проверка профиля, GeckoView только при изолированной несовместимости, разрешённый источник пока не доказан. Категорийный реальный архив только даты/ссылки; [проверка схемы](../research/ARCHIVE_SCHEMA_CHECK.md). Инкрементальные локальные изменения трактовать как наблюдения, не полную историю действий.
- [P2_MEDIA_TASK.md](P2_MEDIA_TASK.md) — локальный playback; владелец подтверждает движущееся видео на Android после SAF выбора файла. [Протокол](../experiments/media-probe-v01/PHYSICAL_TEST.md). Владелец также подтвердил восстановление показа после закрытия по инструкции SAF. Готово к реализации в Android-слое: локальная медиапривязка, нативное воспроизведение и восстановление доступа. Reboot/отзыв grant, Share и Media3 отдельно требуют приёмки. Не автоматический TikTok download.
- [P3_SCALE_TASK.md](P3_SCALE_TASK.md) — конкретное ТЗ независимого ARM-пилота. 100k синтетических записей 54,97 MiB SQLite+int8 против 164,45 MiB SQLite+f32, overlap 98,28% с f32; повтор подтверждён. Готово к реализации в изолированном стенде, не доказана скорость Android/качество классификации.

Не переписывать основной Likerx на основании модели стенда; разработчик самостоятельно выбирает интеграцию после приёмки и проверки своих текущих изменений.

## Допуск сетевых возможностей — уточнение 24.12.2026

- [Новый аудит](../research/P0_METADATA_AND_SYNC.md): массовый oEmbed не гарантирует полей классификации, Display доступен только для публикаций автора, TTO ограничен Creator Marketplace. Не реализовывать внешнее metadata enrichment без подтверждённого источника/разрешений. Сохранять локально только действительно предоставленные metadata + provenance.
- [Лабораторная политика синхронизации](../experiments/p0-sync-policy/check_sync_policy.js): 20/20, без сети. Это задел для будущего разрешённого источника, не новая задача Astra сейчас. Не автоматически повторять неизвестный POST после тайм-аута, хранить request ID, стоп при отказе/отзыве/лимите, partial не продвигает checkpoint. Никаких изменений существующего ядра ради этой модели.

- [Share-to-Likerx, 43/43 JVM](../experiments/p1-share-inbox/REPORT.md) — политика ручного fallback подтверждена только на синтетических строках, не на реальном TikTok. Пока не добавлять UI; после физической проверки, только если понадобится, передавать ID/локальную закладку в существующий merge как `shared_by_user`, не ставить liked=true автоматически. Не открывать короткие ссылки в фоне, не отправлять сырые payload на сервер.

## 21:07 · новые результаты для Astra (изолированные стенды, не продукт)

- WebView v0.2 закрыт как практический путь без разрешённого источника: [протокол 05](../experiments/WEBVIEW_PHYSICAL_TEST_05.md); вход не достигнут, не повторять. Не добавлять GeckoView/скриптовый сборщик.
- [Archive Inbox](../experiments/archive-inbox/ASTRA_TASK.md) — 28/28 local host, отдельно 3 crash/restart. Разрешённый fallback: уже скачанный ZIP, read-only SAF folder, WorkManager; **сначала отдельный Android стенд**, необязательное действие переноса файла сохраняется. Не заменять merge Astra.
- [Progressive enrichment](../research/PROGRESSIVE_ENRICHMENT.md): не классифицировать URL-only; только evidence с provenance, пользовательские метки сохранять, index revision обновлять по changed evidence. [Текст E5-small / MiniLM](../experiments/p2-text-benchmark/REPORT.md) и [OCR rus+eng PSM6](../experiments/p2-ocr-bench/REPORT.md) — измерено x86 synthetic; рекомендованы для дальнейшей ARM/реальной blind приёмки, не автокластеризация и не интеграция без проверки. Не подключать MobileCLIP weights для product development. 

## 21:18 — интеграционные границы после расширенного R&D

- Opus отвечает за Connect, передаёт только наблюдения/разрешённое evidence с точным ID. Dot не повторяет его работу. [Протокол источников](../experiments/publisher-metadata-proof/REPORT.md) технически подтверждает publisher-index и локальный join, но 0/2475 реальных совпадений. Не интегрировать этот конкретный каталог как массовое обогащение.
- [L0–L5 интерфейс и conformance tests](../experiments/p2-enrichment-contract/REPORT.md) 19/19. Можно использовать форматы/правила по мере новых данных, не переносить pure model как production БД. Ручные метки приоритетны; URL-only abstain; rev/model/grant invalidation.
- [Archive Inbox Android контракт](../experiments/p0-archive-android/ASTRA_TASK.md), APK собран, физическая приёмка ожидается. Не заменять текущий merge и не обещать автоматическую синхронизацию.
- [Expanded benchmark](../experiments/p2-expanded-text/REPORT.md): MiniLM лучший micro-F1/nDCG на этом наборе, но высокий false accept. Не автокатегоризировать; Первоначальный ARM Lab 0.1 не запустился; 0.2 исправлен и измерен на Android. Готово к отдельному интеграционному пилоту, не к включению по умолчанию. [Hybrid scale](../experiments/p2-hybrid-scale/REPORT.md) только x86 repeated vectors latency. [Paddle OCR vs Tesseract](../experiments/p2-ocr-real/REPORT.md) line crop, полный pipeline не доказан. [ASR](../experiments/p2-asr/REPORT.md) GigaAM/Vosk/Whisper, selection not release-ready; local authorized media only. Не подключать все тяжёлые модели одновременно.

**21:30 МСК, AI Lab v0.2:** найдена проверяемая причина старта v0.1: manifest ссылался на отсутствующий в DEX launcher (`lab.likerx.aibench.LabActivity` вместо `lab.likerx.ai.LabActivity`). [Исправленный APK и регрессионный протокол](../experiments/p2-android-ai-startup/REPORT.md) — старый check exit 1, v0.2 exit 0, подпись v2/v3 проверена; отдельный package, первоначально ожидалась физическая приёмка; 22:06 получен успешный результат v0.2.
