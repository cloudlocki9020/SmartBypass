#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""ساخت خودکار یک نسخه‌ی کامل SmartBypass (تست → exe → نصب‌کننده → zip).

یک دستور، کل زنجیره:

  1. نسخه را یک‌جا عوض می‌کند (smartbypass.py، smartbypass.iss، make-installer.bat، README-BUILD،
     لیست نسخه‌های مجاز تست‌ها) و همه‌ی کپی‌های smartbypass.py را همگام می‌کند.
  2. تست‌ها را اجرا می‌کند (`python -m unittest test_smartbypass`).
  3. exe را با PyInstaller می‌سازد (onedir + logo + pystray/PIL).
  4. نصب‌کننده را با ISCC می‌سازد.
  5. zip سورس را می‌سازد (بدون __pycache__/dist/build/Output).
  6. اختیاری: تست دود exe نصب‌شده (`smoke-exe.py --setup ...`).
  7. همه‌چیز را در `Release/` کپی می‌کند: SmartBypass-Setup-X.YZ.exe + SmartBypass-vX.YZ.zip + REPORT.txt

نمونه‌ها:
  python release.py --bump patch          # 3.38 → 3.39 و همه‌ی مراحل
  python release.py                       # همان نسخه‌ی فعلی، بدون تست دود
  python release.py --bump patch --smoke  # با تست دود exe نصب‌شده
  python release.py --bump minor --no-tests
  python release.py --version 3.40 --smoke --out D:\\builds

خروجی: کد ۰ اگر همه سبز باشد، ۱ اگر جایی شکست بخورد (پیام روشن + لاگ در Release/REPORT.txt).
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))          # .../SmartBypass-GUI/BUILD-EXE
GUI = os.path.dirname(HERE)                                # .../SmartBypass-GUI
ROOT = os.path.dirname(GUI)                                # .../sb_extract (ریشه‌ی zip)
CLI = os.path.join(ROOT, "SmartBypass-CLI")
ISS = os.path.join(HERE, "smartbypass.iss")

REPORT: list[str] = []


def say(msg: str) -> None:
    print(msg, flush=True)
    REPORT.append(msg)


def step(n: str) -> None:
    say("")
    say(f"══ {n} " + "═" * max(4, 58 - len(n)))


def fail(msg: str) -> "NoReturn":  # noqa: F821
    say("❌ " + msg)
    sys.exit(1)


