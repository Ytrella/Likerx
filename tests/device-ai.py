"""UI smoke check. Manual by default. --emulator navigates an isolated QA emulator.
Run: python3 tests/device-ai.py --out qa-ai.json
Open Library manually, then follow stderr prompts. Keep the requested buttons visible.
Exit 0 = detected; 1 = incomplete; 2 = unavailable or version mismatch.
"""
import argparse
import json
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

STEPS = (
    ("library", "Открой библиотеку", ("ИИ и результаты",)),
    ("panel", "Нажми «ИИ и результаты»", ("Результаты ИИ", "Диагностика просмотра")),
    ("diagnostics", "Нажми «Диагностика просмотра»", ("К обработке ИИ",)),
    ("return", "Нажми «К обработке ИИ»", ("Результаты ИИ", "Диагностика просмотра")),
)


def adb(*args):
    # Raw output may contain private text. Keep it in memory only.
    return subprocess.run(["adb", *args], stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          check=True, timeout=15).stdout.decode("utf-8", "replace")


def visible(raw, package):
    start, end = raw.find("<hierarchy"), raw.rfind("</hierarchy>")
    if start < 0 or end < start:
        raise ValueError()
    root = ET.fromstring(raw[start:end + len("</hierarchy>")])
    found = {}
    for node in root.iter("node"):
        if node.get("package") != package or node.get("enabled") != "true":
            continue
        if node.get("clickable") != "true":
            continue
        for field in ("text", "content-desc"):
            label = " ".join(node.get(field, "").split()).casefold()
            for _, _, buttons in STEPS:
                for button in buttons:
                    if label == button.casefold():
                        bounds = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]",node.get("bounds",""))
                        if not bounds:
                            continue
                        x,y,right,bottom=map(int,bounds.groups())
                        if x<right and y<bottom:
                            found[button]=(str((x+right)//2),str((y+bottom)//2))
    return found


def run(args, result):
    meta = adb("shell", "dumpsys", "package", args.package)
    if not re.search(r"Package \[" + re.escape(args.package) + r"\]", meta):
        result["status"] = "package_missing"
        return 2
    code = re.search(r"\bversionCode=(\d+)\b", meta)
    name = re.search(r"\bversionName=([0-9]+(?:\.[0-9]+){1,3})(?:\s|$)", meta)
    if not code or not name:
        result["status"] = "version_unknown"
        return 2
    result.update(version=name[1], version_code=int(code[1]))
    if result["version_code"] != args.code or result["version"] != args.version:
        result["status"] = "version_mismatch"
        return 2
    if args.emulator:
        if adb("shell","getprop","ro.kernel.qemu").strip()!="1":
            result["status"]="not_emulator"
            return 2
        adb("shell","am","start","-W","-n",args.package+"/app.likerx.local.LibraryActivity")
    for stage, prompt, buttons in STEPS:
        print(prompt, "и оставь кнопки видимыми.", file=sys.stderr, flush=True)
        deadline = time.monotonic() + args.seconds
        remaining = set(buttons)
        while remaining:
            # Forced PTY lets uiautomator stream XML instead of writing window_dump.xml.
            raw = adb("shell", "-tt", "uiautomator", "dump", "/dev/tty")
            controls=visible(raw, args.package)
            remaining -= controls.keys()
            if args.emulator and not remaining and stage!="return":
                next_button=buttons[-1]
                if next_button not in controls:
                    remaining.add(next_button)
                else:
                    adb("shell","input","tap",*controls[next_button])
                    time.sleep(.5)
            if remaining and time.monotonic() >= deadline:
                result.update(status="not_observed", step=stage, missing=sorted(remaining))
                return 1
            if remaining:
                time.sleep(1)
        result["observed"].append(stage)
    result["status"] = "controls_observed"
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", choices=["app.likerx.review", "app.likerx.local"],
                        default="app.likerx.review")
    parser.add_argument("--version", default="0.12.1")
    parser.add_argument("--code", type=int, default=13)
    parser.add_argument("--seconds", type=int, default=45, help="timeout per screen")
    parser.add_argument("--out", help="new local JSON report path; default stdout")
    parser.add_argument("--emulator",action="store_true",help="navigate only in an isolated emulator")
    args = parser.parse_args()
    result = {"package": args.package, "observed": []}
    try:
        rc = run(args, result)
    except (OSError, subprocess.SubprocessError):
        result["status"], rc = "adb_unavailable", 2
    except (ET.ParseError, ValueError):
        result["status"], rc = "ui_dump_unavailable", 2
    report = json.dumps(result, ensure_ascii=False) + "\n"
    if args.out:
        try:
            with open(args.out, "x", encoding="utf-8") as file:
                file.write(report)
        except OSError:
            print("Не удалось создать отчёт. Выбери новый файл.", file=sys.stderr)
            return 2
    else:
        sys.stdout.write(report)
    return rc


if __name__ == "__main__":
    sys.exit(main())
