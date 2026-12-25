# HushFeed: эксперимент с официальным Android Emulator в облаке

Дата 25.12.2026, 02:52–03:18 МСК. Founder разрешил установить только официальный эмулятор, затем условно проверить HushFeed при полноценной загрузке, без ослабления защит, основного аккаунта и платных облачных ресурсов. Дополнительная диагностика 03:03:51 МСК ограничена 30 минутами. Выполнена до 03:18. Остальные исследования и Astra не задействованы.

## 1. Исходные условия и фактические загрузки

Cloud x86_64, 9 доступных CPU, ~9.7 GiB RAM, disk 20 GB, /dev/kvm отсутствует, CPU VMX/SVM не доступны. Emulator -accel-check возвращает код 3: CPU не поддерживает VMX/SVM. Официальные Google SDK repository XML, HTTPS, проверены SHA1 до распаковки. Таблица — фактические скачивания, не сторонние APK.

| Пакет | Размер байт | SHA1 из Google repository, совпал |
|---|---:|---|
| Emulator 37.3.10, build 16970787 | 350068887 | 5f7314368fc6c05c937f6991bb4106214dc389e7 |
| Platform-tools 37.0.3 | 9571024 | e1579b288a7ae4e9bc28dedec6a154d78b3c04ed |
| Android 14/API34 Google Play x86_64 r14 | 1510752654 | 01d32617fd1937e540faf8731d70cf50e35af854 |
| Android 11/API30 Google APIs x86_64 r16 | 1438186618 | 6ae21030eaadc041078444d3798e4b399f3e787d |

Источники пакетов: https://dl.google.com/android/repository/repository2-1.xml, https://dl.google.com/android/repository/sys-img/google_apis_playstore/sys-img2-1.xml и https://dl.google.com/android/repository/sys-img/google_apis/sys-img2-1.xml. Проверена версия emulator/ADB фактическим запуском. Архивы удалены после проверенной распаковки для освобождения диска, SDK/AVD оставлены в изолированной рабочей области. Не обещать их постоянную доступность при перезапуске облака.

## 2. Android 14: почему ADB offline

| Попытка | Отличающееся условие | Наблюдение |
|---|---|---|
| 1 | Обычный официальный x86_64 AVD, -accel off | Emulator сообщает, что software CPU emulation не поддерживается без аппаратной акселерации; в сообщении указан доступный TCG fallback. |
| 2 | Официальный fallback ANDROID_I_WANT_MY_TCG=yes, локальный ADB key | GPU/software и часть инициализации стартовали, отказ создания служебного JWK каталога в read-only HOME; ptrace denied при сборе crash report. Не меняли права/изоляцию хоста. |
| 3 | Writable XDG_RUNTIME_DIR, XDG config/cache/data/TMPDIR, свежий AVD | Процесс и локальный защищённый gRPC сервер стартовали; ADB device entry offline на всех 30 опросах до 150s; процесс остановлен по таймауту 300s. Опрос после 150s не проводился. |
| 4 | Новый AVD, ADB server до запуска, kernel logs | 35 опросов до 175s — offline. Ядро действительно загружено, /data смонтирован, zygote запущен ~60 guest s, bootanim запущен ~87s и завершён ~100s, системные службы доступны частично. В логах наблюдается sys.usb.config=none и init.svc.adbd=stopped; это конкретное непосредственное условие, при котором guest ADB не работает. Ни одного подтверждения sys.boot_completed=1. |

Android 14 Google Play build.prop: user, ro.secure=1, ro.adb.secure=1, ro.debuggable=0, заявленный security patch 2023-09-05. Причину выбора guest USB config=none не определили окончательно; это отличает ошибку guest adbd от вывода «просто не хватает RAM». По логам kernel panic не наблюдался, ядро работало. Не пытались принудительно подменить свойства/debug mode или запустить root/adbd обходным способом.

## 3. Android 11: найдено работоспособное окружение

Официальный Google APIs x86_64 образ API30 r16, не изменённый; userdebug build, 2021-08-05 security patch. Образ архивом на ~72.6 MB меньше Android14 Google Play (около 5%); нельзя обещать, что он существенно легче по RAM/диску.

1. Холодный запуск сначала не прошёл preflight диска: available 7307.31 MB, required 7372.80 MB. Освобождены только скачанные и проверенные zip-копии; free ~11GB. 
2. Повтор после освобождения диска, 2 vCPU/2048 MB. Guest log: sys.usb.config=adb, adbd стартовал ~53 guest s. К ~70 host s ADB стал device. boot_completed не достиг 1 в проверках до ~255s, общий timeout 300s. В логах guest system_server, ADB screenshot host console 0x0. 
3. **Тёплый запуск того же AVD с инициализированным диском, 4 vCPU/3072 MB и рекомендованным software renderer вместо устаревшего swiftshader_indirect.** ADB device к ~64s. Реальный ADB shell показал uid=2000(shell), ABI x86_64,x86,arm64-v8a,armeabi-v7a,armeabi; native bridge libndk_translation.so; SELinux Enforcing. Ни adb root, ни su, ни смены security properties не выполняли.
4. Фактические boot events (guest elapsed ms):

