#!/usr/bin/env bash
# No APK generated. Keep private inputs and diagnostic buffers outside the repo.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
node build.mjs
node --test tests/*.test.mjs
for f in android/*.js; do node --check "$f"; done
bash -n android/build.sh
bash -n android/signing.sh
python3 tests/crash-check.py
if [[ $# == 0 ]]; then
 echo 'Host checks only. Android dependencies and private archive were not exercised.'
 exit 0
fi
[[ $# == 3 ]] || { echo 'usage: BASE_APK OLD_APK PRIVATE_JSON'; exit 2; }
: "${ANDROID_JAR:?}" "${MEDIA3:?}" "${ECJ:?}" "${AI_JARS:?}" "${APKSIGNER_JAR:?}"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
java -jar "$APKSIGNER_JAR" verify --print-certs "$1"
python3 tests/dex-player.py --baseline "$1"
python3 android/media3.py "$MEDIA3" "$work/media"
# Isolated static library. No application, DEX, keys or APK are produced.
echo '<manifest package="test.resources"/>' > "$work/AndroidManifest.xml"
"$BUILD_TOOLS/aapt2" link --static-lib -I "$ANDROID_JAR" --manifest "$work/AndroidManifest.xml" --java "$work/gen" --extra-packages "$(cat "$work/media/packages")" -o "$work/resources.ap_" "$work/media"/*.zip
mapfile -t resources < <(find "$work/gen" -name R.java)
deps=("$work"/media/jars/*.jar "$AI_JARS"/*.jar)
cp3=$(IFS=:;echo "${deps[*]}")
java -jar "$ECJ" -1.8 -proc:none -encoding UTF-8 -classpath "$ANDROID_JAR:$cp3" -d "$work" android/*.java android/ai/*.java tests/Mp4BatchCheck.java "${resources[@]}"
python3 tests/dex-player.py "$work" "${deps[@]}"
python3 - "$3" <<'PY' | java -cp "$work" app.likerx.local.Mp4BatchCheck public/clip0.mp4 public/clip1.mp4 870ac2f730edf29e6570d96843ca3ba3e15a79e05f52fddd2f01a0bca8808a98
import json,sys
ids=list(dict.fromkeys(r['id'] for r in json.load(open(sys.argv[1]))['rows'] if r['id'].isdigit()))
assert len(ids)>=2
print(*ids[:2],sep='\n')
PY
node tests/connect-apk.mjs "$1" --mp4 "$2" "$3" --source-ui
