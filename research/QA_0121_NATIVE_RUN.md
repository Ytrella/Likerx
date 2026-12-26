# Нативная QA Likerx 0.12.1 — 27.12.2026

## Границы и результат
Founder 00:50 МСК разрешил восстановление Android 11 и поручил автономную QA. HushFeed заморожен. Работа только research, без APK build/main code, без платных ресурсов/аккаунта. Проведён реальный install + launch на Android 11 API30. **Выпуск не принят.** Ни интерфейс, ни воспроизведение не подтверждены: запуск процесса не достигает UI. Это отдельная причина от физического Android 14 краша при «Смотреть». 

## 1. Восстановление и доказательства
- Google APIs API30 x86_64 r16, официальный image ZIP 1,438,186,618 bytes SHA1 `6ae21030eaadc041078444d3798e4b399f3e787d`; emulator 37.3.10 SHA1 `5f7314368fc6c05c937f6991bb4106214dc389e7`; platform-tools 37.0.3 SHA1 `e1579b288a7ae4e9bc28dedec6a154d78b3c04ed`. Exact restored, no additional HushFeed assets.
- Host 9 CPUs ~9.7GiB RAM, no /dev/kvm; guest TCG software GPU (4 GiB, first 4 vCPU then 6). No audio output (-noaudio), so this stand cannot establish audible playback. Shell uid2000, SELinux Enforcing, native bridge `libndk_translation.so`, advertised ARM64. Airplane=1, WiFi=0, Active default network none before app. 
- Delivered APK previously independently audited: SHA256 dbce1d25f9a4c9d23cb93cb02ddf05be26845aa257972a69d63081cec074c02e, v13, app.likerx.review.

## 2. First native run, cold initialized disk (21:52–22:16 UTC 26 Dec)
| Stage | Actual |
|---|---|
| Android boot | 368321 ms, sys.boot_completed=1; 9 stable PackageManager/activity probes PID546, System UI ANR screenshot prior to Likerx |
| APK transfer | 162531534 bytes / 31.935 s (33.157s wall); actual length checked |
| PM install | Success, RC0, 4m38.453s, dexopt success, installed=true, versionCode13, versionName0.12.1, primaryCpuAbi=arm64-v8a |
| Launch | `am start -W -n app.likerx.review/app.likerx.local.LibraryActivity` timed out (180s/RC124). App did not attach to ActivityManager, no UI. |
| Logcat | 10 start proc, 10 failed to attach, 10 kill start timeout, each aarch64 NDK translation initialized. crash buffer 0 bytes. |
| Exit info | 10 records reason=7 INITIALIZATION FAILURE, description=start timeout, trace=null |
| UI / MP4 | system UI ANR with blank app underneath; transferred QA JSON and 8s 480x270 H.264/AAC tone MP4 to Download but could not select/import/watch |

An initial shell variable was not exported to the interactive shell, so one push referencing wrong path failed, and PM reported missing file; this was corrected with absolute path and gate on successful push. Only one actual successful transfer/installation; do not confuse setup mistake with app behavior.

Redacted factual log sequence:
```
ActivityManager: Start proc ...:app.likerx.review/... for pre-top-activity
ndk_translation: Initialized NDK translation (aarch64), version 0.2.2
ActivityManager: Process ...:app.likerx.review/... failed to attach
ActivityManager: Killing ...:app.likerx.review/...: start timeout
Zygote: Process ... exited due to signal 9 (Killed)
ApplicationExitInfo: reason=7 (INITIALIZATION FAILURE), description=start timeout, trace=null
```
No Media3 player code reached; no FATAL EXCEPTION from Likerx.

## 3. Changed conditions / control run, warm disk (22:17–22:31 UTC)
Preserved installed AVD before warm boot. Changed to 6 vCPU with same 4GiB RAM; no reinstall, no security settings lowered. Warm boot 254854 ms and 9 stable checks PID554. System UI ANR still present before app. Tapped normal Wait button. Control Settings launch `am start -W -a android.settings.SETTINGS` returned Status: timeout, LaunchState UNKNOWN, WaitTime 12985ms. PID present, screenshot blank white rather than actual Settings. This shows environment-level UI/startup problems independent of Likerx.
 
Likerx installed path retained. Second launch timed out 180s RC124. Warm log: 12 starts, 11 failed-to-attach/kill start timeout, 12 NDK translation initialization; last process force-stopped by test operator when ending session. Exit info latest 10 INITIALIZATION FAILURE, trace=null. Crash buffer 0 bytes. Screen dark blank. Both runs stopped gracefully. No third repeat. Do not call this the physical crash or infer missing AndroidX causes from it. ARM native bridge and TCG timing limitations are consistent with observed startup failures; control confirms this stand is unsuitable for meaningful native approval. 
   
