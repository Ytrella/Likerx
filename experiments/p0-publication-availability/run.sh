#!/bin/sh
set -eu
cd "$(dirname "$0")"
OUT=$(mktemp -d)
trap 'rm -rf "$OUT"' EXIT
# Works on full JDK or a JRE image containing the standard jdk.compiler module.
java com.sun.tools.javac.Main -source 8 -target 8 -Xlint:-options -d "$OUT" Availability.java Lookup05.java AvailabilityTest.java
java -cp "$OUT" AvailabilityTest
