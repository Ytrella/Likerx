#!/usr/bin/env bash
set -u
cd "$(dirname "$0")"; source env.sh
LOG="$LAB/logs-warm"
mkdir -p "$LOG"
exec > >(tee -a "$LOG/run.log") 2>&1
date -u; free -h; df -h "$LAB"; nproc
[ -f "$ANDROID_USER_HOME/adbkey" ] || adb keygen "$ANDROID_USER_HOME/adbkey" >/dev/null
adb start-server
"$ANDROID_HOME/emulator/emulator" -avd Clean30 -accel off -no-window -gpu software -noaudio -no-snapshot -no-boot-anim -no-metrics -memory 4096 -cores 4 > "$LOG/emulator.log" 2>&1 &
EMU=$!
cleanup(){ if kill -0 "$EMU" 2>/dev/null; then timeout 15 adb emu kill >/dev/null 2>&1 || kill -TERM "$EMU" 2>/dev/null; wait "$EMU" 2>/dev/null; fi; }
trap cleanup EXIT
BOOT=0
for i in $(seq 1 90); do
  if ! kill -0 "$EMU" 2>/dev/null; then echo "EMU EXIT"; tail -40 "$LOG/emulator.log"; exit 1; fi
  dev=$(timeout 8 adb devices | grep -E '^emulator-.*device$' || true)
  boot=$(timeout 8 adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)
  echo "$(date -u +%T) boot=$boot $dev"
  if [[ "$boot" == "1" ]] && timeout 15 adb shell service check package | grep -q found && timeout 15 adb shell service check activity | grep -q found; then BOOT=1; break; fi
  sleep 8
done
[[ "$BOOT" == 1 ]] || { echo "BOOT TIMEOUT"; exit 2; }
adb shell id; adb shell getenforce; adb shell getprop ro.product.cpu.abilist; adb shell getprop ro.build.version.release
# Normal device-level offline operation: do not contact production account or media services.
adb shell cmd connectivity airplane-mode enable
adb shell svc wifi disable
adb shell svc data disable || true
AIR=$(adb shell settings get global airplane_mode_on | tr -d '\r')
WIFI=$(adb shell settings get global wifi_on | tr -d '\r')
echo "airplane=$AIR wifi=$WIFI"
adb shell dumpsys connectivity | grep -i 'Active default network' | head -2 || true
[[ "$AIR" == 1 && "$WIFI" == 0 ]] || { echo "OFFLINE NOT VERIFIED"; exit 3; }
# Require the initialized package service and same PID for 120s without restart.
STABLE=0; LAST=""
for i in $(seq 1 36); do
 PID_NOW=$(timeout 12 adb shell pidof system_server 2>/dev/null | tr -d '\r' || true)
 if [[ -n "$PID_NOW" ]] && timeout 15 adb shell service check package | grep -q found && timeout 15 adb shell service check activity | grep -q found && timeout 15 adb shell pm path android | grep -q package:; then
   if [[ "$PID_NOW" == "$LAST" ]]; then STABLE=$((STABLE+1)); else STABLE=1; fi
 else STABLE=0; fi
 LAST="$PID_NOW"
 echo "$(date -u +%T) pid=$LAST stable_samples=$STABLE"
 [[ "$STABLE" -ge 9 ]] && break
 sleep 15
done
[[ "$STABLE" -ge 9 ]] || { echo "SYSTEM SERVICE NOT STABLE; no install"; timeout 30 adb logcat -d -s Watchdog SystemServer AndroidRuntime > "$LOG/boot_logcat.txt" 2>&1 || true; exit 4; }
# Guest screenshot for verification of actual environment, only clean system UI.
timeout 35 adb exec-out screencap -p > "$LOG/screen-before.png" || true
adb shell cat /proc/meminfo | grep -E 'MemTotal|MemAvailable|SwapFree'
adb shell df -h /data /data/local/tmp
sample(){
 while true; do
  echo "=== $(date -u +%T) ==="
  ps -p "$EMU" -o pid,stat,pcpu,rss,vsz,etime,comm
  test ! -r "/proc/$EMU/io" || grep -E 'read_bytes|write_bytes' "/proc/$EMU/io"
  free -m; cat /proc/loadavg
  timeout 12 adb shell 'cat /proc/meminfo | grep -E "MemAvailable|SwapFree"; ps -A -o PID,NAME | grep -E "system_server|installd|dex2oat|adbd"; top -b -n 1 -m 12; cat /proc/diskstats | tail -10' 2>&1 || true
  sleep 15
 done
}
sample > "$LOG/metrics.txt" 2>&1 & SAMPLER=$!
EXPECTED=1440dacb5f574e5fa2a4d0010914e056543e2667395cad8978a662e0db8cf890
echo 'VERIFY_PREVIOUS_TRANSFER'; date -u
HASH=$(timeout 180 adb shell sha256sum /data/local/tmp/stock.apk 2>/dev/null | awk '{print $1}')
if [[ "$HASH" == "$EXPECTED" ]]; then
 echo "Previous APK verified from guest disk; no repeated transfer"
 PUSH=0
else
 echo 'PUSH_START (file absent or damaged)'; date -u
 time timeout 480 adb push "$LAB/downloads/TikTok-48.3.3-global.apk" /data/local/tmp/stock.apk
 PUSH=$?
fi
echo "PUSH_RC=$PUSH"; date -u
if [[ "$PUSH" == 0 ]]; then
 timeout 20 adb shell stat -c '%s' /data/local/tmp/stock.apk
 timeout 15 adb shell service check package | grep -q found || { echo 'PACKAGE SERVICE LOST BEFORE INSTALL'; kill "$SAMPLER" 2>/dev/null || true; timeout 30 adb logcat -d -s Watchdog SystemServer AndroidRuntime > "$LOG/install_logcat.txt" 2>&1 || true; exit 5; }
 echo 'INSTALL_START'; date -u
 time timeout 720 adb shell pm install /data/local/tmp/stock.apk
 INST=$?
 echo "INSTALL_RC=$INST"; date -u
 timeout 30 adb shell pm path com.zhiliaoapp.musically || true
 if [[ "$INST" == 0 ]]; then
  echo 'STOCK_LAUNCH_START'
  timeout 60 adb shell cmd package resolve-activity --brief com.zhiliaoapp.musically
  timeout 90 adb shell monkey -p com.zhiliaoapp.musically -c android.intent.category.LAUNCHER 1 || true
  sleep 20
  timeout 20 adb shell pidof com.zhiliaoapp.musically
  timeout 30 adb shell dumpsys activity activities | grep -E 'mResumedActivity|ResumedActivity' | head -3
  timeout 30 adb exec-out screencap -p > "$LOG/screen-stock.png" || true
 fi
fi
kill "$SAMPLER" 2>/dev/null || true
timeout 30 adb logcat -d -s PackageManager PackageInstaller installd dex2oat Watchdog SystemServer AndroidRuntime > "$LOG/install_logcat.txt" 2>&1 || true
echo 'EXPERIMENT_END'; date -u
