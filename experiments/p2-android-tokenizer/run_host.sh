#!/usr/bin/env bash
# Offline crosscheck using same two official DJL binding classes as APK, but Linux native runtime.
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)"; : "${ASSETS:?offline input directory}" "${KIT:?SDK directory with ECJ}"
D="$ASSETS";W="$(mktemp -d)";trap 'rm -rf -- "$W"' EXIT
(cd "$D" && sha256sum -c "$H/DEPENDENCIES.sha256")
(cd "$D" && echo "783fea82d71a58179b830a4dbd2d58447e640609e98eedf9ffa12622d375a672  arm.onnx" | sha256sum -c - && echo "e0ab4a1af57d2da09097202f2dfd691e390c82e81183314788ccde4cf7c3cc38  ort-jvm.jar" | sha256sum -c -)
# Host loader expects a local test path; no remote DJL loader/dependency lookup.
mkdir -p "$D/bindings";(cd "$D/bindings" && unzip -qo "$D/tk33.jar" 'native/lib/linux-x86_64/cpu/libtokenizers.so')
java -jar "$KIT/ecj-3.40.0.jar" -11 -nowarn -proc:none -cp "$D/tk33.jar:$D/ort-jvm.jar" -d "$W" "$H"/src/lab/likerx/tok/{LocalTokenizer,LocalEncoder,Proof}.java "$H/tests/Host.java"
java -cp "$W:$D/tk33.jar:$D/ort-jvm.jar" lab.likerx.tok.Host "$D"
