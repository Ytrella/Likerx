#!/usr/bin/env bash
# Persistent dedicated QA AVD. No erase, user accounts, APK install, or snapshot reset.
set -euo pipefail
umask 077
: "${ANDROID_HOME:?SDK path required}"
export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$ANDROID_HOME/cmdline-tools/latest/bin:$PATH"
export ANDROID_AVD_HOME="${ANDROID_AVD_HOME:-$HOME/.android/avd}"
name=LikerxOffline34
image='system-images;android-34;google_apis;x86_64'
if [[ ! -r /dev/kvm || ! -w /dev/kvm ]]; then
 echo 'BLOCKED: /dev/kvm unavailable. No SDK downloads or software emulation.' >&2
 exit 78
fi
command -v adb >/dev/null
command -v emulator >/dev/null
emulator -accel-check
mkdir -p "$ANDROID_AVD_HOME"
if ! emulator -list-avds | grep -Fx "$name" >/dev/null; then
 [[ -f "$ANDROID_HOME/system-images/android-34/google_apis/x86_64/system.img" ]] || {
    echo "Missing SDK image. Review SDK license before installing $image" >&2; exit 78;
 }
 echo no | avdmanager create avd --name "$name" --package "$image"
fi
export ANDROID_SERIAL=emulator-5564
if ! adb get-state >/dev/null 2>&1; then
 emulator -avd "$name" -port 5564 -no-window -no-audio -no-boot-anim -gpu swiftshader_indirect -accel on -memory 3072 >/dev/null 2>&1 &
fi
timeout 240 adb wait-for-device
[[ $(adb emu avd name | head -1 | tr -d '\r') == "$name" ]] || exit 78
timeout 180 bash -c 'until [[ $(adb shell getprop sys.boot_completed | tr -d "\r") == 1 ]]; do sleep 3; done'
adb shell getprop ro.product.cpu.abilist | grep -q arm64-v8a || { echo 'No ARM64 translation';exit 78; }
echo "Ready. Target only ANDROID_SERIAL=$ANDROID_SERIAL. Install the verified baseline via Dot's QA protocol."