def run(cmd, cwd=None, timeout=1800, shell=False):
    say("$ " + (" ".join(cmd) if isinstance(cmd, list) else cmd))
    try:
        r = subprocess.run(cmd, cwd=cwd or HERE, shell=shell, timeout=timeout,
                           capture_output=True, text=True, errors="replace",
                           env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1"))
    except FileNotFoundError as e:
        fail(f"دستور اجرا نشد: {e}")
    out = (r.stdout or "") + (r.stderr or "")
    # خروجی فرزند (مثل smoke-exe.py) ممکن است UTF-8 باشد و با کدپیج کنسول بد بخواند
    if "\u00e2" in out or "\ufffd" in out:
        for enc in ("utf-8", "cp1252"):
            try:
                out = out.encode(enc, "replace").decode(enc, "replace")
                break
            except Exception:
                continue
    tail = "\n".join(out.strip().splitlines()[-12:])
    if tail:
        say(tail)
    return r.returncode


# --------------------------------------------------------------------------- #
#  1) نسخه
# --------------------------------------------------------------------------- #
def read_version() -> str:
    src = open(os.path.join(HERE, "smartbypass.py"), encoding="utf-8").read() \
        if os.path.isfile(os.path.join(HERE, "smartbypass.py")) else \
        open(os.path.join(GUI, "smartbypass.py"), encoding="utf-8").read()
    m = re.search(r'^VERSION\s*=\s*"([0-9.]+)"', src, re.M)
    if not m:
        fail("VERSION در smartbypass.py پیدا نشد")
    return m.group(1)


def next_version(v: str, bump: str) -> str:
    parts = [int(x) for x in v.split(".")]
    while len(parts) < 2:
        parts.append(0)
    if bump == "patch":
        parts[1] += 1
    elif bump == "minor":
        parts[0] += 1
        parts[1] = 0
    return ".".join(str(x) for x in parts)


def replace_in(path: str, old: str, new: str, required: bool = True) -> None:
    if not os.path.isfile(path):
        if required:
            say(f"⚠️ فایل نیست: {path}")
        return
    s = open(path, encoding="utf-8").read()
    if old not in s:
        if required:
            say(f"⚠️ در {os.path.basename(path)} پیدا نشد: {old!r}")
        return
    open(path, "w", encoding="utf-8").write(s.replace(old, new))
    say(f"  ✏️ {os.path.relpath(path, ROOT)}: {old!r} → {new!r}")


def set_version(old: str, new: str) -> None:
    step(f"۱) نسخه: {old} → {new}")
    # smartbypass.py (همه‌ی کپی‌ها)
    for p in (os.path.join(HERE, "smartbypass.py"),
              os.path.join(GUI, "smartbypass.py"),
              os.path.join(CLI, "smartbypass.py")):
        replace_in(p, f'VERSION = "{old}"', f'VERSION = "{new}"')
    # نصب‌کننده
    replace_in(ISS, f'#define AppVersion "{old}"', f'#define AppVersion "{new}"')
    replace_in(os.path.join(HERE, "make-installer.bat"),
               f"SmartBypass-Setup-{old}.exe", f"SmartBypass-Setup-{new}.exe")
    replace_in(os.path.join(HERE, "README-BUILD-fa.md"),
               f"SmartBypass-Setup-{old}.exe", f"SmartBypass-Setup-{new}.exe", required=False)
    # لیست نسخه‌های مجاز در تست‌ها
    for p in (os.path.join(GUI, "test_smartbypass.py"), os.path.join(CLI, "test_smartbypass.py")):
        if not os.path.isfile(p):
            continue
        s = open(p, encoding="utf-8").read()
        if f'"{old}"' in s and f'"{new}"' not in s:
            s2 = s.replace(f'"{old}"))', f'"{old}", "{new}"))')
            if s2 != s:
                open(p, "w", encoding="utf-8").write(s2)
                say(f"  ✏️ {os.path.relpath(p, ROOT)}: نسخه‌ی مجاز {new} اضافه شد")
    # README اصلی (بالای مخزن)
    readme = os.path.join(ROOT, "README.md")
    if os.path.isfile(readme):
        s = open(readme, encoding="utf-8").read()
        s = s.replace(f"releases/tag/v{old}", f"releases/tag/v{new}")
        s = s.replace(f"SmartBypass-Setup-{old}.exe", f"SmartBypass-Setup-{new}.exe")
        s = s.replace(f"SmartBypass-v{old}.zip", f"SmartBypass-v{new}.zip")
        s = s.replace(f"version-{old}", f"version-{new}")
        open(readme, "w", encoding="utf-8").write(s)
        say("  ✏️ README.md: لینک‌ها/نسخه‌ها به‌روز شد")


# --------------------------------------------------------------------------- #
#  2) تست
# --------------------------------------------------------------------------- #
def run_tests() -> None:
    step("۲) تست‌های واحد")
    rc = run([sys.executable, "-m", "unittest", "test_smartbypass"], cwd=GUI, timeout=1200)
    if rc != 0:
        fail("تست‌ها شکست خوردند — اول این را درست کنید (خروجی بالا).")
    say("✅ تست‌ها سبز")


# --------------------------------------------------------------------------- #
#  3) exe
# --------------------------------------------------------------------------- #
def build_exe() -> None:
    step("۳) ساخت exe با PyInstaller")
    for name in ("smartbypass.py", "smartbypass_gui.pyw", "logo.png"):
        src = os.path.join(GUI, name)
        if not os.path.isfile(src):
            fail(f"فایل لازم نیست: {src}")
        shutil.copy2(src, os.path.join(HERE, name))
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir", "--windowed",
           "--name", "SmartBypass", "--icon", "icon.ico", "--add-data", "logo.png;.",
           "--collect-submodules", "encodings", "--hidden-import", "pystray",
           "--hidden-import", "pystray._win32", "--collect-all", "pystray", "--collect-all", "PIL",
           "smartbypass_gui.pyw"]
    rc = run(cmd, timeout=1800)
    for name in ("smartbypass.py", "smartbypass_gui.pyw", "logo.png"):
        try:
            os.remove(os.path.join(HERE, name))
        except OSError:
            pass
    exe = os.path.join(HERE, "dist", "SmartBypass", "SmartBypass.exe")
    if rc != 0 or not os.path.isfile(exe):
        fail("ساخت exe ناموفق بود (خروجی PyInstaller بالا).")
    say(f"✅ exe ساخته شد: {exe}  ({os.path.getsize(exe)} بایت)")


# --------------------------------------------------------------------------- #
#  4) نصب‌کننده
# --------------------------------------------------------------------------- #
def find_iscc() -> str:
    cands = [
        os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
                     "Inno Setup 6", "ISCC.exe"),
        os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"),
                     "Inno Setup 6", "ISCC.exe"),
        os.path.join(os.environ.get("LocalAppData", ""), "Programs", "Inno Setup 6", "ISCC.exe"),
        r"C:\Users\nilo\.abacusai-bot\profiles\user-1e58fa96c_org-5f2e370b8\session-home\iscc\InnoSetup6\ISCC.exe",
    ]
    for c in cands:
        if c and os.path.isfile(c):
            return c
    fail("Inno Setup 6 (ISCC.exe) پیدا نشد — از https://jrsoftware.org/isinfo.php نصب کنید.")


