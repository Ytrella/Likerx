#!/usr/bin/env bash
# Research-only build. OUT_DIR must exist and must be outside the source tree.
set -euo pipefail
: "${ANDROID_JAR:?android.jar API 36}" "${BUILD_TOOLS:?SDK build-tools 36 directory}" "${ECJ:?Eclipse ECJ 3.40.0 jar}" "${OUT_DIR:?absolute output directory}"
HERE="$(cd "$(dirname "$0")" && pwd)"; WORK="$(mktemp -d)"; chmod 700 "$WORK"; trap 'rm -rf -- "$WORK"' EXIT
OUT="$OUT_DIR/Likerx-Media-Probe-01.apk"; cd "$HERE"; mkdir "$WORK/classes" "$WORK/dex" "$WORK/host"
java -jar "$ECJ" -11 -d "$WORK/host" src/lab/connect/mediaprobe/Route.java tests/RouteTest.java
java -cp "$WORK/host" lab.connect.mediaprobe.RouteTest; python3 tests/audit.py
"$BUILD_TOOLS/aapt2" link -I "$ANDROID_JAR" --manifest AndroidManifest.xml -o "$WORK/base.apk"
java -jar "$ECJ" -1.8 -nowarn -bootclasspath "$ANDROID_JAR:$BUILD_TOOLS/core-lambda-stubs.jar" -d "$WORK/classes" src/lab/connect/mediaprobe/*.java
(cd "$WORK/classes" && zip -q -r "$WORK/classes.jar" .); "$BUILD_TOOLS/d8" --min-api 26 --lib "$ANDROID_JAR" --output "$WORK/dex" "$WORK/classes.jar"
(cd "$WORK/dex" && zip -q "$WORK/base.apk" classes.dex); "$BUILD_TOOLS/zipalign" -f -p 4 "$WORK/base.apk" "$WORK/aligned.apk"
export LAB_STORE_PASS="$(python3 -c 'import secrets;print(secrets.token_hex(18))')"
keytool -genkeypair -alias probe -dname 'CN=Likerx Offline Media Research' -keyalg RSA -keysize 3072 -validity 3650 -storepass:env LAB_STORE_PASS -keypass:env LAB_STORE_PASS -keystore "$WORK/temporary.p12" >/dev/null
"$BUILD_TOOLS/apksigner" sign --ks "$WORK/temporary.p12" --ks-pass env:LAB_STORE_PASS --v4-signing-enabled false --out "$OUT" "$WORK/aligned.apk"
"$BUILD_TOOLS/apksigner" verify --verbose "$OUT"; "$BUILD_TOOLS/zipalign" -c -p 4 "$OUT"; "$BUILD_TOOLS/aapt2" dump permissions "$OUT"; sha256sum "$OUT"
