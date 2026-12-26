#!/usr/bin/env bash
set +x
set -eu
umask 077
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
export STOREPASS
STOREPASS=$(openssl rand -hex 24)
unset KEY_ALIAS
bash android/signing.sh create "$d/disposable.p12" "$d/backup.p12" > "$d/report"
pin=$(awk '/^Certificate SHA-256 / {print $3}' "$d/report")
rm "$d/disposable.p12"
bash android/signing.sh verify "$d/backup.p12" "$pin"
if bash android/signing.sh verify "$d/backup.p12" "$(printf '%064d' 0)" 2>/dev/null; then exit 1; fi
if bash android/signing.sh create "$d/backup.p12" "$d/test.p12" 2>/dev/null; then exit 1; fi
echo 'PASS disposable signing key recovery, wrong certificate and overwrite refusal'
