#!/bin/bash
set +x
set -euo pipefail
umask 077
# Freeze until a permanent identity is restored from backup and verified.
# These are PUBLIC release coordinates. Never commit the keystore or password.
# Release owner must pin an independently reviewed root-cause commit.
player_fix=''
[[ "$player_fix" =~ ^[0-9a-f]{40}$ ]] && git merge-base --is-ancestor "$player_fix" HEAD || {
  echo 'Release blocked pending confirmed playback fix (#1)' >&2
  exit 78
}
expected_package=''
expected_cert_sha256=''
last_version_code=13
if [[ ! "$expected_cert_sha256" =~ ^[0-9a-f]{64}$ || -z "$expected_package" ]]; then
  echo 'Release blocked: no verified signing identity. See BUGS.md.' >&2
  exit 78
fi
export LC_ALL=C
: "${ANDROID_JAR:?}" "${BUILD_TOOLS:?}" "${ECJ:?}" "${KEYSTORE:?}" "${STOREPASS:?}"
out="${1:?absolute output .apk outside the repository}"
case "$(realpath "$KEYSTORE")" in
  "$(git rev-parse --show-toplevel)"/*) echo 'Keep the keystore outside Git' >&2; exit 78 ;;
esac
signing_pass=$STOREPASS
unset STOREPASS
: "${KEY_BACKUP:?separate encrypted recovery copy required}"
[[ ! "$KEY_BACKUP" -ef "$KEYSTORE" ]] || { echo 'Recovery file must be independent' >&2; exit 78; }
STOREPASS="$signing_pass" bash android/signing.sh verify "$KEY_BACKUP" "$expected_cert_sha256"
bash tests/android-regression.sh
actual_cert=$(STOREPASS="$signing_pass" keytool -exportcert -alias likerx -keystore "$KEYSTORE" -storepass:env STOREPASS | sha256sum | cut -d' ' -f1)
[[ "$actual_cert" == "$expected_cert_sha256" ]] || { echo 'Signing certificate mismatch' >&2; exit 78; }
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$work"/{classes,res/drawable,assets}
# Allowlist tracked assets only. Never include test fixtures or local files.
git ls-files -z public | while IFS= read -r -d '' source; do
 case "$source" in
  *.js|*.html|*.css|*.ttf|*.txt|*.png|*.webp|*.mp4|*.webmanifest) cp "$source" "$work/assets/";;
 esac
done
cp android/guide.js android/analysis.js android/share.js android/local.js android/connect.js android/availability.js connect/{dot-contract,engine,bridge,file-source,inbox}.js "$work/assets/"
sed -i 's|</body>|<script src="/local.js"></script><script src="/dot-contract.js"></script><script src="/engine.js"></script><script src="/bridge.js"></script><script src="/file-source.js"></script><script src="/inbox.js"></script><script src="/connect.js"></script><script src="/availability.js"></script><script src="/share.js"></script><script src="/analysis.js"></script><script src="/guide.js"></script></body>|' "$work/assets/index.html"
grep -q 'src="/local.js"' "$work/assets/index.html"
# Same interface. Open the empty, isolated library without seeding sample rows.
sed -i 's/let page=-10,/let page=-3,/' "$work/assets/app.js"
sed -i 's/demo=!records.length/demo=false/g' "$work/assets/intake.js"
sed -i '/const r=records\[i\]$/a\   if(globalThis.lxHidden?.(r))continue' "$work/assets/library.js"
sed -i 's/for(const r of records){if(r.folder/for(const r of records){if(globalThis.lxHidden?.(r))continue;if(r.folder/' "$work/assets/app.js"
sed -i 's/records.filter(r=>r.folder<0)/records.filter(r=>r.folder<0\&\&!globalThis.lxHidden?.(r))/' "$work/assets/studio.js"
cp public/icon192.png "$work/res/drawable/icon.png"
"$BUILD_TOOLS/aapt2" compile --dir "$work/res" -o "$work/res.zip"
python3 android/media3.py "${MEDIA3:?dependency cache}" "$work/media"
manifest=android/AndroidManifest.xml
if [[ "${SIDE_BY_SIDE:-0}" == 1 ]]; then
  sed -e 's/package="app.likerx.local"/package="app.likerx.review"/' \
      -e 's/android:name="\./android:name="app.likerx.local./g' \
      -e 's/app.likerx.local.share/app.likerx.review.share/' \
      -e 's/android:label="Likerx[^"]*"/android:label="Likerx 0.12.1"/g' "$manifest" > "$work/AndroidManifest.xml"
  manifest="$work/AndroidManifest.xml"
fi
cat android/guide.css >> "$work/assets/ui.css"
"$BUILD_TOOLS/aapt2" link -I "$ANDROID_JAR" --manifest "$manifest" -A "$work/assets" -o "$work/base.apk" --extra-packages "$(cat "$work/media/packages")" --java "$work/generated" "$work/res.zip" "$work/media"/*.zip
python3 android/ai/prepare.py "${AI_CACHE:?private AI cache directory}" "$work"
deps=("$work"/ai-jars/*.jar "$work"/media/jars/*.jar)
mapfile -t resources < <(find "$work/generated" -name R.java)
cp3=$(IFS=:;echo "${deps[*]}")
java -jar "$ECJ" -proc:none -source 1.8 -target 1.8 -encoding UTF-8 -classpath "$ANDROID_JAR:$cp3" -d "$work/classes" android/*.java android/ai/*.java "${resources[@]}"
python3 tests/dex-player.py "$work/classes" "${deps[@]}"
mapfile -t compiled < <(find "$work/classes" -name '*.class')
"$BUILD_TOOLS/d8" --min-api 28 --lib "$ANDROID_JAR" --output "$work" "${compiled[@]}" "${deps[@]}"
(cd "$work"; zip -q -r base.apk classes*.dex lib assets/ai)
"$BUILD_TOOLS/zipalign" -f -p 4 "$work/base.apk" "$work/aligned.apk"
STOREPASS="$signing_pass" "$BUILD_TOOLS/apksigner" sign --ks "$KEYSTORE" --ks-key-alias likerx --ks-pass env:STOREPASS --v4-signing-enabled false --out "$work/signed.apk" "$work/aligned.apk"
signers=$("$BUILD_TOOLS/apksigner" verify --print-certs "$work/signed.apk" | sed -n 's/^Signer #[0-9]* certificate SHA-256 digest: //p')
[[ "$signers" == "$expected_cert_sha256" ]] || { echo 'Unexpected APK signer' >&2; exit 78; }
identity=$("$BUILD_TOOLS/aapt2" dump badging "$work/signed.apk" | sed -n '1p')
[[ "$identity" == "package: name='$expected_package' "* ]] || { echo 'Package mismatch' >&2; exit 78; }
version=$(sed -n "s/.*versionCode='\\([0-9]*\\)'.*/\\1/p" <<< "$identity")
[[ "$version" =~ ^[0-9]+$ && "$version" -gt "$last_version_code" ]] || { echo 'Increase versionCode' >&2; exit 78; }
python3 tests/dex-player.py "$work/signed.apk"
[[ ! -e "$out" && "$out" == /*.apk ]] || { echo 'Choose an unused absolute APK path' >&2; exit 78; }
case "$(realpath -m "$out")" in "$(git rev-parse --show-toplevel)"/*) exit 78 ;; esac
mv "$work/signed.apk" "$out"
sha256sum "$out"