## 4. Independent retest of Astra source improvements
Developer branch advanced from 71dcd426 to `07e0268fed13bc4107e5e3e6b7803c7e0a47d1cf` ([commit](https://github.com/Ytrella/Likerx/commit/07e0268fed13bc4107e5e3e6b7803c7e0a47d1cf)); no new APK. Reconstructed pinned snapshot locally and overlaid exact changed source files, no dev writes. 
- `bash tests/android-regression.sh`: 62 tests 62 pass, 0 fail, diagnostic redaction PASS; explicit Host checks only. Android native deps and private archive not tested in this run.
- `bash tests/signing-check.sh`: disposable RSA key, copy recovery, crypto challenge Verification OK, wrong cert + overwrite refusal PASS. No persistent owner key verified; key was disposable and removed by test. Never confuse with actual production signing recovery.
- Independent [backup-retest.mjs](../experiments/qa-0121/backup-retest.mjs): RED on original source (AssertionError, exit1), GREEN on new source (exit0); category/title/locked flag, OCR, speech, favorite restored into empty fields; idempotency and local locked category & existing local speech retained. This does not yet test Android SAF/IndexedDB on phone. 
- Source retry feedback and old vector invalidation altered in AnalysisJob/analysis/guide; source tests run, physical SQLite and UI still pending. P0 issue #1 remains open, player code not changed. Signing/80MB/16K risks remain. 
   
## 5. Durable test environment
All checkpoints are in the owner's private saved files, not GitHub. Official image in four 400MiB-or-smaller parts `Android11-API30-r16.zip.part-00..03` and `Android11-API30-r16.parts.sha256.txt`. Created and saved five entries, reassembled stream verified original SHA1. SDK tools and APK already persisted. Use saved parts to reconstruct, verify each and whole original, do not re-download. 
 
Installed QA-only AVD backup after first install in two parts `QA30-installed-0121-private.tar.gz.part-00..01`, with checksum manifest `QA30-installed-0121-private.parts.sha256.txt`; reassembled SHA256 `a2c11f6a69b88d6ddd9e0908d24eb3864ef832f28e78408d15f603dcb41ee10d`, tar list verified. Includes generated test-only disk and config/no real posts or account; private ADB key excluded, generate new one locally. qemu-img info confirms userdata and encryption overlay relative backing files and corrupt=false; actual restoration of archive on fresh cloud not yet performed. Preserve local working copy. Raw Logcat/exit info/screens private archive `Likerx-QA-0121-emulator-logs-private.tar.gz` SHA256 `a97655be87dfe43da3cb805bbb42dc12ce3f51c4e3445cfedef928ab97f36a6d`. Do not publish raw diagnostic logs or emulator keys. 
   
Scripts in [experiments/qa-0121](../experiments/qa-0121/) include parameterized emulator session, env, config and independent regression. To restore without network, obtain archived files through authorized Library, verify each part from manifest, concatenate in numeric order, verify whole SHA and unzip into SDK canonical directories. Recreate AVD config/ini and extract verified QA snapshot into QA30.avd; recheck relative backing files, no credentials. AVD recovery is a checkpoint, not a proof of runtime quality. 

## 6. Next decision
Native QA **blocked on suitable environment**, not solved by repeating old process. Need hardware-accelerated Android (ideally API34 ARM64), or authorized real test-phone ADB. Existing physical crash diagnostic can be obtained from installed 0.12.1 without another APK and without replaying if retained; [Astra crash.py](https://github.com/Ytrella/Likerx/blob/07e0268fed13bc4107e5e3e6b7803c7e0a47d1cf/android/crash.py) extracts only Java trace, native/ANR/exit diagnostics separate. Do not require Founder to repeat every interim test. Keep source QA for new commits, externally verify new candidate when a suitable stand becomes available. Do not release unaccepted APK. No costs, no Astra delegation, no HushFeed. 


## 7. Новый технический результат после прогона

**Дополнение 27.12 01:34 МСК — новое техническое основание только для QA:** проверены dev/local-merge @d95151027112e776e9af55682346117ff84312b6 (промежуточный 72bfb15e). GitHub Actions [run 52015202897](https://github.com/Ytrella/Likerx/actions/runs/52015202897) фактически completed/success, оба jobs verify и android-host success. Android-host 22:03:00–22:04:31 UTC: workflow требовал доступный KVM, API34, ARM64 translation advertised, Settings Status ok и UIAutomator узел com.android.settings. Это проверенный аппаратно ускоренный public CI runner, **не тест APK**, не физический ARM64; release APK/ключи/личные данные не публиковать в public CI. Следующая QA требует безопасный приватный путь доставки проверенного baseline/кандидата на подходящий стенд без расходов; не отправлять подписанные ссылки/токены в workflow. Source host повторно выполнен на актуальном dev: 62/62, redaction PASS, backup-retest PASS. Усиление AAR resources и диагностики в source (72b) и CI source verify не доказывают устранение краша или готовую APK. Физический стек остаётся необходимым. HushFeed не возобновлять.
