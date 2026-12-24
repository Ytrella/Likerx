# Likerx · исследовательская ветка

**Начните с [HANDOFF.md](HANDOFF.md).** Для Вильяма/CPO — единый [WILLIAM_REPORT.md](WILLIAM_REPORT.md) с результатами, ограничениями, приоритетами и решениями. Если вы разрабатываете Likerx, следующий документ — [актуальное ТЗ](specs/DEVELOPER_TASK_LATEST.md). Короткий ответ на вопрос «можно ли включать Connect?» — **нет**: доказано объединение локальных записей, но не автоматическое получение личных лайков TikTok на Android в РФ.

Это рабочая ветка `research` публичного репозитория `Ytrella/Likerx`, а не код релиза. Dot ведёт исследования и изолированные стенды. За основное приложение отвечает Astra 6.3. Не вносить изменения в `main`, не перезаписывать работу Astra и не публиковать конфиденциальные данные или материалы без прав на распространение.

| Где искать | Что там находится |
|---|---|
| [HANDOFF](HANDOFF.md) / [задание разработчику](specs/DEVELOPER_TASK_LATEST.md) | Актуальный результат, следующий ручной контроль и границы реализации |
| [ROADMAP](ROADMAP.md) / [решения по Connect](decisions/CONNECT.md) / [CHANGELOG](CHANGELOG.md) | Критерии переходов, основания решений, история изменений |
| [Исследование Connect](research/LIKERX_CONNECT_DEEP_RESEARCH.md) / [пилот классификации](research/LIKERX_OFFLINE_CLASSIFICATION_PILOT.md) | Источники, сравнения и отдельный протокол на разрешённых видео |
| [Эксперимент Android](experiments/ANDROID_CONNECT_EXPERIMENT_02.md) / [диагностика](experiments/WEBVIEW_DIAGNOSTIC_TECHNICAL_REPORT.md) / [физический тест](experiments/WEBVIEW_PHYSICAL_TEST_04.md) | Протоколы и их ограничения |
| [WebView v0.1](experiments/webview-v01/) / [v0.2](experiments/webview-v02/) | Исходники отдельных пробников, не компоненты Likerx |
| [Исторический изолированный v10](experiments/archive-v10/README.md) | Патч, состояние и 41/41 исторический тест до разделения ролей; не применять автоматически |
| [Новые P0](research/P0_AUTHORIZED_SOURCES_AND_GECKO.md) / [архив](research/ARCHIVE_SCHEMA_CHECK.md) / [P2](research/PERMITTED_NATIVE_PLAYBACK.md) / [P3](experiments/p3-scale/REPORT.md) | Уточнённые источники, native media и масштабный индекс; критерии приёмки в specs |
| [Предыдущее ТЗ](specs/LIKERX_CONNECT_DEVELOPER_BRIEF.md) | Исторический материал. При расхождениях использовать актуальное ТЗ и HANDOFF |

Вносите в ветку только обезличенные результаты и воспроизводимые условия. Архивы владельца, ссылки на личные записи, учётные данные, cookies, токены, ключи, приватные логи и снимки личного кабинета сюда не помещают. Файл [research/HANDOFF.md](research/HANDOFF.md) — указатель на корневой HANDOFF, не вторая версия статуса.

Новый этап: [проверка источников, метаданных и синхронизации](research/P0_METADATA_AND_SYNC.md); [политика синхронизации](experiments/p0-sync-policy/check_sync_policy.js), [Share fallback](experiments/p1-share-inbox/REPORT.md), только стенды.

Актуальный цикл: [завершение WebView](experiments/WEBVIEW_PHYSICAL_TEST_05.md), [Archive Inbox](experiments/archive-inbox/REPORT.md), [текстовый бенчмарк](experiments/p2-text-benchmark/REPORT.md), [OCR](experiments/p2-ocr-bench/REPORT.md), [поэтапное обогащение](research/PROGRESSIVE_ENRICHMENT.md).

Новый пакет R&D после 21:18 — см. [WILLIAM_REPORT.md](WILLIAM_REPORT.md); [интерфейс интеллектуального обогащения](experiments/p2-enrichment-contract/REPORT.md), результаты настоящих локальных моделей и Android-стендов. Opus ведёт Connect; Dot ведёт содержательные данные и AI.
