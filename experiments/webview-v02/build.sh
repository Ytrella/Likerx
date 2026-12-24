#!/usr/bin/env bash
# Usage: ANDROID_JAR=... BUILD_TOOLS=... ECJ=... bash build.sh
set -euo pipefail
: "${ANDROID_JAR:?SDK platform android.jar required}" "${BUILD_TOOLS:?SDK build-tools 36 directory required}" "${ECJ:?Eclipse ECJ 3.40.0 jar required}"
HERE="$(cd "$(dirname "$0")" && pwd)"; WORK="$(mktemp -d)"; cd "$HERE"
mkdir "$WORK/classes" "$WORK/dex"
"$BUILD_TOOLS/aapt2" link -I "$ANDROID_JAR" --manifest AndroidManifest.xml -A assets -o "$WORK/base.apk"
java -jar "$ECJ" -1.8 -nowarn -bootclasspath "$ANDROID_JAR:$BUILD_TOOLS/core-lambda-stubs.jar" -d "$WORK/classes" src/lab/connect/diag/MainActivity.java
(cd "$WORK/classes" && zip -q -r "$WORK/classes.jar" .)
"$BUILD_TOOLS/d8" --min-api 26 --lib "$ANDROID_JAR" --output "$WORK/dex" "$WORK/classes.jar"
(cd "$WORK/dex" && zip -q "$WORK/base.apk" classes.dex)
"$BUILD_TOOLS/zipalign" -f -p 4 "$WORK/base.apk" "$WORK/aligned.apk"
# One-package research key. Generated locally; never published in an archive. Custom build gets a different signer.
mkdir -m 700 "$WORK/sign"; export LAB_STORE_PASS="$(python3 -c 'import secrets;print(secrets.token_hex(18))')"
keytool -genkeypair -alias diag -dname 'CN=Connect Local Diagnostic Research' -keyalg RSA -keysize 3072 -validity 3650 -storepass:env LAB_STORE_PASS -keypass:env LAB_STORE_PASS -keystore "$WORK/sign/lab.p12" >/dev/null
"$BUILD_TOOLS/apksigner" sign --ks "$WORK/sign/lab.p12" --ks-pass env:LAB_STORE_PASS --v4-signing-enabled false --out Connect-WebView-Diagnostic-02.apk "$WORK/aligned.apk"
"$BUILD_TOOLS/apksigner" verify --verbose --print-certs Connect-WebView-Diagnostic-02.apk
"$BUILD_TOOLS/zipalign" -c -p 4 Connect-WebView-Diagnostic-02.apk
"$BUILD_TOOLS/aapt2" dump permissions Connect-WebView-Diagnostic-02.apk
sha256sum Connect-WebView-Diagnostic-02.apk
