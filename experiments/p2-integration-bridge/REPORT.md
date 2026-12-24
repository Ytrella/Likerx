# Интеграционный контракт без миграции библиотеки Likerx Local

**24.12.2026. Статус:** архитектурное предложение, подтверждены только текущий стек по исходной документации и отдельные R&D-пробы. Не приложение, не готовый Android bridge. Не требуется покупка сервера.

## Сверка с Astra

На момент проверки ветка [dev/local-merge README](https://github.com/Ytrella/Likerx/blob/dev/local-merge/README.md) описывает IndexedDB v2 как единственный актуальный источник записей и ручных полей; [Android README](https://github.com/Ytrella/Likerx/blob/dev/local-merge/android/README.md) описывает `app.likerx.local`, target35, min Android 9, локальный WebView, без INTERNET, SAF. Экспорт `likerx:2` имеет лимит 80 MB и 150k записей, переносит карточки, связи и прогресс; пользовательские данные не перекладывать в новый native storage. Исследовательский ORT CPU + MiniLM ARM64 INT8 подтверждён на Android 14 отдельно от приложения, см. [физическую проверку](../p2-android-ai/PHYSICAL_TEST.md). Измерений native-to-WebView и полной базы на Android нет.

## Предлагаемое разделение (Astra)

1. IndexedDB остаётся системой учёта пользователя: строковые ID, лайки/избранное, связи, ручные категории и доказательства содержимого. Не переписывать ядро импорта. Хранить `evidenceRevision`, `permissionEpoch`, `embeddingModelVersion`, `dirty`. Публикация без содержательного разрешённого текста остаётся без вектора и категории.
2. Android native sidecar — пересоздаваемая очередь и индекс в приватном SQLite. Только минимальные текстовые snapshots с явным разрешением, `recordId`/revision/epoch, status, model digest, tokenizer digest. Не копировать в native все лайки и коллекции. В native держать векторы/индекс; JS получает ID/score, не массив всех чисел. Native не имеет доступа к TikTok логину/cookies и не читает произвольные файлы. Нативный worker может закончить **только уже принятые** задания после закрытия WebView; он не должен читать IndexedDB браузера в обход API.
3. Раздельные атомарные транзакции: IDB фиксирует новую evidenceRevision + outbox в одной транзакции; затем `submit` выполняет идемпотентный upsert native. Дубли при сбое между ответом и очисткой outbox безопасны. Native commit фиксирует результат и состояние задачи одной SQLite транзакцией; JS забирает результаты с версиями. JS проверяет версии и разрешение непосредственно перед показом/записью. Индекс с устаревшими ревизиями не влияет на видимые результаты; до reconcile после запуска не считать результат актуальным. Временный disconnect не приводит к потере ручной метки. При удалении/смене аккаунта/отзыве разрешения требуется durable invalidate/tombstone и очистка native text/derived data; не полагаться на JS фильтр для физического удаления.
4. Bridge только к собственному локальному origin `https://appassets.androidplatform.net` (проверено по `LibraryActivity.java` разработчика в [контракте токенизатора](../p2-android-tokenizer/INTEGRATION.md)). Сохранить отсутствие INTERNET в Likerx Local. Не подключать JS bridge к TikTok, внешней странице, iframe или произвольному `file://`. Проверить exact origin + main frame, block network navigation/popups; при отсутствии безопасного message listener использовать изолированный экран или иной внутренний транспорт вместо широкого `addJavascriptInterface`. Ссылки открывать внешним системным приложением, не этим WebView. Проверить origin/iframe negative tests. Сообщения ограничены типом/размером, request ID, JSON без кода и eval; batch encoder max 8; native CPU/IO off UI thread. Только явные операции enqueue/cancel/status/fetch/search/delete/reconcile, не generic file/network/SQL access.

### Пример контракта (не реализован в основном приложении)

```
submit({idempotencyKey, recordId: string, evidenceRevision, permissionEpoch,
        modelDigest, tokenizerDigest, textSegments: [{kind, text}]})
  -> {requestId, accepted|duplicate|rejected}
fetchResults({afterSequence, limit})
  -> [{sequence, recordId, evidenceRevision, permissionEpoch, modelDigest,
        tokenizerDigest, status, vectorRef}]
search({query, modelDigest, limit})
  -> [{recordId, evidenceRevision, similarity}]  // не вероятность, не hard constraint
invalidate({recordId, permissionEpoch, evidenceRevision}) -> {ack}
```

Серверов нет. Локальный query text обрабатывается тем же tokenizer/моделью. Не сравнивать векторы разных версий или E5/MiniLM; для E5 `query:`/`passage:` по контракту конкретной модели. Исключить классификацию URL-only. Hard filters (например, цена <20k, без отрицательного признака) применять только по фактически известным структурированным данным, иначе помечать совпадение как приблизительное, не выдавать similarity за выполнение условия.

## Размеры и формат

384 значений f32 × 4 bytes = 1536 bytes/record: 23k 33,69 MiB, 100k 146,48 MiB только векторы; int8 × 384 + 4-byte scale = 388 bytes: 8,51 MiB и 37,00 MiB, без SQLite overhead/indices/IDs. Это расчёт, не замер диска телефона. Хранение JSON float-массивов в существующей 80 MB backup особенно невыгодно. Derived vectors и индекс не входят в базовый экспорт; их можно пересоздать после restore из evidence, пользовательские метки/источники — нельзя потерять. Перед выбором int8 проверить реальный recall@K/overlap, нормировку, scale, endianness; ранее int8 проверен лишь на synthetic/repeated vectors. Baseline float32 bLOB little-endian 384×4, sidecar schema `(record_id TEXT, evidence_revision INTEGER, permission_epoch INTEGER, model_hash TEXT, tokenizer_hash TEXT, dtype TEXT, dims INTEGER, vector BLOB, scale REAL, updated_at INTEGER)`, уникальный ключ `(record_id, evidence_revision, permission_epoch, model_hash, tokenizer_hash)`. Версионный индекс можно перестроить отдельной очередью, не удаляя пользовательские записи. Границы профилей/пользователей сохранять и проверять, особенно после restore.

## Ворота приёмки

- 10→11→повтор +0 прежнего импортного ядра, сохранение ручных категорий в offline app; ни одного сетевого доступа.
- Тест доверенного локального origin + malicious remote/iframe denied; oversized payload и invalid IDs/revision отвергнуты; UI responsive.
- Crash после outbox до submit, после submit до ack, после native commit до fetch, после fetch до cursor update, отзыв доступа в native batch: без дубликатов, без stale result в поиске, без ручной потери. Отдельно физическое удаление производных данных после revoke/app sign-out/record delete и backup/restore.
- Произвольные RU/EN/mixed строки проходят tokenizer parity и cosine golden; измерить end-to-end размер текста/батчей, DB write/queue, PSS, энергорежим/температуру на устройстве. Не подменять эти испытания уже завершённым 120-секундным pretokenized test.
- Малый blind corpus реальных разрешённых captions, показатели P/R/F1/coverage/false accept, nDCG/MRR сложных запросов и пропущенных условий. Не переводить в авто-категории по успешному только embedding. OCR/ASR дополняют evidence по [ledger](../p2-fusion-ledger/REPORT.md); raw music/media не извлекаются из внешнего источника.
