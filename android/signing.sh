#!/usr/bin/env bash
# Run only in owner-controlled storage. Never put passwords in arguments.
set +x
set -euo pipefail
umask 077
die(){ printf '%s\n' "$1" >&2; exit 1; }
[[ $# == 3 ]] || die 'create PRIMARY.p12 BACKUP.p12 | verify FILE.p12 CERT_SHA256'
repo=$(cd "$(dirname "$0")/.." && pwd -P)
outside(){
 local path
 path=$(realpath -m "$1")
 [[ "$path" != "$repo" && "$path" != "$repo/"* && "$path" == *.p12 && ! -L "$1" ]] || die 'Use private .p12 paths outside the project'
}
outside "$2"
if [[ $1 == create ]]; then
 outside "$3"
 [[ ! -e $2 && ! -e $3 && $(realpath -m "$2") != "$(realpath -m "$3")" ]] || die 'Refusing overwrite'
 [[ -d $(dirname "$2") && -d $(dirname "$3") ]] || die 'Provide primary and independent backup directories'
elif [[ $1 != verify || ! $3 =~ ^[0-9a-f]{64}$ ]]; then die 'Invalid verification request'; fi
if [[ -z ${STOREPASS:-} ]]; then
 read -rs -p 'Keystore password: ' STOREPASS </dev/tty; echo >&2
 if [[ $1 == create ]]; then
  read -rs -p 'Repeat: ' second </dev/tty; echo >&2
  [[ $STOREPASS == "$second" ]] || die 'Passwords differ'
  unset second
 fi
fi
if [[ $1 == create ]]; then
 [[ ${#STOREPASS} -ge 24 && "$STOREPASS" =~ ^[[:graph:]]+$ ]] || die 'Use a random ASCII password of 24+ characters'
fi
export STOREPASS
alias_name=${KEY_ALIAS:-likerx}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cert(){ keytool -exportcert -alias "$alias_name" -storetype PKCS12 -keystore "$1" -storepass:env STOREPASS | sha256sum | cut -d' ' -f1; }
if [[ $1 == create ]]; then
 [[ $alias_name == likerx ]] || die 'New keys require alias likerx'
 keytool -genkeypair -storetype PKCS12 -alias likerx -keyalg RSA -keysize 3072 -validity 12000 \
  -dname 'CN=Likerx Android' -storepass:env STOREPASS -keystore "$tmp/new.p12"
 (set -C; cat "$tmp/new.p12" >"$2"; cat "$tmp/new.p12" >"$3")
 pin=$(cert "$2")
 cmp "$2" "$3"
 source_copy=$3
else
 pin=$3
 source_copy=$2
fi
cp "$source_copy" "$tmp/restore.p12"
[[ $(cert "$tmp/restore.p12") == "$pin" ]] || die 'Certificate mismatch'
# Verify real access to the private key, without building any APK.
openssl rand 48 > "$tmp/challenge"
openssl pkcs12 -in "$tmp/restore.p12" -nocerts -nodes -passin env:STOREPASS |
 openssl dgst -sha256 -sign /dev/stdin -out "$tmp/sig" "$tmp/challenge"
keytool -exportcert -alias "$alias_name" -storetype PKCS12 -keystore "$tmp/restore.p12" -storepass:env STOREPASS |
 openssl x509 -inform DER -pubkey -noout > "$tmp/pub"
openssl dgst -sha256 -verify "$tmp/pub" -signature "$tmp/sig" "$tmp/challenge"
printf 'Certificate SHA-256 %s\n' "$pin"
