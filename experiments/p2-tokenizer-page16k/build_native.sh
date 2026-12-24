#!/usr/bin/env bash
set -euo pipefail
# Prereqs: rustc/cargo 1.88.0, aarch64-linux-android rust-std, NDK r28b Linux x86_64.
H="$(cd "$(dirname "$0")" && pwd)";: "${ANDROID_NDK_HOME:?}" "${CARGO_TARGET_DIR:?outside repo}" 
[[ "$(rustc -V)" == 'rustc 1.88.0 '* ]]
BIN="$ANDROID_NDK_HOME/toolchains/llvm/prebuilt/linux-x86_64/bin"
export CARGO_TARGET_AARCH64_LINUX_ANDROID_LINKER="$BIN/aarch64-linux-android28-clang"
export CC_aarch64_linux_android="$BIN/aarch64-linux-android28-clang" CXX_aarch64_linux_android="$BIN/aarch64-linux-android28-clang++" AR_aarch64_linux_android="$BIN/llvm-ar"
export CARGO_TARGET_AARCH64_LINUX_ANDROID_RUSTFLAGS="-C link-arg=-Wl,-z,max-page-size=16384 -C link-arg=-Wl,-z,common-page-size=16384"
cd "$H/native";cargo build --locked --release --target aarch64-linux-android
cargo build --locked --release
