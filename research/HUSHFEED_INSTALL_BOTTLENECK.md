# HushFeed: instrumented stock APK installation (25.12.2026)
 
## Scope
Founder approved one-time recovery at 10:40 MSK after cloud lost files. 45-minute overall stage from 10:36 MSK. No account login, no network for stock TikTok, no disabling verification/SELinux/Watchdog, no paid resources, no Astra; no intervention in application code. Only HushFeed research. 
 
## Restoration
| Asset | Bytes | Digest verified against prior record |
|---|---:|---|
| TikTok 48.3.3 Global | 485042032 | SHA256 1440dacb5f574e5fa2a4d0010914e056543e2667395cad8978a662e0db8cf890 |
| HushFeed 0.90.0 MPP | 13379610 | SHA256 d6966626f59a1024018edb568d496ef097a1ad25ba6cb83a05d5dd82db126eb6 |
| Google emulator 37.3.10 | 350068887 | SHA1 5f7314368fc6c05c937f6991bb4106214dc389e7 |
| platform-tools 37.0.3 | 9571024 | SHA1 e1579b288a7ae4e9bc28dedec6a154d78b3c04ed |
| Google APIs x86_64 Android 11 API30 r16 | 1438186618 | SHA1 6ae21030eaadc041078444d3798e4b399f3e787d |
All exact checks passed. Stock APK identity corresponds to previously verified v3 signature. Four smaller files were saved to owner's private files with byte sizes and successful receipts. Previously saved Morphe Desktop 2.8.0 CLI remains available privately (version/help verified in preceding stage). Android system image could not be uploaded: explicit 536870912-byte limit, no workaround attempted. AVD disks preserved locally (including separate sparse copy before warm run); permanence across cloud reprovisioning not guaranteed. Manager APK was not needed for CLI and not re-downloaded. No MPP executed.
 
## Method
Host x86_64, 9 CPUs, 9.7 GiB RAM, 19 GB initial free space, /dev/kvm absent. Google APIs API30, 4 guest vCPU, 4096 MiB, software GPU, TCG, normal SELinux Enforcing, shell uid 2000, offline before stock operation: airplane=1, wifi=0, Active default network none. Scripts in [experiments](../experiments/hushfeed-install-diagnostics/). Install only original verified APK. Separate transfer and pm install time; sample host QEMU RSS/cumulative CPU/io, guest MemAvailable, top, system_server/installd/dex2oat. Guest /proc/diskstats denied (not bypassed). Logs use guest time +1h versus UTC run log, so compare relative intervals, not absolute timestamps. 
 
## Cold run (07:43:48–07:52:46 UTC)
- Boot completion 347482 ms (guest Android 11, ABI includes ARM translation).
- system_server PID543, guest MemAvailable 3363948 KiB, /data 5.6G available. Push 485042032 bytes at 5.0 MB/s, 93.431 s transfer or 95.957 s wall. Verified destination length. 
- During transfer system_server disappeared; ADB and installd alive. Log evidence: `*** WATCHDOG KILLING SYSTEM PROCESS: Blocked in handler on foreground thread (android.fg)`; stack `PackageManagerService.getApplicationInfoInternal` waiting to lock during `PermissionPolicyService.synchronizePackagePermissionsAndAppOpsForUser`; `*** GOODBYE!`, DeadSystemException. Later PID2454 begins system startup. 
- `pm install`: RC20, 0.986 s, `cmd: Can't find service: package`; no actual install. This is system service loss, not transfer failure or ADB timeout. No OOM evidence; four samples guest MemAvailable 3333548–3617420 KiB, host min available 4659 MiB. Guest sampled iow 0%.
 
## Changed condition: already initialized disk, stability gate (07:53:16–08:17:04 UTC)
- Preserved first disk before warm boot. Boot completed roughly 232 s; PID529 stable across nine samples from 07:57:49 to 08:01:13, package/activity available and pm path android checked. Real guest screenshot shows System UI isn't responding while Android is on launcher; not a stock TikTok screenshot.
- Previous guest APK SHA256 matched, ~177 s for verification, no repeated push.
- Install started 08:04:31 UTC, no success within 720 s (RC124 at 08:16:31). `pm path com.zhiliaoapp.musically` returned a base.apk location; package files registered, but install completion/launch cannot be declared. The launch was correctly not performed on uncertain install.
- 36 samples overall; dex2oat32 observed in 17, command line shows `--compiler-filter=speed-profile --compilation-reason=install` for TikTok. As late as 08:16:27 the dex2oat process was still observed. Guest RAM available 2985848–3141072 KiB, swap free about 3 GB, host min available 3612 MiB; guest sampled I/O wait 0–5%. QEMU CPU average around 118–137% of one host core across sampled lifetime, not exhaustion of all host CPUs; high guest system_server CPU observed (up to 240% on individual sample). No measured sustained disk wait or RAM exhaustion; emulated single-thread/guest execution throughput and framework contention are consistent with limits, precise underlying lock holder not established. 
- Graceful emulator stop, preserved Android disk. No system protections changed. No third repeat, no patched build or video claims. Stage elapsed ~41 minutes from 10:36 MSK.
 
## Conclusion / next decision
Confirmed: correct artifacts restored; Linux Morphe CLI runs; cold Android system service Watchdog crash; initialized image reaches genuine ART compilation but not confirmed completion in 12 min. Neither APK launch nor HushFeed nor 1/10 permitted videos have been tested. Stop the non-KVM environment experiment as requested. Further controlled tests only with genuinely faster hardware-backed Android or a separately approved device, and a verified permission-respecting build/source. Do not select patches that bypass creator download settings or access controls. Conclude no automatic sync or video acquisition mechanism demonstrated. No Astra tasks.
 
Prior evidence: [CLI recovery](HUSHFEED_CLI_RECOVERY.md), [stock APK audit](HUSHFEED_STOCK_APK_COMPATIBILITY.md), [HushFeed audit](HUSHFEED_DEEP_AUDIT.md).
