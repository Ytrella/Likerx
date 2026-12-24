#!/usr/bin/env bash
# Linux x86_64; unprivileged, no system setup. External scratch only; no Android/emulator promises.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
: "${A:?set A to isolated absolute tool scratch}"
: "${W:?set W to separate absolute E5 assets after host parity.py}"
mkdir -p "$A"; A="$(cd "$A" && pwd)"; W="$(cd "$W" && pwd)"
case "$A/" in "$HERE/"*) echo "Do not write binaries into research tree" >&2; exit 2;; esac
export A HERE W
mkdir -p "$A/debs" "$A/root" "$A/qemu-bin" "$A/sdk" "$A/build" "$A/zig"
python3 - <<'PY'
import os,subprocess,urllib.request as u,hashlib,json,shutil
from pathlib import Path
a=Path(os.environ['A']);here=Path(os.environ['HERE'])
def fetch(url,dst,h):
 if not dst.exists():
  with u.urlopen(url,timeout=120) as f,dst.open('wb') as o:shutil.copyfileobj(f,o,1048576)
 with dst.open('rb') as r:
  if hashlib.file_digest(r,'sha256').hexdigest()!=h:raise ValueError('SHA mismatch: '+dst.name)
for arch,n,v,rel,h in json.loads((here/'emulator-packages.json').read_text()):
 d=a/'debs'/Path(rel).name;fetch('https://deb.debian.org/debian/'+rel,d,h)
 subprocess.run(['dpkg-deb','-x',str(d),str(a/('qemu-bin' if n=='qemu-user' else 'root'))],check=True)
if not (a/'root/lib').exists():(a/'root/lib').symlink_to('usr/lib',target_is_directory=True)
for name,h in {'onnxruntime_c_api.h':'71125e66180a991d65c9bdbad4aa20daaa1f7a48c7a5c0fa5f18f250ac839a02','onnxruntime_ep_c_api.h':'b92778f50c36ecdf53d0344e0129a78b306afed653f81bba8a9597e3e6e9546f'}.items():
 fetch('https://raw.githubusercontent.com/microsoft/onnxruntime/v1.23.2/include/onnxruntime/core/session/'+name,a/'sdk'/name,h)
PY
python3 -m pip install --target "$A/zig" ziglang==0.13.0
python3 -m pip download --no-deps --only-binary=:all: --platform manylinux_2_27_aarch64 --python-version 3.12 --implementation cp --abi cp312 -d "$A/sdk" onnxruntime==1.23.2
python3 - <<'PY'
from pathlib import Path
import os,hashlib,zipfile
p=Path(os.environ['A'])/'sdk';wheel=next(p.glob('onnxruntime-1.23.2-*-aarch64*.whl'),None)
if wheel is None:wheel=next(p.glob('onnxruntime-1.23.2*manylinux*aarch64*.whl'))
assert hashlib.sha256(wheel.read_bytes()).hexdigest()=='76ff670550dc23e58ea9bc53b5149b99a44e63b34b524f7b8547469aaa0dcb8c'
lib=zipfile.ZipFile(wheel).read('onnxruntime/capi/libonnxruntime.so.1.23.2')
assert hashlib.sha256(lib).hexdigest()=='ab8c4363e06ac80b3d1279ea55ebea44e906c5b131ba783ff684a067540c0e94'
(p/'libonnxruntime.so.1.23.2').write_bytes(lib)
PY
ZIG_GLOBAL_CACHE_DIR="$A/zig-cache" ZIG_LOCAL_CACHE_DIR="$A/build/local-cache" "$A/zig/ziglang/zig" cc -target aarch64-linux-gnu.2.28 -O2 -I"$A/sdk" -o "$A/build/arm_runner" "$HERE/arm_runner.c" -ldl -lm
for pair in 'cortex-a53 pr-arm' 'max,sve=off pr-arm' 'cortex-a53 self-s8'; do
 read -r cpu m <<< "$pair"; key=$(printf %s "$cpu" | tr ',=' '__')
 timeout 100 "$A/qemu-bin/usr/bin/qemu-aarch64" -cpu "$cpu" -L "$A/root" -E LD_LIBRARY_PATH=/usr/lib/aarch64-linux-gnu "$A/build/arm_runner" "$A/sdk/libonnxruntime.so.1.23.2" "$W/$m.onnx" "$W/arm-input.bin" "$W/$m-$key.f32" > "$W/$m-$key.log" 2>&1
 tail -1 "$W/$m-$key.log"
done
python3 -B "$HERE/validate_arm.py" --assets "$W" --out "$W/my-arm-results.json" --gold "$W/my-golden.json"
