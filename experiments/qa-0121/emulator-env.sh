LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export LAB
export HOME="$LAB/home"
export ANDROID_HOME="$LAB/sdk" ANDROID_SDK_ROOT="$LAB/sdk"
export ANDROID_USER_HOME="$HOME/.android" ANDROID_AVD_HOME="$HOME/avd" ANDROID_EMULATOR_HOME="$HOME/.android"
export XDG_RUNTIME_DIR="$LAB/runtime" XDG_DATA_HOME="$LAB/data" XDG_CONFIG_HOME="$LAB/config" XDG_CACHE_HOME="$LAB/cache" TMPDIR="$LAB/tmp"
export ANDROID_I_WANT_MY_TCG=yes
export PATH="$ANDROID_HOME/platform-tools:$PATH"
