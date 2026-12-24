#!/usr/bin/env bash
set -euo pipefail
: "${ANDROID_JAR:?API36 android.jar}" "${BUILD_TOOLS:?SDK build-tools 36}" "${ECJ:?ECJ 3.40.0 jar}" "${OUT_DIR:?absolute output directory}"
HERE="$(cd "$(dirname "$0")" && pwd)"; WORK="$(mktemp -d)"; chmod 700 "$WORK"; trap 'rm -rf -- "$WORK"' EXIT
OUT="$OUT_DIR/Likerx-Share-Inbox-02.apk"; cd "$HERE"; mkdir "$WORK/classes" "$WORK/dex"
"$BUILD_TOOLS/aapt2" link -I "$ANDROID_JAR" --manifest AndroidManifest.xml -o "$WORK/base.apk"
java -jar "$ECJ" -1.8 -nowarn -bootclasspath "$ANDROID_JAR:$BUILD_TOOLS/core-lambda-stubs.jar" -d "$WORK/classes" src/lab/connect/shareinbox/*.java
(cd "$WORK/classes" && zip -q -r "$WORK/classes.jar" .); "$BUILD_TOOLS/d8" --min-api 30 --lib "$ANDROID_JAR" --output "$WORK/dex" "$WORK/classes.jar"
(cd "$WORK/dex" && zip -q "$WORK/base.apk" classes.dex); "$BUILD_TOOLS/zipalign" -f -p 4 "$WORK/base.apk" "$WORK/aligned.apk"
export LAB_STORE_PASS="$(python3 -c 'import secrets;print(secrets.token_hex(18))')"
keytool -genkeypair -alias probe -dname 'CN=Likerx Share Inbox Research' -keyalg RSA -keysize 3072 -validity 3650 -storepass:env LAB_STORE_PASS -keypass:env LAB_STORE_PASS -keystore "$WORK/temporary.p12" >/dev/null
"$BUILD_TOOLS/apksigner" sign --ks "$WORK/temporary.p12" --ks-pass env:LAB_STORE_PASS --v4-signing-enabled false --out "$OUT" "$WORK/aligned.apk"
"$BUILD_TOOLS/apksigner" verify --verbose "$OUT"; "$BUILD_TOOLS/zipalign" -c -p 4 "$OUT"; "$BUILD_TOOLS/aapt2" dump permissions "$OUT"; "$BUILD_TOOLS/aapt2" dump badging "$OUT" | head -15; sha256sum "$OUT"; stat -c '%s bytes' "$OUT"
