#!/usr/bin/env bash
set -euo pipefail
H=$(cd "$(dirname "$0")" && pwd); P=$(dirname "$H"); T=${TOK_SRC:-"$P/p2-android-tokenizer"}; Q=${QUEUE_SRC:-"$P/p2-durable-embedding-queue"}; : "${KIT:?local SDK directory}" "${ASSETS:?cached verified dependencies}" "${OUT_DIR:?output directory}"
BT=$KIT/android-16; AJ=$KIT/android-36/android.jar; ECJ=$KIT/ecj-3.40.0.jar
W=$(mktemp -d);trap 'rm -rf -- "$W"' EXIT
mkdir -p "$W"/{abi,bindings,classes,dex,assets,bin/lib/arm64-v8a} "$OUT_DIR"
(cd "$ASSETS" && sha256sum -c "$T/DEPENDENCIES.sha256")
(cd "$T/src/lab/likerx/tok" && echo '3eb0dc789686f8c5e300f84a79e68e48396384d7d280b6b056863746fec094e0  LocalEncoder.java' | sha256sum -c - && echo '863309f55056af1fe42f2b79509a24309575dc0b47f0b55579469112c91b2ff1  LocalTokenizer.java'|sha256sum -c -)
(cd "$Q/assets" && echo '28dc6380427750a8d21730906f410229f62ee3dd792d551a48eca58745cc8f23  queue.properties' | sha256sum -c -)
(cd "$W/bindings" && unzip -q "$ASSETS/tk33.jar" ai/djl/huggingface/tokenizers/jni/TokenizersLibrary.class ai/djl/huggingface/tokenizers/jni/CharSpan.class && zip -qr "$W/binding.jar" ai)
(cd "$W/abi" && unzip -qo "$ASSETS/ort.aar" classes.jar 'jni/arm64-v8a/*' && unzip -qo "$ASSETS/tk33.aar" jni/arm64-v8a/libdjl_tokenizer.so && unzip -qo "$ASSETS/fbjni.aar" jni/arm64-v8a/libc++_shared.so)
cp "$W"/abi/jni/arm64-v8a/*.so "$W/bin/lib/arm64-v8a/";cp "$ASSETS/tokenizer.json" "$Q/assets/queue.properties" "$W/assets/"
cp -r "$ASSETS/notices" "$W/assets/";cp "$T/ATTRIBUTIONS.md" "$W/assets/";cp "$H/NOTICE.md" "$W/assets/"
"$BT/aapt2" link -I "$AJ" --manifest "$H/AndroidManifest.xml" -A "$W/assets" -o "$W/base.apk"
java -jar "$ECJ" -1.8 -nowarn -proc:none -bootclasspath "$AJ:$BT/core-lambda-stubs.jar" -cp "$W/binding.jar:$W/abi/classes.jar" -d "$W/classes" "$T"/src/lab/likerx/tok/{LocalTokenizer,LocalEncoder}.java "$H"/src/lab/connect/realqueue/*.java
(cd "$W/classes" && zip -qr "$W/app.jar" .);"$BT/d8" --min-api 29 --lib "$AJ" --output "$W/dex" "$W/app.jar" "$W/binding.jar" "$W/abi/classes.jar"
(cd "$W/dex" && zip -q "$W/base.apk" classes.dex);(cd "$W/bin" && zip -q -9 -r "$W/base.apk" lib)
"$BT/zipalign" -f -P 16 4 "$W/base.apk" "$W/aligned.apk"
export LAB_PASS="$(python3 -c 'import secrets;print(secrets.token_hex(20))')";keytool -genkeypair -alias lab -dname 'CN=Likerx ORT Queue Lab' -keyalg RSA -keysize 3072 -validity 3650 -storepass:env LAB_PASS -keypass:env LAB_PASS -keystore "$W/lab.p12" >/dev/null
OUT="$OUT_DIR/Likerx-Real-ORT-Queue-01.apk";"$BT/apksigner" sign --ks "$W/lab.p12" --ks-pass env:LAB_PASS --v4-signing-enabled false --out "$OUT" "$W/aligned.apk"
"$BT/apksigner" verify --verbose "$OUT";"$BT/zipalign" -c -P 16 4 "$OUT";"$BT/aapt2" dump permissions "$OUT"
python3 "$H/tests/check_apk.py" "$OUT" "$BT" "$Q/assets/queue.properties"
sha256sum "$OUT";wc -c "$OUT"

