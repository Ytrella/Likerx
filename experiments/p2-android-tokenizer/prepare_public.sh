#!/usr/bin/env bash
# ONLINE preparation. Only re-obtains fixed public packages, sends no user inputs.
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)"; : "${ASSETS:?local dependency destination}"
D="$ASSETS";mkdir -p "$D/notices";cd "$D"
get(){ curl --fail --silent --show-error --location --max-time 240 "$1" --output "$2"; }
M="https://repo.maven.apache.org/maven2";R="https://raw.githubusercontent.com"
F="https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/resolve/e8f8c211226b894fcb81acc59f3b34ba3efd5f42"
get "$M/ai/djl/huggingface/tokenizers/0.33.0/tokenizers-0.33.0.jar" tk33.jar
get "$M/ai/djl/android/tokenizer-native/0.33.0/tokenizer-native-0.33.0.aar" tk33.aar
get "$M/com/facebook/fbjni/fbjni/0.7.0/fbjni-0.7.0.aar" fbjni.aar
get "$M/com/microsoft/onnxruntime/onnxruntime-android/1.23.2/onnxruntime-android-1.23.2.aar" ort.aar
get "$M/com/microsoft/onnxruntime/onnxruntime/1.23.2/onnxruntime-1.23.2.jar" ort-jvm.jar
get "$F/tokenizer.json" tokenizer.json; get "$F/onnx/model_qint8_arm64.onnx" arm.onnx
sha256sum -c "$H/DEPENDENCIES.sha256"
echo '783fea82d71a58179b830a4dbd2d58447e640609e98eedf9ffa12622d375a672  arm.onnx' | sha256sum -c -
echo 'e0ab4a1af57d2da09097202f2dfd691e390c82e81183314788ccde4cf7c3cc38  ort-jvm.jar' | sha256sum -c -
get "$R/deepjavalibrary/djl/v0.33.0/LICENSE" notices/DJL-LICENSE.txt
get "$R/deepjavalibrary/djl/v0.33.0/NOTICE" notices/DJL-NOTICE.txt
get "$R/huggingface/tokenizers/v0.21.4/LICENSE" notices/HF-LICENSE.txt
get "$R/llvm/llvm-project/llvmorg-18.1.8/libcxx/LICENSE.TXT" notices/LLVM-libcxx-LICENSE.txt
get "$R/microsoft/onnxruntime/v1.23.2/LICENSE" notices/ORT-LICENSE.txt
get "$F/README.md" notices/MiniLM-MODEL-CARD.txt
unzip -p ort-jvm.jar ThirdPartyNotices.txt > notices/ORT-third-party.txt
