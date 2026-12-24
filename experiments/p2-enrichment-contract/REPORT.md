# Контракт Likerx Enrichment v0.1 · независимый прототип
Дата 24.12.2026. Состояние: **19/19 чистых Node.js проверок**, без БД, сети, APK или изменения приложения. RED: 8/19 для заглушек; GREEN: 19/19. Это взаимодействие между модулями, не алгоритм классификации. Код: contract.mjs, test.mjs; запуск `node test.mjs`.

## Слои и границы с Opus/Astra
- L0: источник/наблюдение от Connect (Opus) или архив/Share. ID строка, действие и его время отдельно от даты публикации/даты импорта. Connect не передаёт cookies, пароль, причину доступности в виде несанкционированного URI. Ядро Astra уже отвечает за импорт, merge и backup.
- L1: evidence allocator; только фактически доступные, разрешённые поля, source/provenance, точное сопоставление ID, observed_at/expires_at, license/permission. Редакционный title не оригинальный caption. URL — ссылка, не содержательное поле. Право использовать видео и основание получать metadata проверяются отдельно.
- L2: текстовый модуль (model+tokenizer hash, calibration, taxonomy), много меток или abstain. На вход идут только разрешённые фактические данные; без сигнала не ставить задачу. Не вставлять HTML, не извлекать URL в сеть, не подставлять имя автора в тему.
- L3: локальный OCR/visual только по предоставленному доступному файлу (read-only local URI); L4: локальный ASR только если разрешён анализ речи; результат обоих — нового вида evidence, а не утверждение темы. При появлении нового сигнала revision меняется; очистка/отзыв меняют grantEpoch и инвалидируют in-flight задачи. L5: fusion с новой версией evidence, оценить конфликт, отказы и вклад каждой модальности; повторная классификация и поисковый index только для актуальной revision.
- Приоритет ручного решения: manual=null — нет настройки пользователя; [] — пользователь решил «без категории»; массив меток — явное назначение. Не удалять предыдущее ручное решение, не переопределять его новым графом. Отдельно удалить/очистить автофакт при отсутствии права.
- Кластеры и автоматически предложенные подкатегории только как подсказки, не безвозвратно массово перекладывать библиотеку; пользователь может закрепить/отклонить, источник поправки локальный.

## Форматы для интеграции
Лабораторные структуры, не формат существующей БД. ID и любые чувствительные evidence остаются на устройстве. Псевдоним "fake" только в фикстуре. Типы (передача в приложении/между модулями, не внешняя сеть):
```ts
type LocalRecord = {
 id: string; revision: number; grantEpoch: number;
 manual: string[] | null; evidence: Evidence[];
 asset: {id:string, local:boolean, permission:"allowed"|"denied"|"revoked", revision:number}|null;
 model: {id:string, version:string, taxonomy:string, calibration:string};
}
type Evidence = {
 id:string; kind:"caption"|"publisher_title"|"user_note"|"ocr"|"asr"|"explicit_tag";
 value:string; source:string; permission:"allowed"|"denied"|"revoked";
 revision:number; // production дополнительно observedAt, expiresAt, license, reference
}
type Job = {recordId:string, revision:number, grantEpoch:number,
 modelVersion:string, level:2|3|4, inputs:string[], key:string};
type ClassResult = Job & {status:"ok", confidence:"accepted"|"abstain",
 labels:{id:string,score:number}[]};
```
`score` — валидная нормализованная оценка [0,1] из выбранной калибровки, НЕ вероятность, если она не калибрована как вероятность. Не переносить пороги из synthetic test на реальный набор. В production label IDs проверяются по taxonomy; raw scores, model digest, tokenizer/calibration version и provenance сохранять локально. "accepted" требует >=1 метки, abstain — пустой список. Отдельные statuses: needs_evidence, needs_permission, retry_local_transient, unsupported_asset, corrupt_input, model_unavailable, stale, duplicate, invalid; access/rate limit — остановка внешнего source (Connect отдельно). L3/L4 в данном коде только планируются; их result types и безопасное атомарное добавление evidence ещё предстоит проверить. L5 — архитектурная стадия, не реализация.

## Очередь
- Именованный уникальный job per record/revision/grantEpoch/model+taxonomy+calibration/level+sorted evidence IDs. Планировщик должен создавать durable unique transaction/lease с ограничением числа работ. Приём результата атомарно сверяет current revision и разрешение, затем пишет proposal + dirty-index marker. Изменение значения/expiry/permission требует инкремента revision или grantEpoch; это инвариант вызывающей стороны, не автоматический датчик. Реальный clock, expiresAt, permission authority, CAS/БД и очередь не смоделированы здесь.
- Лабораторный key — JSON-кортеж, production хэшируйте локально, не показывайте ID, пути, raw текст, cookies/URI в логах. Дубликат с таким ключом не создаёт вторую запись; stale после удаления источника/смены версии/отзыва не применяется. Повторный запуск модели при новом evidence revision допустим; prior manual unaffected. При сбое в DB использовать транзакцию и durable work, не "exactly once" сеть.
- Фоновые тяжёлые стадии L3/L4 только локально, charging/battery-not-low, bounded batches, отменяемость; не держать одновременно модели OCR/ASR/embedding. Никаких silent downloads. Обработка L2 возможна после получения имеющихся текстов, без сетевого доступа. Сохранение состояния, reboot, Doze и реальные permissions требуют Android‑приёмки.
- Индекс хранит ключ версии; если proposal stale, не выдавать его как актуальный. Неполные источники — не причина удалить существующие явно заданные ручные метки. При удалении исходного разрешённого контента исключать выведенные артефакты согласно правилам.

Проверено в 19 тестах: L0 без работы; разрешение/asset; stale revision/epoch/model/исчезнувший input; повторная доставка; abstain; некорректный score; сохранение explicit manual включая пустой; устаревшие подсказки не показываются; URL под видом caption не даёт темы. Прямой вход со стороннего API в этот модуль не допускается без предварительной валидации. Не выдавать данный тест за реальную БД/Android. Интеграция Astra после сверки её существующего ядра; Opus передаёт только разрешённый evidence по указанной структуре. 
