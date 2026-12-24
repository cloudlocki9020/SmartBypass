#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""تست دود خودکار روی SmartBypass نصب‌شده (یا exe پوشه‌ای).

چه کار می‌کند؟
  1. اگر مسیر نصب‌کننده را بدهید، بی‌صدا نصب می‌کند (پوشه‌ی موقت).
  2. exe را با «--no-browser --no-autoconnect --dash-port N» اجرا می‌کند
     (پس هیچ ترافیک واقعی رد و بدل نمی‌شود و پروکسی/فایروال سیستم دست نمی‌خورد).
  3. همه‌ی مسیرهای API پنل را صدا می‌زند و کد وضعیت هرکدام را با «مورد انتظار» مقایسه می‌کند.
  4. لاگ برنامه (‎~/.smartbypass/log.txt‎) را از لحظه‌ی اجرا بررسی می‌کند تا خطای داخلی نباشد.
  5. exe را می‌بندد و (اگر خودش نصب کرده بود) حذفش می‌کند.

نمونه‌ها:
  python smoke-exe.py --setup Output\\SmartBypass-Setup-3.40.exe
  python smoke-exe.py --exe "C:\\Users\\me\\AppData\\Local\\Programs\\SmartBypass\\SmartBypass.exe"
  python smoke-exe.py --setup Output\\SmartBypass-Setup-3.40.exe --lang english --keep
  python smoke-exe.py --setup ... --port 11020 --timeout 120

خروجی: کد ۰ اگر همه سبز باشد، ۱ اگر چیزی شکست بخورد.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

# پروکسی سیستم را دور بزن (اگر کاربر پروکسی دارد، تست داخلی نباید از آن رد شود)
urllib.request.install_opener(urllib.request.build_opener(urllib.request.ProxyHandler({})))

HOME_DIR = os.path.join(os.environ.get("USERPROFILE") or os.path.expanduser("~"), ".smartbypass")
HEADERS = {"x-sb": "1", "Content-Type": "application/json"}

# (مسیر, متد, بدنه, کدهای قابل‌قبول)
# کدهای غیر ۲۰۰ که «جواب درست» هستند: ۴۰۹ = هنوز وصل نشده‌ایم (not_running / lan_off)
ENDPOINTS = [
    ("/api/status", "GET", None, (200,)),
    ("/api/nt", "GET", None, (200,)),
    ("/api/nt", "POST", {}, (200,)),
    ("/api/settings", "GET", None, (200,)),
    ("/api/settings", "POST", {"settings": {"theme": "dark"}}, (200,)),
    ("/api/settings", "POST", {"settings": {"theme": "auto"}}, (200,)),
    ("/api/stats", "POST", {}, (200,)),
    ("/api/crashlog", "GET", None, (200,)),
    ("/api/mine", "POST", {}, (200,)),
    ("/api/history/24h", "GET", None, (200,)),
    ("/api/doctorweb", "POST", {}, (200,)),
    ("/api/doctorwebreport", "POST", {}, (200,)),
    ("/api/backup", "POST", {}, (200,)),
    ("/api/tool", "POST", {"name": "doctor"}, (200,)),
    ("/api/tool", "POST", {"name": "leaktest"}, (200,)),
    ("/api/tool", "POST", {"name": "update_xray"}, (200,)),
    ("/api/tool", "POST", {"name": "tor"}, (200,)),
    ("/api/tool", "POST", {"name": "tor_refresh"}, (200,)),
    ("/api/tool", "POST", {"name": "nope"}, (400,)),
    ("/api/profile", "POST", {"name": "speed"}, (200,)),
    ("/api/profile", "POST", {"name": "balanced"}, (200,)),
    ("/api/profile", "POST", {"name": "gaming"}, (200,)),
    ("/api/profile", "POST", {"name": "stable"}, (200,)),
    ("/api/profile", "POST", {"name": "bogus"}, (400,)),
    ("/api/lanqr", "POST", {}, (200, 409)),
    ("/api/nodelink", "POST", {}, (200, 409)),
    ("/api/subrefresh", "POST", {}, (200, 409)),
    ("/api/use", "POST", {"key": "x"}, (200, 409)),
    ("/api/testnode", "POST", {"key": "x"}, (200, 409)),
    ("/api/switch", "POST", {}, (200,)),
    ("/api/rescan", "POST", {}, (200,)),
    ("/", "GET", None, (200,)),
    ("/api/does-not-exist", "POST", {}, (404,)),
]

