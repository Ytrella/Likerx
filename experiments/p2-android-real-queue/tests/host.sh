#!/usr/bin/env bash
set -euo pipefail
H=$(cd "$(dirname "$0")/.." && pwd);P=$(dirname "$H");T=${TOK_SRC:-"$P/p2-android-tokenizer"};Q=${QUEUE_SRC:-"$P/p2-durable-embedding-queue"};: "${KIT:?}" "${ASSETS:?}";W=$(mktemp -d);trap 'rm -rf -- "$W"' EXIT
(cd "$ASSETS" && sha256sum -c "$T/DEPENDENCIES.sha256" && echo 'e0ab4a1af57d2da09097202f2dfd691e390c82e81183314788ccde4cf7c3cc38  ort-jvm.jar' | sha256sum -c -)
mkdir -p "$W/classes" "$ASSETS/bindings";(cd "$ASSETS/bindings" && unzip -qo "$ASSETS/tk33.jar" 'native/lib/linux-x86_64/cpu/libtokenizers.so')
java -jar "$KIT/ecj-3.40.0.jar" -11 -nowarn -proc:none -cp "$ASSETS/tk33.jar:$ASSETS/ort-jvm.jar" -d "$W/classes" "$T"/src/lab/likerx/tok/{LocalEncoder,LocalTokenizer}.java "$H"/src/lab/connect/realqueue/Core.java "$H"/tests/Host.java
export CP="$W/classes:$ASSETS/tk33.jar:$ASSETS/ort-jvm.jar" W
python3 "$H/tests/recovery.py" "$Q/assets/queue.properties"