| Стадия | ms |
|---|---:|
| boot_progress_start | 45452 |
| preload_start | 71410 |
| preload_end | 97435 |
| system_run | 102619 |
| package manager start | 113973 |
| system package scan start | 118465 |
| data package scan start | 193333 |
| package scan end | 193571 |
| package manager ready | 195539 |
| activity manager ready | 233116 |
| enable screen | 291810 |

После этого в интерактивной сессии получен реальный вывод adb shell:
- sys.boot_completed = 1
- init.svc.bootanim = stopped
- init.svc.adbd = running
- Service package: found
- Service activity: found

**PASS для полного запуска Android/ADB в чистой диагностической среде.** Exact wall time до финального свойства не измеряли (до 390s timeout, после enable_screen). Эмулятор завершился по установленному таймауту, повторный adb devices пуст. PNG из screencap пуст при 15s timeout, интерактивный GUI не подтверждён. Снимок/экран не выдавать за успешный. Отдельный Xorg dummy test failed на local/unix sockets, без эскалации разрешений. 

### Причинный вывод

На Android14 непосредственная причина offline — guest adbd не работал (наблюдаем none/stopped), а не отсутствие самого QEMU. На Android11 официальный образ по умолчанию запустил adbd; при этом ADB shell работал до полного boot. Чрезмерно долгий старт Android11: package scan около 75 guest секунд, preload около 26 секунд, system services и enable screen ещё около 96 секунд. Отсутствие аппаратного ускорения и измеренно медленные стадии старта — фактическая проблема, подтверждённая успехом warm/resource variant. Недостаток диска был отдельным контролируемым блокером до boot. Не доказано, что RAM единственная причина. Не переносить оценку скорости на физический телефон.

Критическое ограничение безопасности: Android11 образ сильно устарел по патчам, его использовать только как изолированную техническую среду, не для основного аккаунта или чувствительных данных. Не изменять уровень безопасности. Поддержка ARM ABI в getprop и наличие NDK translation — основание для проверки совместимости, не доказательство запуска APK конкретной версии.

## 4. Проверка возможности следующего шага HushFeed

После успеха clean AVD проверен конкретный [исходный stock APK 48.3.3](https://www.apkmirror.com/apk/tiktok-pte-ltd/tik-tok-including-musical-ly/tiktok-videos-shop-live-48-3-3-release/), указанный upstream HushFeed. Один обычный HTTPS GET вернул HTTP403, заголовок страницы Just a moment..., признаки challenge. Остановились. Не решали CAPTCHA, не обходили защиту и не использовали зеркала/прокси. APK не получен и не проверен; известный hash оригинала из предыдущего протокола не подтверждён. HushFeed MPP ранее сверили, но нет подтверждённой allow-only цепочки, минимальный безопасный patch set не установлен. Не собирали и не устанавливали мод.

Итого: чистый Android 11 действительно загрузился; TikTok runtime compatibility NOT TESTED, HushFeed runtime NOT TESTED, 0 реальных MP4. 1→10 не проведены. Отсутствие файла не доказательство технической невозможности HushFeed, но нельзя заявить успех или обходить блокеры. Никаких токенов/логинов/платежей, без root, защита устройства не отключалась, личная библиотека не использовалась.

## 5. Воспроизведение экспериментального окружения

Для повторения только при новом основании: официальные zip сверять с метаданными Google SDK repository, распаковать в свой локальный SDK directory, создать AVD API30 Google APIs x86_64 (2 vCPU/2048 MB для cold, warm variant 4 vCPU/3072 MB), проверять boot progress и adb status отдельными проверками. На машине без KVM documented emulator diagnostic допускает TCG environment fallback; XDG_RUNTIME_DIR, HOME, Android SDK/AVD dirs должны быть writable private dirs; не менять device security. Для измерения использовать adb devices, adb shell getprop sys.boot_completed, adb shell id/getenforce, service check package/activity, boot_progress logcat. Ограничивать timeout; hardware accelerator предпочтительнее для дальнейшего теста. Не повторять старые 403/boot attempts без нового основания.

Следующий допустимый шаг: только если появится легитимно доступный неизменённый stock APK с проверенной подписью/hash и подтверждённая allow-only стратегия на подходящем, безопасном Android — сначала отдельный smoke compatibility test без аккаунта. Пока остановиться. 
