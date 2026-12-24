#!/usr/bin/env sh
# JDK 11+ with jdk.compiler. No dependency/server/fixture download.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd); TMPD=$(mktemp -d)
trap 'rm -rf -- "$TMPD"' EXIT
java --module jdk.compiler/com.sun.tools.javac.Main -encoding UTF-8 -d "$TMPD" "$HERE/ShareLinkPolicy.java" "$HERE/ShareLinkSelfTest.java"
java -cp "$TMPD" ShareLinkSelfTest
