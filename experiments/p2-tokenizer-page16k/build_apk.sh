#!/usr/bin/env bash
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)";BASE="${BASE:-$H/../p2-android-tokenizer}"
: "${KIT:?}" "${CARGO_TARGET_DIR:?}" "${ASSETS:?same pinned model resources as TextLab03}" "${OUT_DIR:?absolute paths}"
D="$ASSETS";BT="$KIT/android-16";AJ="$KIT/android-36/android.jar";W="$(mktemp -d)";chmod 700 "$W";trap 'rm -rf -- "$W"' EXIT
mkdir -p "$W"/{a,src,classes,dex,assets/notices,bin/lib/arm64-v8a} "$OUT_DIR"
(cd "$D" && echo '82048d1f462218adae4ba76477089ab0ba76093d84f733540066db1a8ba6b827  ort.aar'|sha256sum -c - && echo '2c3387be76557bd40970cec13153b3bbf80407865484b209e655e5e4729076b8  tokenizer.json'|sha256sum -c -)
(cd "$W/a" && unzip -qo "$D/ort.aar" classes.jar 'jni/arm64-v8a/*')
cp "$W"/a/jni/arm64-v8a/*.so "$W/bin/lib/arm64-v8a/";cp "$CARGO_TARGET_DIR/aarch64-linux-android/release/liblikerx_tokenizer16.so" "$W/bin/lib/arm64-v8a/"
cp "$D/tokenizer.json" "$D"/gold/{tokens,vectors}.bin "$W/assets/";cp "$D"/notices/{ORT-LICENSE.txt,ORT-third-party.txt,HF-LICENSE.txt,MiniLM-MODEL-CARD.txt} "$W/assets/notices/"
python3 "$H/notices.py" "$W/assets/notices/rust";cp "$W/assets/notices/rust/SBOM.json" "$OUT_DIR/SBOM.json"
cp "$BASE"/src/lab/likerx/tok/{Proof,LocalEncoder}.java "$W/src/";cp "$H"/src/lab/likerx/tok/*.java "$W/src/"
python3 - "$BASE/src/lab/likerx/tok/TextLab.java" "$W/src/TextLab.java" <<'PY'
import sys
from pathlib import Path
s=Path(sys.argv[1]).read_text()
changes={'Text Lab 0.3':'Page16 Lab 0.4','Os.sysconf(OsConstants._SC_PAGESIZE)>4096':'Os.sysconf(OsConstants._SC_PAGESIZE)!=4096 && Os.sysconf(OsConstants._SC_PAGESIZE)!=16384','System.loadLibrary("c++_shared");System.loadLibrary("djl_tokenizer");':'System.loadLibrary("likerx_tokenizer16");','Нативный токенизатор этого R&D-пакета рассчитан на 4 KiB pages, для этого устройства нужен другой билд.':'Неизвестный page size: поддерживаются только 4 KiB или 16 KiB в этом стенде.'}
for a,b in changes.items():
 assert a in s,a;s=s.replace(a,b)
Path(sys.argv[2]).write_text(s)
PY
# New backend revision is distinct for cache isolation; never mix 0.3 and 0.4 output without explicit equivalence gate.
sed -i 's/djl-0.33.0;ort-1.23.2/hf-rust-0.21.4-jni16-v1;ort-1.23.2/g' "$W/src/LocalEncoder.java"
"$BT/aapt2" link -I "$AJ" --manifest "$H/AndroidManifest.xml" -A "$W/assets" -o "$W/base.apk"
java -jar "$KIT/ecj-3.40.0.jar" -1.8 -nowarn -proc:none -bootclasspath "$AJ:$BT/core-lambda-stubs.jar" -cp "$W/a/classes.jar" -d "$W/classes" "$W"/src/*.java
(cd "$W/classes" && zip -qr "$W/app.jar" .);"$BT/d8" --min-api 28 --lib "$AJ" --output "$W/dex" "$W/app.jar" "$W/a/classes.jar"
(cd "$W/dex" && zip -q "$W/base.apk" classes.dex);(cd "$W/bin" && zip -q -0 "$W/base.apk" lib/arm64-v8a/*.so)
"$BT/zipalign" -f -P 16 4 "$W/base.apk" "$W/aligned.apk";export LAB_PASS="$(python3 -c 'import secrets;print(secrets.token_hex(18))')";keytool -genkeypair -alias lab -dname 'CN=Likerx Page16 Lab' -keyalg RSA -keysize 3072 -validity 3650 -storepass:env LAB_PASS -keypass:env LAB_PASS -keystore "$W/lab.p12" >/dev/null
OUT="$OUT_DIR/Likerx-Page16-Lab-04.apk";"$BT/apksigner" sign --ks "$W/lab.p12" --ks-pass env:LAB_PASS --v4-signing-enabled false --out "$OUT" "$W/aligned.apk"
"$BT/apksigner" verify --verbose "$OUT";"$BT/zipalign" -c -P 16 4 "$OUT";"$BT/aapt2" dump permissions "$OUT";python3 "$BASE/check_launcher.py" "$BT/aapt2" "$OUT"
python3 "$H/elf_audit.py" "$OUT" > "$OUT_DIR/elf-report.json";sha256sum "$OUT";wc -c "$OUT"
