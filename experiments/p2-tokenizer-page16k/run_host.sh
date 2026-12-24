#!/usr/bin/env bash
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)"; BASE="${BASE:-$H/../p2-android-tokenizer}";: "${ASSETS:?0.3 pinned deps and HF reference gold}" "${KIT:?API36 kit}" "${CARGO_TARGET_DIR:?}"
W="$(mktemp -d)";trap 'rm -rf -- "$W"' EXIT;D="$ASSETS";mkdir "$W/classes"
# Only switch loader, keep independently generated gold and all regression assertions unchanged.
sed 's@System.load(p.resolve("bindings/native/lib/linux-x86_64/cpu/libtokenizers.so").toAbsolutePath().toString())@System.load(new File(System.getenv("JNI_HOST")).getAbsolutePath())@' "$BASE/tests/Host.java" > "$W/Host.java"
export JNI_HOST="$CARGO_TARGET_DIR/release/liblikerx_tokenizer16.so"
java -jar "$KIT/ecj-3.40.0.jar" -11 -nowarn -proc:none -cp "$D/ort-jvm.jar" -d "$W/classes" "$H"/src/lab/likerx/tok/*.java "$BASE"/src/lab/likerx/tok/{LocalEncoder,Proof}.java "$W/Host.java"
java -cp "$W/classes:$D/ort-jvm.jar" lab.likerx.tok.Host "$D"
