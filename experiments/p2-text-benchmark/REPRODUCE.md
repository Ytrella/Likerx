# Воспроизведение P2

Изолированный Linux x86_64; нужны Python 3.12, NumPy 2.3.5, scikit-learn 1.8.0 (с зависимостями), onnxruntime 1.23.2, tokenizers 0.21.4. Для E5 в данном прогоне выбран граф с именем avx512_vnni, для MiniLM — avx2. Сверяйте инструкции CPU. Это не артефакты Android. Для точного повторения использовать ту же архитектуру и версии. Не использовать приватные ключи; все внешние объекты для подготовки — публичные веса/токенизаторы и пакеты. Веса не входят в исследовательскую ветку, учитывайте лицензии и размер. Официальные карточки: [MiniLM](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2), [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small).

## Подготовка (сеть только на этом этапе)

В пустом каталоге весов подготовьте эти четыре файла; можно перенести заранее скачанные файлы с другой машины. Имена слева обязательны; контрольные суммы в `benchmark.py:HASH` и `results.json`. Не переносить HTTP-кэш, пользовательские файлы или секреты.

| Имя файла | Закреплённый публичный артефакт |
|---|---|
| minilm.onnx | [sentence-transformers, e8f8c21, ONNX uint8 AVX2](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/blob/e8f8c211226b894fcb81acc59f3b34ba3efd5f42/onnx/model_quint8_avx2.onnx) |
| tokenizer.json | [токенизатор этой же ревизии MiniLM](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/blob/e8f8c211226b894fcb81acc59f3b34ba3efd5f42/tokenizer.json) |
| e5.onnx | [intfloat, 614241f, ONNX int8 AVX512 VNNI](https://huggingface.co/intfloat/multilingual-e5-small/blob/614241f622f53c4eeff9890bdc4f31cfecc418b3/onnx/model_qint8_avx512_vnni.onnx) |
| e5tokenizer.json | [токенизатор этой же ревизии E5](https://huggingface.co/intfloat/multilingual-e5-small/blob/614241f622f53c4eeff9890bdc4f31cfecc418b3/onnx/tokenizer.json) |

## Офлайн-прогон

```sh
python3 -B test_benchmark.py -v
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 python3 -B benchmark.py --assets /path/to/models --out my-results.json
```

`benchmark.py` проверяет SHA-256 фикстур и весов, не содержит клиента сети, сам выбирает первый доступный CPU, измеряет каждый метод в отдельном процессе. Использовать новое имя выходного JSON, чтобы не переписать оригинал. Сравнивать доли качества по сохранённым идентификаторам и исходным строкам heldout; порядок теста — порядок строк heldout в `fixtures.json`. Латентности, RSS и время загрузки зависят от среды, состояния кэша, инструкций CPU, фоновой работы. В seed-зависимом тесте кластеризации указаны три фиксированных seed. Классификация не использует случайный split. Первый сквозной запуск прервался из-за совпадения имён переменных токенизатора и порога; исправлено имя в коде без изменения протокола/пороговой сетки/данных. Итоговый JSON относится только к полному успешному прогону.
