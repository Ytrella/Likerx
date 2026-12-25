# HushFeed — получен оригинальный TikTok 48.3.3 и проверены входные компоненты

25.12.2026. Только согласованное HushFeed исследование. Не повторяли диагностику запуска чистого AVD, использована сохранённая конфигурация из [предыдущего эксперимента](HUSHFEED_CLOUD_AVD_EXPERIMENT.md). Основной аккаунт, телефон, защита устройства не затронуты, Astra не участвовала, расходы 0.

## 1. Источник и фактическая подлинность

[APKPure 48.3.3](https://apkpure.net/tiktok-app/com.zhiliaoapp.musically/download/48.3.3) — сторонний архив, не официальный магазин. Страница фактически HTTP200 с опубликованным SHA256 точного universal APK; публичная ссылка на APK, выданная самой страницей, сработала обычным HTTPS. APKMirror не посещали повторно и не обходили блокировку. Независимые страницы [Captain Droid](https://captain-droid.com/en/apps/video/tik-tok/attachment/com-zhiliaoapp-musically_2024803030-apk/) и APKPure публикуют тот же hash; альтернативные файлы в них не запрашивали. В качестве эталона взят [HushFeed v0.90.0 README](https://github.com/SysAdminDoc/HushFeed/blob/v0.90.0/README.md) и AppCompatibilities.kt закреплённого релиза, где объявлены точные SHA256 APK и signer.

Реальные полученные bytes, подтверждены отдельными hash, apksigner verify --min-sdk-version 30 --max-sdk-version 30 --verbose --print-certs, AAPT2 dump badging / permissions из официальных Build Tools 36.0.0 (SHA1 архива сверена):

| Параметр | TikTok | Morphe Manager |
|---|---|---|
| Пакет/версия | com.zhiliaoapp.musically 48.3.3 (2024803030) | app.morphe.manager 2.12.0 (39972905) |
| Размер | 485042032 байт | 48208314 байт |
| SHA256 APK | 1440dacb5f574e5fa2a4d0010914e056543e2667395cad8978a662e0db8cf890 | f02c017d4e699a0bc22be8bc98c33d8cf8694985e5a07a2baf73323385f31720 |
| Источник ожидаемого хеша | HushFeed release fixture | GitHub release v2.12.0 asset digest |
| Подпись (API30) | verified v3, 1 signer CN=musical.ly | verified v2, 1 signer CN=Morphe, O=MorpheApp |
| SHA256 сертификата | 9041803e91bcb814b4b4399fb5c85a91640b755e5e8ba76813814bf4cf2ab5ba | 0b6c9515afb195fac59601696ba0a7907a0b217ccf720b43148427ccf64343e7 |
| SHA1 сертификата | d79f7cb8509a5e7e71c4f2afcfb75ea8c87177ca | 2284ad5d36d340638b00eb94f1d9441c0b5bac65 |
| min/target SDK | 23 / 36 | 26 / 37 |
| ABI | arm64-v8a, armeabi-v7a | arm64-v8a, armeabi-v7a, x86, x86_64 |
| Декларации uses-permission AAPT2 | 69 | 24 |

Подпись оригинального TikTok совпадает с заявленным HushFeed signer, и точное побайтовое совпадение с его известным входным APK устраняет прежнюю неопределённость варианта. Это сильная проверка криптографической целостности и соответствия указанной подписи, не доказательство отсутствия рисков самого приложения. Morphe скачан напрямую из [релиза](https://github.com/MorpheApp/morphe-manager/releases/tag/v2.12.0), его SHA совпал; detached PGP signature независимо не проверяли. HushFeed MPP получен из [релиза 0.90.0](https://github.com/SysAdminDoc/HushFeed/releases/tag/v0.90.0), SHA256 d6966626f59a1024018edb568d496ef097a1ad25ba6cb83a05d5dd82db126eb6 совпал.

Разрешения оригинала включают сеть, камеру, микрофон, контакты, геолокацию, хранилище, Bluetooth, наложение. Morphe декларирует установку пакетов и доступ к файлам. Факт декларации не факт выдачи. Не выдавали runtime/спецразрешения для эксперимента. Итоговый patched APK не создавался, его manifest не существует.

## 2. Сохранение работоспособного окружения

Обнаружены на облачной машине оригинальный clean Android 11 AVD и SDK/образ. Сверены наличные данные. Для smoke test сделан отдельный sparse clone диска с относительным backing filename (копия не зависит от original overlay). SHA256 clean AVD config, userdata qcow2, encryption qcow2 записаны локально, **после обоих тестов все три проверки SHA256 OK**. Clean AVD не трогали, verified APK и MPP сохраняются локально. Не загружаем APK, images, приватные ключи/логи в публичный GitHub. Не обещаем бессрочной доступности облачной машины после пересоздания; версии и хеши официальных образов сохранены в предыдущем отчёте.

## 3. Проверка совместимости: фактические попытки

Матрица статической совместимости: API30 >= minSdk 23/26; Morphe x86_64 native, TikTok ARM only, AVD ранее подтвердил ARM ABI и libndk_translation. HushFeed tag явно совместим с exact APK version, code/signature; MPP рассчитан на Morphe >=2.12.0. Статические предпосылки выполнены, но это не runtime proof.

**Попытка 1** — отдельный тёплый клон, 4 vCPU, 3072 MB, штатное software rendering. BOOT_READY, shell UID2000, SELinux Enforcing. До установки airplane_mode=1, wifi_on=0, Active default network none. Режим streamed install без выдачи runtime permission. Morphe ADB returned failure calling service package: Broken pipe (32). Следом TikTok failure: Can't find service: package. Приложения не запущены. Конкретный crash не установлен, нельзя приписать это несовместимости APK.

**Попытка 2** — изменены условия: 4096 MB (4 vCPU), тёплый тестовый клон, сохранившаяся изоляция сети, non-streamed install. Два preflight check с интервалом 15s: system_server PID 528 идентичен, package/activity found, MemAvailable 3407176 и 3383048 kB. Morphe APK push 48 208 314 bytes за 6.218 s (7.4 MB/s), TikTok push 485 042 032 bytes за 98.248 s (4.7 MB/s). В обоих случаях 180s bounded install не завершился с SUCCESS. После каждого PID 528 и package/activity found; crash buffer без доставленных записей, filtered logcat не содержит подтверждения причины. Это timeout/неустановленный результат, **не** доказательство APK crash или ABI mismatch. Ни один launcher не достигнут, screenshot файлов нет. Эмулятор остановлен штатно. Не выдаём успешную передачу APK за успешную установку.

## 4. Почему не создан минимальный мод

Предыдущий [аудит минимальных зависимостей/ACL](HUSHFEED_ISOLATION_PREFLIGHT.md) остаётся действительным: проверена принадлежность пакетного UI к Advanced downloads, не продемонстрирован независимый обязательный creator download permission gate до сохранения. Наличие точного stock APK не устраняет риск модифицированного downloader. Не создавали потенциально снимающую запрет сборку, не включали патчи защиты/регистрации и не авторизовывались. Минимальный allowed-only build **не подтверждён**; нельзя провести 1→10 без подтверждённого допустимого механизма.

## 5. Итог этапа и следующий барьер

- **PASS:** получены actual stock и Morphe APK, хеши и подписи соответствуют опубликованным эталонам, статическая совместимость SDK/ABI и MPP.
- **PASS:** Android AVD сохранён и проверен checksum после двух попыток, отдельный клон не имел default network.
- **BLOCKED:** установка обоих APK на software-only эмуляторе. Нет доказанного runtime запуска Morphe/TikTok/HushFeed. Требуется новая существенная основа для теста, например достаточно мощный разрешённый Android host с аппаратной виртуализацией, не повторять тот же тест.
- **BLOCKED:** в моде не найден строгий creator-allowed-only путь; никаких MP4, идентификаторов/офлайн playback для новых TikTok публикаций не получено.
- Пользовательский APK теперь не нужен: точный официальный по signer/hashes stock variant уже находится локально.
- Основной код не меняли, расходы 0, никаких учетных данных и защищённого контента не получали.