def build_installer(version: str) -> str:
    step("۴) ساخت نصب‌کننده با Inno Setup")
    iscc = find_iscc()
    rc = run([iscc, ISS], timeout=1200)
    setup = os.path.join(HERE, "Output", f"SmartBypass-Setup-{version}.exe")
    if rc != 0 or not os.path.isfile(setup):
        fail("ساخت نصب‌کننده ناموفق بود (خروجی ISCC بالا).")
    say(f"✅ نصب‌کننده: {setup}  ({os.path.getsize(setup)} بایت)")
    return setup


# --------------------------------------------------------------------------- #
#  5) zip
# --------------------------------------------------------------------------- #
def build_zip(version: str, outdir: str) -> str:
    step("۵) ساخت zip سورس")
    out = os.path.join(outdir, f"SmartBypass-v{version}.zip")
    skip = {"__pycache__", ".git", "dist", "build", "Output", "Release"}
    n = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for root, dirs, fns in os.walk(ROOT):
            dirs[:] = [d for d in dirs if d not in skip]
            for fn in fns:
                p = os.path.join(root, fn)
                z.write(p, os.path.relpath(p, ROOT).replace("\\", "/"))
                n += 1
    say(f"✅ zip: {out}  ({os.path.getsize(out)} بایت، {n} فایل)")
    return out


# --------------------------------------------------------------------------- #
#  6) تست دود
# --------------------------------------------------------------------------- #
def run_smoke(setup: str, port: int) -> None:
    step("۶) تست دود exe نصب‌شده")
    smoke = os.path.join(HERE, "smoke-exe.py")
    if not os.path.isfile(smoke):
        fail("smoke-exe.py پیدا نشد")
    rc = run([sys.executable, smoke, "--setup", setup, "--port", str(port)], timeout=1800)
    if rc != 0:
        fail("تست دود شکست خورد — نصب‌کننده یا exe مشکل دارد (خروجی بالا).")
    say("✅ تست دود سبز")


# --------------------------------------------------------------------------- #
def main() -> int:
    ap = argparse.ArgumentParser(description="ساخت خودکار نسخه‌ی جدید SmartBypass")
    ap.add_argument("--bump", choices=("patch", "minor", "none"), default="none",
                    help="patch = 3.38→3.39 ، minor = 3.38→4.0 ، none = همان نسخه")
    ap.add_argument("--version", default="", help="نسخه‌ی صریح (مثلاً 3.40)")
    ap.add_argument("--smoke", action="store_true", help="تست دود exe نصب‌شده هم اجرا شود")
    ap.add_argument("--no-tests", action="store_true", help="تست‌های واحد را رد کن")
    ap.add_argument("--no-exe", action="store_true", help="exe را از نو نساز (فقط نصب‌کننده/zip)")
    ap.add_argument("--out", default="", help="پوشه‌ی خروجی (پیش‌فرض: Release/ کنار BUILD-EXE)")
    ap.add_argument("--port", type=int, default=11040, help="پورت تست دود")
    args = ap.parse_args()

    t0 = time.time()
    old = read_version()
    new = args.version or (next_version(old, args.bump) if args.bump != "none" else old)
    outdir = os.path.abspath(args.out) if args.out else os.path.join(HERE, "Release")
    os.makedirs(outdir, exist_ok=True)

    say(f"🚀 SmartBypass release builder — نسخه‌ی فعلی {old}، نسخه‌ی هدف {new}")
    say(f"   پوشه‌ی خروجی: {outdir}")

    if new != old:
        set_version(old, new)
    else:
        step("۱) نسخه")
        say(f"  ℹ️ بدون تغییر ({old})")

    if not args.no_tests:
        run_tests()
    if not args.no_exe:
        build_exe()
    setup = build_installer(new)
    z = build_zip(new, outdir)
    if args.smoke:
        run_smoke(setup, args.port)

    step("۷) جمع‌بندی")
    for p in (setup, z):
        dst = os.path.join(outdir, os.path.basename(p))
        if os.path.abspath(p) != os.path.abspath(dst):
            shutil.copy2(p, dst)
        say(f"  📦 {dst}  ({os.path.getsize(dst)} بایت)")

    rep = os.path.join(outdir, "REPORT.txt")
    with open(rep, "w", encoding="utf-8") as f:
        f.write("\n".join(REPORT) + f"\n\nزمان: {time.time() - t0:.1f} ثانیه\n")
    say(f"  📝 گزارش: {rep}")
    say(f"\n✅ تمام — نسخه‌ی {new} آماده است ({time.time() - t0:.0f} ثانیه)")
    say("   برای انتشار: این دو فایل را در ریلیز GitHub بگذارید و تگ v" + new + " را بسازید.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
