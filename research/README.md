# Исследования Likerx

Начинай с [HANDOFF.md](../HANDOFF.md). Здесь подробные материалы, а не задачи реализации.

- [LIKERX_CONNECT_DEEP_RESEARCH.md](LIKERX_CONNECT_DEEP_RESEARCH.md) — конкуренты, механизмы, допустимые архитектуры, первичные источники; исторический отчёт, текущий статус в HANDOFF.
- [LIKERX_OFFLINE_CLASSIFICATION_PILOT.md](LIKERX_OFFLINE_CLASSIFICATION_PILOT.md) — план автономного сравнения OCR, ASR, эмбеддингов и визуальных моделей; ещё не Android-бенчмарк.

- [P0_AUTHORIZED_SOURCES_AND_GECKO.md](P0_AUTHORIZED_SOURCES_AND_GECKO.md) — новые документированные ограничения и экспериментальный next step.
- [ARCHIVE_SCHEMA_CHECK.md](ARCHIVE_SCHEMA_CHECK.md) — агрегированная проверка категорийного архива без приватных записей.
- [PERMITTED_NATIVE_PLAYBACK.md](PERMITTED_NATIVE_PLAYBACK.md) — разрешённые каналы, нативный player и storage budget.

- [P0_METADATA_AND_SYNC.md](P0_METADATA_AND_SYNC.md) — новый аудит метаданных, официальный DPA-конкурент, проверка безопасной политики синхронизации и ручной Share fallback.

Проверки на Android, их исходники и отчёты: [experiments/](../experiments/README.md). Задания для разработчика: [specs/](../specs/README.md). Принятые и отвергнутые решения: [decisions/CONNECT.md](../decisions/CONNECT.md).

Не хранить приватные выгрузки, реальные ID публикаций, cookies, credentials либо ключи.

- [Дополнительные проекты и metadata](P0_ALTERNATIVES_LOCAL_METADATA.md) — разрешённые локальные источники, точный join, новый автоматический источник не доказан.
- [Progressive enrichment](PROGRESSIVE_ENRICHMENT.md) — отсутствие содержания, независимые этапы, модели и ограничения.

- [L0–L5 integration contract](../experiments/p2-enrichment-contract/REPORT.md), [publisher metadata proof](../experiments/publisher-metadata-proof/REPORT.md) — новый этап. Другие замеры в [экспериментах](../experiments/README.md).