#!/usr/bin/env bash
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
: "${MEDIA3_KIT:?Directory containing the pinned Android SDK / ECJ / official AARs below}"
D=$MEDIA3_KIT;W=$(mktemp -d);trap 'rm -rf -- "$W"' EXIT
(cd "$D" && sha256sum -c "$HERE/TOOLCHAIN.sha256")
for k in datasource common extractor exoplayer; do unzip -p "$D/$k.aar" classes.jar > "$W/$k.jar"; done
unzip -p "$D/android.zip" android-36/android.jar > "$W/android.jar"
CP="$W/datasource.jar:$W/common.jar:$W/extractor.jar:$W/exoplayer.jar"
mkdir "$W/classes"
java -jar "$D/ecj.jar" -1.8 -bootclasspath "$W/android.jar" -proc:none -nowarn -cp "$CP" -d "$W/classes" "$HERE"/{Window,WindowTests,Media3LeaseSource}.java
java -cp "$W/classes" lab.likerx.source.WindowTests
test -s "$W/classes/lab/likerx/source/Media3LeaseSource.class"
echo 'Actual Media3 1.8.0 API: custom factory, MP4 extractor, error handling policy and DataSource compiled; not an Android runtime test.'

