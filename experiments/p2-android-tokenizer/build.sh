#!/usr/bin/env bash
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)"
: "${KIT:?directory android-36, android-16, ecj-3.40.0.jar}" "${ASSETS:?offline deps, notices/, gold/}" "${OUT_DIR:?absolute output folder}"
D="$ASSETS";BT="$KIT/android-16";AJ="$KIT/android-36/android.jar";ECJ="$KIT/ecj-3.40.0.jar";W="$(mktemp -d)";trap 'rm -rf -- "$W"' EXIT;mkdir -p "$W"/{abi,bindings,classes,dex,assets,bin/lib/arm64-v8a} "$OUT_DIR"
(cd "$D" && sha256sum -c "$H/DEPENDENCIES.sha256")
(cd "$W/bindings" && unzip -q "$D/tk33.jar" ai/djl/huggingface/tokenizers/jni/TokenizersLibrary.class ai/djl/huggingface/tokenizers/jni/CharSpan.class && zip -q -r "$W/binding.jar" ai)
(cd "$W/abi" && unzip -qo "$D/ort.aar" classes.jar 'jni/arm64-v8a/*' && unzip -qo "$D/tk33.aar" jni/arm64-v8a/libdjl_tokenizer.so && unzip -qo "$D/fbjni.aar" jni/arm64-v8a/libc++_shared.so)
cp "$W"/abi/jni/arm64-v8a/*.so "$W/bin/lib/arm64-v8a/"
cp "$D/tokenizer.json" "$D"/gold/{tokens,vectors}.bin "$W/assets/";cp -r "$D/notices" "$W/assets/";cp "$H/ATTRIBUTIONS.md" "$W/assets/"
"$BT/aapt2" link -I "$AJ" --manifest "$H/AndroidManifest.xml" -A "$W/assets" -o "$W/base.apk"
java -jar "$ECJ" -1.8 -nowarn -proc:none -bootclasspath "$AJ:$BT/core-lambda-stubs.jar" -cp "$W/binding.jar:$W/abi/classes.jar" -d "$W/classes" "$H"/src/lab/likerx/tok/*.java
(cd "$W/classes" && zip -qr "$W/app.jar" .);"$BT/d8" --min-api 28 --lib "$AJ" --output "$W/dex" "$W/app.jar" "$W/binding.jar" "$W/abi/classes.jar"
(cd "$W/dex" && zip -q "$W/base.apk" classes.dex);(cd "$W/bin" && zip -q -9 -r "$W/base.apk" lib)
"$BT/zipalign" -f -P 16 4 "$W/base.apk" "$W/aligned.apk"
export LAB_PASS="$(python3 -c 'import secrets;print(secrets.token_hex(18))')";keytool -genkeypair -alias lab -dname 'CN=Likerx Text Lab' -keyalg RSA -keysize 3072 -validity 3650 -storepass:env LAB_PASS -keypass:env LAB_PASS -keystore "$W/lab.p12" >/dev/null
OUT="$OUT_DIR/Likerx-Text-Lab-03.apk";"$BT/apksigner" sign --ks "$W/lab.p12" --ks-pass env:LAB_PASS --v4-signing-enabled false --out "$OUT" "$W/aligned.apk"
"$BT/apksigner" verify --verbose "$OUT";"$BT/zipalign" -c -P 16 4 "$OUT";"$BT/aapt2" dump permissions "$OUT";python3 "$H/check_launcher.py" "$BT/aapt2" "$OUT"
sha256sum "$OUT";wc -c "$OUT"