BAD_LOG_WORDS = (
    "خطای داخلی پنل",
    "Traceback",
    "Exception in thread",
    "Unhandled exception",
    "RuntimeError",
    "AttributeError",
    "KeyError",
    "TypeError",
)


def log(msg: str) -> None:
    print(msg, flush=True)


def api(base: str, method: str, path: str, body=None, timeout: float = 120.0):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(base + path, data=data, method=method, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            return r.status, raw[:400]
    except urllib.error.HTTPError as e:
        return e.code, e.read()[:400]
    except Exception as e:  # noqa: BLE001 - تست دود: هر خطای شبکه یعنی «جواب نداد»
        return -1, f"{type(e).__name__}: {e}".encode("utf-8", "ignore")


def read_log() -> str:
    p = os.path.join(HOME_DIR, "log.txt")
    try:
        with open(p, "rb") as f:
            return f.read().decode("utf-8", "replace")
    except OSError:
        return ""


def free_port(preferred: int) -> int:
    import socket
    for port in range(preferred, preferred + 40):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise SystemExit("هیچ پورت آزادی پیدا نشد")


def clear_stale_state() -> None:
    """فایل‌های قفل قدیمی (panel.json / instance.pid) جلوی بالا آمدن پنل را می‌گیرند."""
    for name in ("panel.json", "instance.pid"):
        p = os.path.join(HOME_DIR, name)
        try:
            os.remove(p)
        except OSError:
            pass


def kill_exe() -> None:
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/IM", "SmartBypass.exe"],
                       capture_output=True, timeout=60)


def install_setup(setup: str, target: str, lang: str) -> int:
    cmd = [setup, "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CURRENTUSER",
           f"/LANG={lang}", f"/DIR={target}",
           f"/LOG={os.path.join(target, 'install.log')}"]
    log(f"⬇️  نصب بی‌صدا: {os.path.basename(setup)} → {target} (زبان {lang})")
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    return r.returncode


