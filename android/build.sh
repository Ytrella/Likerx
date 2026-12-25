#!/bin/bash
set -euo pipefail
umask 077
: "${ANDROID_JAR:?}" "${BUILD_TOOLS:?}" "${ECJ:?}" "${KEYSTORE:?}" "${STOREPASS:?}"
out="${1:?absolute output .apk outside the repository}"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$work"/{classes,res/drawable,assets}
# Allowlist tracked assets only. Never include test fixtures or local files.
git ls-files -z public | while IFS= read -r -d '' source; do
 case "$source" in
  *.js|*.html|*.css|*.ttf|*.txt|*.png|*.webp|*.mp4|*.webmanifest) cp "$source" "$work/assets/";;
 esac
done
cp android/analysis.js android/share.js android/local.js android/connect.js android/availability.js connect/{dot-contract,engine,bridge,file-source,inbox}.js "$work/assets/"
sed -i 's|</body>|<script src="/local.js"></script><script src="/dot-contract.js"></script><script src="/engine.js"></script><script src="/bridge.js"></script><script src="/file-source.js"></script><script src="/inbox.js"></script><script src="/connect.js"></script><script src="/availability.js"></script><script src="/share.js"></script><script src="/analysis.js"></script></body>|' "$work/assets/index.html"
grep -q 'src="/local.js"' "$work/assets/index.html"
# Same interface. Open the empty, isolated library without seeding sample rows.
sed -i 's/let page=-10,/let page=-3,/' "$work/assets/app.js"
sed -i 's/demo=!records.length/demo=false/g' "$work/assets/intake.js"
sed -i '/const r=records\[i\]$/a\   if(globalThis.lxHidden?.(r))continue' "$work/assets/library.js"
sed -i 's/for(const r of records){if(r.folder/for(const r of records){if(globalThis.lxHidden?.(r))continue;if(r.folder/' "$work/assets/app.js"
sed -i 's/records.filter(r=>r.folder<0)/records.filter(r=>r.folder<0\&\&!globalThis.lxHidden?.(r))/' "$work/assets/studio.js"
cp public/icon192.png "$work/res/drawable/icon.png"
"$BUILD_TOOLS/aapt2" compile --dir "$work/res" -o "$work/res.zip"
"$BUILD_TOOLS/aapt2" link -I "$ANDROID_JAR" --manifest android/AndroidManifest.xml -A "$work/assets" -o "$work/base.apk" "$work/res.zip"
python3 android/ai/prepare.py "${AI_CACHE:?private AI cache directory}" "$work"
deps=("$work"/ai-jars/*.jar "${MEDIA3:?run android/media3.py and set MEDIA3}"/*.jar)
cp3=$(IFS=:;echo "${deps[*]}")
java -jar "$ECJ" -proc:none -source 1.8 -target 1.8 -encoding UTF-8 -classpath "$ANDROID_JAR:$cp3" -d "$work/classes" android/*.java android/ai/*.java
"$BUILD_TOOLS/d8" --min-api 28 --lib "$ANDROID_JAR" --output "$work" "$work/classes/app/likerx/local/"*.class "$work/classes/lab/likerx/tok/"*.class "${deps[@]}"
(cd "$work"; zip -q -r base.apk classes*.dex lib assets/ai)
"$BUILD_TOOLS/zipalign" -f -p 4 "$work/base.apk" "$work/aligned.apk"
"$BUILD_TOOLS/apksigner" sign --ks "$KEYSTORE" --ks-pass env:STOREPASS --v4-signing-enabled false --out "$out" "$work/aligned.apk"
"$BUILD_TOOLS/apksigner" verify --verbose "$out"
"$BUILD_TOOLS/aapt2" dump permissions "$out"
