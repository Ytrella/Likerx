# Likerx · локальный анализ и поиск

**Решение для Connect 0.12.1.** Сохранить Vosk, Tesseract и MiniLM из [списка зависимостей](../android/ai/urls). [Проверка Dot от 27.12.2026](https://github.com/Ytrella/Likerx/blob/174f0b24e70febde09df1259978bdbc856d9141d/specs/QA_GATE_LATEST.md) блокирует сборку до получения трассировки вылета. На том же локальном H.264/AAC сравнить воспроизведение с остановленной и работающей очередью. Нужны движение кадра и отдельная проверка звука. Причина сбоя неизвестна.

[Замеры на Linux](../PROGRESS.md) дали 30 векторов, ноль пар слов выше порога OCR на 31 обложке и запуск Vosk. Это не оценка точности моделей на Android. Для 2 475 векторов по 384 числа float32 нужно около 3,63 МиБ без метаданных. Начать с точного косинусного поиска. Ускорять только после замера задержки на устройстве.

## Что сравнить после устранения вылета

Проверены публичные README, LICENSE и открытые обращения GitHub. Даты относятся к созданию обращений. Указаны частные сообщения авторов и пользователей. В Likerx эти проблемы не воспроизводились.

| Задача и проект | Условия Android и лицензия | Открытый вопрос |
|---|---|---|
| Категории и поиск · [ONNX Runtime](https://github.com/microsoft/onnxruntime) + [MiniLM multilingual](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2) | MIT и Apache-2.0 соответственно. В приложении ORT Android 1.23.2, токенизатор и int8 ARM64. Сравнить вектор текста с примерами каждой категории | [27.05.2024, #20828](https://github.com/microsoft/onnxruntime/issues/20828) сообщение о SIGSEGV на Android. Проверить создание и закрытие сессий |
| Индекс · [USearch](https://github.com/unum-cloud/USearch) | Apache-2.0. Для Android оценить NDK, C ABI и свой JNI. [Java SDK](https://github.com/unum-cloud/USearch/blob/main/java/README.md) требует Java 25 и FFM, напрямую в ART не подходит | [27.09.2023, #278](https://github.com/unum-cloud/USearch/issues/278) запрос Android-порта. README уже упоминает Android. Проверять конкретную сборку |
| Речь · [whisper.cpp](https://github.com/ggml-org/whisper.cpp/tree/master/examples/whisper.android) | MIT. NDK, CMake, JNI, PCM 16 кГц, многоязычная tiny или base. Сравнить с Vosk на именах и названиях | [16.06.2023, #1022](https://github.com/ggml-org/whisper.cpp/issues/1022) медленный Android-пример. Измерить время на минуту записи |
| Речь · [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) | Apache-2.0. Java/Kotlin, нативный ORT, отдельные веса ASR и словарь. Проверить конфликт с уже загруженным ORT | [19.12.2026, #4557](https://github.com/k2-fsa/sherpa-onnx/issues/4557) высокий расход памяти ARM64 для Parakeet-TDT v3 и ORT 1.28.2 |
| Надписи · [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) | Apache-2.0. Детектор текста, [распознаватель кириллицы PP-OCRv5 mobile](https://www.paddleocr.ai/main/en/version3.x/algorithm/PP-OCRv5/PP-OCRv5_multi_languages.html), словарь. Проверить экспорт в ORT и обработку повёрнутых строк | [28.09.2026, #18380](https://github.com/PaddlePaddle/PaddleOCR/issues/18380) путаница RGB/BGR на Android в v6. Для v5 это сценарий теста |
| Кадры и звук · [LiteRT-LM](https://github.com/google-ai-edge/LiteRT-LM) + [Gemma 4 E2B](https://huggingface.co/google/gemma-4-E2B-it) | Обе лицензии Apache-2.0. Android Kotlin, нативные библиотеки, совместимый пакет весов. Отдельная опциональная загрузка только после замеров памяти | [05.12.2026, #4955](https://github.com/google-ai-edge/LiteRT-LM/issues/4955) SIGABRT после повторных GPU-сессий на Adreno 750 |

Для каждого кандидата отдельно зафиксировать версию, SHA-256, лицензии кода, весов, словарей и нативных зависимостей. Проверить arm64 и [страницы 16 КБ](https://developer.android.com/guide/practices/page-sizes). Модели в рамках обзора не подключались.

## Проверка пользы

Подпись и ручная разметка → доступные кадры и речь по необходимости → предложения категорий → мультимодальный разбор спорных случаев. Без разрешённого оригинала использовать только доступные данные. Для каждой связи сохранить ID, версию источника и подтверждающий фрагмент. Не исправлять вручную заданные поля. Не приписывать автора книги по сходству векторов.

На одной размеченной выборке измерить точность предложенных категорий, долю отказов, точность пар «название — автор», Recall@5 поиска, пиковую память и p95 времени. Для динамических категорий оценивать каждую связь независимо. При недостатке подтверждений оставить карточку на разбор. Порог сходства 0,36 из пробы не использовать для автосортировки.