def main() -> int:
    ap = argparse.ArgumentParser(description="تست دود SmartBypass روی exe نصب‌شده")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--setup", help="مسیر SmartBypass-Setup-X.YZ.exe (بی‌صدا نصب و بعد حذف می‌شود)")
    src.add_argument("--exe", help="مسیر SmartBypass.exe (پوشه‌ای/نصب‌شده) — بدون نصب مجدد")
    ap.add_argument("--lang", default="persian", help="زبان نصب‌کننده: persian یا english")
    ap.add_argument("--port", type=int, default=11010, help="پورت پنل برای تست (پیش‌فرض ۱۱۰۱۰)")
    ap.add_argument("--timeout", type=float, default=90.0, help="ثانیه‌ی انتظار برای بالا آمدن پنل")
    ap.add_argument("--keep", action="store_true", help="بعد از تست پاک‌سازی نکن (برای دیباگ)")
    ap.add_argument("--dir", default="", help="پوشه‌ی نصب موقت (پیش‌فرض: پوشه‌ی موقت سیستم)")
    ap.add_argument("--no-log-check", action="store_true", help="بررسی لاگ را رد کن")
    args = ap.parse_args()

    installed_here = False
    target = args.dir
    exe_path = args.exe

    if args.setup:
        setup = os.path.abspath(args.setup)
        if not os.path.isfile(setup):
            log(f"❌ نصب‌کننده پیدا نشد: {setup}")
            return 1
        # ⚠️ پوشه‌ی موقت با tempfile.mkdtemp ساخته نمی‌شود: mkdtemp مجوز 0700 می‌دهد و
        # نصب‌کننده (که با ادمین بازنویسی می‌کند) فایل exe را قفل/غیرقابل‌اجرا می‌کند.
        target = target or os.path.join(tempfile.gettempdir(), "sb-smoke-" + str(int(time.time())))
        os.makedirs(target, exist_ok=True)
        rc = install_setup(setup, target, args.lang)
        if rc != 0:
            log(f"❌ نصب‌کننده با کد {rc} تمام شد — لاگ: {target}-install.log")
            return 1
        installed_here = True
        exe_path = os.path.join(target, "SmartBypass.exe")

    exe_path = os.path.abspath(exe_path)
    if not os.path.isfile(exe_path):
        log(f"❌ exe پیدا نشد: {exe_path}")
        return 1
    log(f"🧩 exe: {exe_path}  ({os.path.getsize(exe_path)} بایت)")

    kill_exe()
    clear_stale_state()
    port = free_port(args.port)
    base = f"http://127.0.0.1:{port}"
    log_before = len(read_log())

    log(f"🚀 اجرای exe روی پورت {port} (بدون مرورگر و بدون وصل خودکار)…")
    proc = subprocess.Popen([exe_path, "--no-browser", "--no-autoconnect", "--dash-port", str(port)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    results = []
    up = False
    deadline = time.time() + args.timeout
    status_body = b""
    while time.time() < deadline:
        code, status_body = api(base, "GET", "/api/status", timeout=15)
        if code == 200:
            up = True
            break
        time.sleep(2)

    if not up:
        log(f"❌ پنل در {args.timeout:.0f} ثانیه بالا نیامد (آخرین کد: {code})")
        results.append(("بالا آمدن پنل", False, "timeout"))
    else:
        log("✅ پنل بالا آمد: " + status_body.decode("utf-8", "ignore")[:120])

    if up:
        for path, method, body, expect in ENDPOINTS:
            code, raw = api(base, method, path, body)
            ok = code in expect
            results.append((f"{method} {path} {json.dumps(body, ensure_ascii=False) if body else ''}".strip(),
                            ok, f"{code} {raw.decode('utf-8', 'ignore')[:60]}"))
            if not ok:
                log(f"❌ {method} {path} → {code} (انتظار {expect}) {raw[:100]!r}")
        # پنل با POST /api/quit خودش تمیز خاموش می‌شود
        api(base, "POST", "/api/quit", {}, timeout=30)
    time.sleep(3)
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            kill_exe()

    # ---- بررسی لاگ
    log_ok = True
    if not args.no_log_check:
        new_log = read_log()[log_before:]
        bad = [w for w in BAD_LOG_WORDS if w in new_log]
        if bad:
            log_ok = False
            log("❌ در لاگ برنامه خطا دیده شد: " + ", ".join(bad))
            for line in new_log.splitlines():
                if any(w in line for w in BAD_LOG_WORDS):
                    log("   " + line.strip())
        else:
            log("✅ لاگ برنامه تمیز است (بدون خطای داخلی)")
        crash = os.path.join(HOME_DIR, "crash.txt")
        if os.path.exists(crash) and os.path.getmtime(crash) > time.time() - 600:
            log("⚠️ فایل crash.txt تازه است — محتوایش را ببینید: " + crash)

    # ---- گزارش
    passed = sum(1 for _, ok, _ in results if ok)
    total = len(results)
    log("")
    log("─" * 62)
    log(f"📊 نتیجه: {passed}/{total} مسیر سبز" + ("" if log_ok else " — لاگ خطا دارد"))
    for name, ok, info in results:
        if not ok:
            log(f"   ❌ {name} → {info}")
    log("─" * 62)

    # ---- پاک‌سازی
    if not args.keep:
        kill_exe()
        if installed_here and target:
            unins = os.path.join(target, "unins000.exe")
            if os.path.isfile(unins):
                log("🧹 حذف نصب تست…")
                try:
                    subprocess.run([unins, "/VERYSILENT", "/SUPPRESSMSGBOXES"], capture_output=True, timeout=600)
                except OSError as e:      # مثلاً قفل بودن فایل توسط آنتی‌ویروس
                    log(f"⚠️ حذف‌کننده اجرا نشد: {e}")
            time.sleep(2)
            shutil.rmtree(target, ignore_errors=True)
            if os.path.isdir(target):
                log(f"⚠️ پوشه‌ی موقت کامل پاک نشد (دسترسی): {target}")
        else:
            log("ℹ️ حالت --exe: به نصب دست نزدیم.")
    else:
        log(f"ℹ️ --keep: پوشه‌ی نصب سر جایش است: {target}")

    return 0 if (passed == total and log_ok and up) else 1


if __name__ == "__main__":
    sys.exit(main())
