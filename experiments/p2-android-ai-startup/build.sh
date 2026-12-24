#!/usr/bin/env bash
# Exact inference code from AI Lab 01; change launcher and use a side-by-side application ID.
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)"; AI_SRC="${AI_SRC:-$H/../p2-android-ai}"; : "${OUT_DIR:?absolute output directory}"
ORIGINAL_OUT="$OUT_DIR"; W="$(mktemp -d)"; chmod 700 "$W"; trap 'rm -rf -- "$W"' EXIT
mkdir -p "$W/src/lab/likerx/ai" "$W/tests" "$W/assets" "$W/out" "$ORIGINAL_OUT"
cp "$AI_SRC/build.sh" "$W/build-base.sh"; cp "$AI_SRC"/src/lab/likerx/ai/*.java "$W/src/lab/likerx/ai/"
sed -i 's/Likerx AI Lab 0\.1/Likerx AI Lab 0.2/g' "$W/src/lab/likerx/ai/LabActivity.java"
cp "$AI_SRC/tests/MathTest.java" "$W/tests/";cp "$AI_SRC/assets/fixtures.json" "$W/assets/";cp "$H/AndroidManifest.xml" "$W/"
OUT_DIR="$W/out" bash "$W/build-base.sh"
A="$W/out/Likerx-AI-Lab-01.apk";python3 "$H/check_launcher.py" "$BUILD_TOOLS/aapt2" "$A"
cp "$A" "$ORIGINAL_OUT/Likerx-AI-Lab-02.apk"; sha256sum "$ORIGINAL_OUT/Likerx-AI-Lab-02.apk";wc -c "$ORIGINAL_OUT/Likerx-AI-Lab-02.apk"
