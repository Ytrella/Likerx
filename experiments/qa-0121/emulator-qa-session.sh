#!/usr/bin/env bash
set -u
cd "$(dirname "$0")"; source emulator-env.sh
LOG="$LAB/logs"; mkdir -p "$LOG"
date -u; free -m; df -h "$LAB"
[ -f "$ANDROID_USER_HOME/adbkey" ] || adb keygen "$ANDROID_USER_HOME/adbkey" >/dev/null
adb start-server
"$ANDROID_HOME/emulator/emulator" -avd QA30 -accel off -no-window -gpu software -noaudio -no-snapshot -no-boot-anim -no-metrics -memory 4096 -cores "${QA_CORES:-4}" > "$LOG/emulator.log" 2>&1 &
EMU=$!; export EMU LOG
cleanup(){ if kill -0 "$EMU" 2>/dev/null; then timeout 25 adb emu kill >/dev/null 2>&1||kill -TERM "$EMU" 2>/dev/null; wait "$EMU" 2>/dev/null; fi; }
trap cleanup EXIT
BOOT=0; LAST=""; STABLE=0
for i in $(seq 1 95); do
 if ! kill -0 "$EMU" 2>/dev/null;then echo "EMU EXIT";tail -30 "$LOG/emulator.log";exit 1;fi
 boot=$(timeout 8 adb shell getprop sys.boot_completed 2>/dev/null|tr -d '\r'||true)
 if [[ "$boot" == 1 ]]; then
  PID_NOW=$(timeout 12 adb shell pidof system_server 2>/dev/null|tr -d '\r'||true)
  if [[ -n "$PID_NOW" ]] && timeout 15 adb shell service check package|grep -q found && timeout 15 adb shell service check activity|grep -q found && timeout 15 adb shell pm path android | grep -q package:; then
   if [[ "$PID_NOW" == "$LAST" ]];then STABLE=$((STABLE+1));else STABLE=1;fi
  else STABLE=0; fi
  LAST="$PID_NOW"
 fi
 echo "$(date -u +%T) boot=$boot pid=$LAST stable=$STABLE"
 if [[ "$STABLE" -ge 9 ]];then BOOT=1;break;fi
 sleep 12
done
[[ "$BOOT" == 1 ]] || { echo "SYSTEM SERVICE NOT STABLE; no install"; timeout 25 adb logcat -d -s Watchdog SystemServer AndroidRuntime > "$LOG/boot_logcat.txt" 2>&1||true;exit 2; }
adb shell id; adb shell getenforce; adb shell getprop ro.product.cpu.abilist; adb shell getprop ro.build.version.release
adb shell cmd connectivity airplane-mode enable
adb shell svc wifi disable
AIR=$(adb shell settings get global airplane_mode_on|tr -d '\r');WIFI=$(adb shell settings get global wifi_on|tr -d '\r')
echo "airplane=$AIR wifi=$WIFI"; adb shell dumpsys connectivity | grep -i 'Active default network' | head -2 || true
[[ "$AIR" == 1 && "$WIFI" == 0 ]] || { echo "OFFLINE NOT VERIFIED";exit 3; }
adb shell dumpsys connectivity | grep -q 'Active default network: none' || exit 3
adb logcat -v threadtime -T 1 > "$LOG/logcat-private.txt" 2>&1 & LP=$!; export LP
timeout 35 adb exec-out screencap -p > "$LOG/boot.png" || true
echo QA_READY
echo "Running interactive shell; type exit to stop emulator."
bash --noprofile --norc -i
kill "$LP" 2>/dev/null||true
