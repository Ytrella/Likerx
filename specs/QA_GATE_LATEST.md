# Likerx — QA gate / handoff to Astra (27.12.2026)
 
## 27.12.2026 · Аппаратно ускоренный CI стенд проверен разработчиком

**Дополнение 27.12 01:34 МСК — новое техническое основание только для QA:** проверены dev/local-merge @d95151027112e776e9af55682346117ff84312b6 (промежуточный 72bfb15e). GitHub Actions [run 52015202897](https://github.com/Ytrella/Likerx/actions/runs/52015202897) фактически completed/success, оба jobs verify и android-host success. Android-host 22:03:00–22:04:31 UTC: workflow требовал доступный KVM, API34, ARM64 translation advertised, Settings Status ok и UIAutomator узел com.android.settings. Это проверенный аппаратно ускоренный public CI runner, **не тест APK**, не физический ARM64; release APK/ключи/личные данные не публиковать в public CI. Следующая QA требует безопасный приватный путь доставки проверенного baseline/кандидата на подходящий стенд без расходов; не отправлять подписанные ссылки/токены в workflow. Source host повторно выполнен на актуальном dev: 62/62, redaction PASS, backup-retest PASS. Усиление AAR resources и диагностики в source (72b) и CI source verify не доказывают устранение краша или готовую APK. Физический стек остаётся необходимым. HushFeed не возобновлять.

## 27.12.2026 · Нативная QA 0.12.1: установка подтверждена, запуск заблокирован средой

Android 11 восстановлен после согласия Founder; exact image SHA1, emulator/ADB hashes проверены. 0.12.1 действительно установилась (162531534 bytes push 31.935s, pm install Success RC0 278.453s, package app.likerx.review v13, arm64-v8a), но интерфейс не запустился: cold 4 vCPU, warm installed disk 6 vCPU, оба am start -W timeout 180s; 10 и 11 системных kill start timeout, ApplicationExitInfo reason 7 INITIALIZATION FAILURE, trace=null, crash buffer пуст. Native translation aarch64 initialized, но process failed to attach. System UI ANR до приложения, на warm даже Settings timeout/пустой экран. Это измеренный блокер стенда TCG без KVM, не воспроизведение физического Media3 crash. MP4/JSON QA fixture переданы, не импортированы. Нативное видео/AI/backup НЕ проверены. В личных файлах сохранены 4 части точного system image и 2 части QA-only installed AVD + manifest hashes, без ADB private key/реальных данных; raw logs приватно. Не повторять установку и запуск на этом же медленном стенде без нового технического основания. Независимая source QA нового dev @07e0268f: 62/62 host, diagnostic redaction PASS, disposable signing recovery PASS; прежняя backup regression RED на 71dcd426 и GREEN на 07e0268f, ручная категория сохранена. Исправление только в исходниках, не в 0.12.1 APK. Media3 root cause всё ещё неизвестна. [Результат нативного прогона](../research/QA_0121_NATIVE_RUN.md). HushFeed заморожен, Astra не запускалась, APK не собрана, расходы 0. Предварительная приёмка source fix backup пройдена; Android runtime blocked.

**Release blocked (0.12.1 physical crash, root cause unknown).** Pin developer commit 71dcd426f613365d94daa80c07f5552631070e76 and APK SHA256 dbce1d25f9a4c9d23cb93cb02ddf05be26845aa257972a69d63081cec074c02e. Side-by-side package app.likerx.review v13; cert SHA256 acb11e9973ce017b8cb82cfe7d4b8fe0488a44ec6cb55bcd85953d05623c10d5. Preserve old package and data; no new build before crash trace.
 
## 1. Before fixing P0
1. Retrieve actual Logcat for the existing crash; preserve AndroidRuntime full stack and causes, native fault signals/tombstone or OS kill; process/activity/last stage + API/ABI/WebView/codec. No user file names/URLs in GitHub or external sharing. If only Java trace from PlaybackLog, distinguish previous/current attempt and incomplete stage.
2. Run isolated Android QA same MP4 H.264/AAC without network, first with AI paused and idle then concurrently. Single attach (which tries to play immediately) vs explicit Смотреть; close/reopen, seek/replay, background and foreground, permission revocation/move. Check first frame AND advancing video; audio evidence separate. If process dies stop and capture. If emu API30 passes, physical API34 async path still unverified.
3. DEX confirmed collection class present yet AAR closure incomplete. See detailed list. Use official dependency graph and full resource merge if stack indicates; fix only actual observed blocker. No guessing. 
4. Ensure durable signing key outside Git; pin expected package and certificate, verify APK hashes and update in isolated previous-version copy. Side-by-side cannot update main. Never delete old app to install a candidate.
 
## 2. Independent regression suite (candidate, actual runtime still pending)
Scripts in [experiments/qa-0121](../experiments/qa-0121/). Host commands from pinned dev checkout (no APK builds):
- `npm test` (confirmed 60/60 + standalone PASS).
- `python3 experiments/qa-0121/apk-verify.py APK` (cryptography dependency, current v2/v3 RSA PKCS1-SHA256 subset); also official apksigner on release pipeline.
- `python3 experiments/qa-0121/apk_inventory.py APK` (readelf; list linkage risks including optional missing refs, not blanket crash assertions).
- `node experiments/qa-0121/backup-audit.mjs /path/to/pinned-dev` (confirmed current empty-target and v2 validation, merge limitation).
- `python3 experiments/qa-0121/make_fixture.py /private/fixture` (FFmpeg and font with Cyrillic; generated H264/AAC test fixture only, no music/source content).
- `python3 experiments/qa-0121/adb_regression.py --serial emulator-5554 --apk /path/0.12.1.apk --sha256 <verifiedhash> --fixtures /private/fixture --out /private/run-01`. Use existing isolated emulator, no data clear; --launch-only for install/UI gate and --reuse ONLY on known test emulator after backup. Logs private. UIAutomator runner may stop on unobserved picker labels; inspect and adapt to actual UI rather than blind taps. Syntax verified; not run on emulator yet. `--open-screen analysis|search|backup` separate checks, see --help; use unique output dir and `--query`, `--backup-file` when needed. These are check-point helpers, not complete native automation.
 
| Gate | Evidence to collect | Acceptance |
|---|---|---|
| Install/update | signed artifact fingerprint, package/version, pm install Success, app opens | no process crash/ANR, previous copy intact |
| UX restore | accessible empty library controls, two QA IDs, duplicate import | counts 2, both flags, locked auto category remains, QA collection; no demo/remote calls |
| Local file | SAF single file + folder full ID, grant after restart; moved/missing case | read access; correct ID, lost state, reselect without losing row |
| Media3 | logcat, attempt first frame, motion, audio, pause/replay/close and app reopen | actual frame progression and audio where track exists, no fatal/ANR. Never infer from command dispatch |
| OCR | generated clip text with two phrases, negative/no text variant | readable phrase(s), no hallucinated text; real noisy bilingual quality separate |
| ASR | approved Russian speech with reference transcript, tone-only control | transcript and WER measured, no speech claimed on tone; no claim other languages |
| Category | actual OCR evidence in fixture, one locked Auto row and multi-topic negative | perfume rule, unknown for no evidence, manual remains |
| Semantic | actual MiniLM vector count AND natural query absent literal terms, rank for expected ID | semantic hit with marker, false positive/negative set; no claim from indexed count |
| Backup | export through SAF, reopen valid JSON, assert exact IDs, flags, locked field, collection, then separate empty profile restore | count/fields match, idempotent repeat; corrupt/truncated rejected, old copy untouched; media files kept separately and reselect; prove with updated volume test |
| Regression | force stop, reboot, resume queue, data survives; new signer/update verification | same state, no duplicates or lost data; physical target platform still required for codec |
 
Statuses: host, emulator API/ABI, physical independently reported. All traces only QA fixtures and redacted excerpts in public repo. Do not label PENDING/UNVERIFIED as PASS. HushFeed frozen and no TikTok requests/network. 
Detailed [independent audit](../research/QA_0121_INDEPENDENT_AUDIT.md).