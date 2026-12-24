#!/usr/bin/env bash
# Inputs from pinned official artifacts. Sign only a temporary lab package.
set -euo pipefail
: "${ANDROID_JAR:?}" "${BUILD_TOOLS:?}" "${ECJ:?}" "${ORT_AAR:?}" "${ORT_LICENSE:?}" "${ORT_NOTICES:?}" "${OUT_DIR:?}"
H="$(cd "$(dirname "$0")" && pwd)"; W="$(mktemp -d)"; chmod 700 "$W"; trap 'rm -rf -- "$W"' EXIT
[[ "$(sha256sum "$ORT_AAR" | cut -d' ' -f1)" == "82048d1f462218adae4ba76477089ab0ba76093d84f733540066db1a8ba6b827" ]]
mkdir -p "$W/a" "$W/classes" "$W/dex" "$W/host" "$W/assets" "$W/jni/lib/arm64-v8a" "$OUT_DIR"
(cd "$W/a" && unzip -q "$ORT_AAR" classes.jar 'jni/arm64-v8a/*')
cp "$H/assets/fixtures.json" "$W/assets/";cp "$ORT_LICENSE" "$W/assets/ORT-LICENSE.txt";cp "$ORT_NOTICES" "$W/assets/ORT-THIRD-PARTY-NOTICES.txt"
cp "$W"/a/jni/arm64-v8a/*.so "$W/jni/lib/arm64-v8a/"
java -jar "$ECJ" -11 -d "$W/host" "$H/src/lab/likerx/ai/Maths.java" "$H/tests/MathTest.java"
java -cp "$W/host" lab.likerx.ai.MathTest
"$BUILD_TOOLS/aapt2" link -I "$ANDROID_JAR" --manifest "$H/AndroidManifest.xml" -A "$W/assets" -o "$W/base.apk"
java -jar "$ECJ" -1.8 -nowarn -bootclasspath "$ANDROID_JAR:$BUILD_TOOLS/core-lambda-stubs.jar" -cp "$W/a/classes.jar" -d "$W/classes" "$H"/src/lab/likerx/ai/*.java
(cd "$W/classes" && zip -q -r "$W/classes.jar" .)
"$BUILD_TOOLS/d8" --min-api 26 --lib "$ANDROID_JAR" --output "$W/dex" "$W/classes.jar" "$W/a/classes.jar"
(cd "$W/dex" && zip -q "$W/base.apk" classes.dex)
(cd "$W/jni" && zip -q -9 -r "$W/base.apk" lib)
"$BUILD_TOOLS/zipalign" -f -P 16 4 "$W/base.apk" "$W/aligned.apk"
export LAB_STORE_PASS="$(python3 -c 'import secrets;print(secrets.token_hex(18))')"
keytool -genkeypair -alias probe -dname 'CN=Likerx Offline AI Lab' -keyalg RSA -keysize 3072 -validity 3650 -storepass:env LAB_STORE_PASS -keypass:env LAB_STORE_PASS -keystore "$W/key.p12" >/dev/null
OUT="$OUT_DIR/Likerx-AI-Lab-01.apk"
"$BUILD_TOOLS/apksigner" sign --ks "$W/key.p12" --ks-pass env:LAB_STORE_PASS --v4-signing-enabled false --out "$OUT" "$W/aligned.apk"
"$BUILD_TOOLS/apksigner" verify --verbose "$OUT";"$BUILD_TOOLS/zipalign" -c -P 16 4 "$OUT";"$BUILD_TOOLS/aapt2" dump permissions "$OUT";sha256sum "$OUT";wc -c "$OUT"
