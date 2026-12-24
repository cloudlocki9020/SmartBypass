#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SmartBypass v3.9 - فیلترشکن هوشمند مبتنی بر Xray-core (بدون نیاز به هیچ پکیج اضافه، فقط Python 3.9+)

معماری:
    مرورگر/برنامه ──► Relay محلی (HTTP :10809 / SOCKS :10808) ──► Xray فعال ──► سرور v2ray
                                                              └─► Xray آماده‌باش (گرم، آماده‌ی جایگزینی)
  • سوئیچ بدون قطعی: Relay فقط مقصد را عوض می‌کند؛ اتصال‌های جاری تا پایان کارشان روی کانفیگ قبلی می‌مانند.
  • کانفیگ آماده‌باش: همیشه یک کانفیگ سالم‌ِ دوم هم روشن است؛ هنگام قطعی، جایگزینی آنی است.
  • تست واقعی: تأخیر، IP/کشور خروجی (خروجی ایران رد می‌شود)، دسترسی به سایت فیلترشده، سرعت دانلود.
  • پایش هوشمند: اگر کاربر در حال استفاده است تست سرعت فعال انجام نمی‌دهد و از ترافیک واقعی استفاده می‌کند؛
    توقف‌های مشکوک (Stall) را تشخیص می‌دهد؛ اگر کانفیگ آماده‌باش به‌مراتب سریع‌تر باشد، خودش ارتقا می‌دهد.
  • فرگمنت ضد DPI (--fragment auto): کانفیگ‌هایی که فقط به‌خاطر فیلتر TLS کار نمی‌کنند، با شکستن ClientHello دوباره تست می‌شوند.
  • سایت‌ها و IPهای ایرانی (geosite:category-ir + geoip:ir + همه‌ی .ir + فهرست داخلی) و شبکه‌ی محلی مستقیم می‌روند،
    نه از فیلترشکن (--no-direct-ir برای خاموش کردن، --direct-domain برای افزودن دامنه).
  • سوئیچ هوشمند: اتصالی که روی کانفیگ فعلی گیر کند (یا زود قطع شود) همان لحظه روی کانفیگ دوم تکرار می‌شود (Hedging)،
    بازه‌ی بررسی در شرایط مشکوک کوتاه می‌شود، سوئیچ فقط وقتی انجام می‌شود که جایگزین واقعاً بهتر باشد،
    و ضد رفت‌وبرگشت (flapping) دارد.
  • SOCKS5 هم همان تکرار اتصال را دارد (Relay خودش SOCKS5 را تمام می‌کند و تونل را مثل HTTP مدیریت می‌کند)،
    تأخیر واقعیِ اتصال‌های خودِ شما (TTFB) هم نشانه‌ی سلامت است، و مانیتور در برابر خطاهای غیرمنتظره خودترمیم است.
  • انبار رکوردهای خوب (~/.smartbypass/cache.json): رکوردهای سریع و پایدار با آمار (موفقیت/شکست/میانگین سرعت و تأخیر)
    نگه داشته می‌شوند و در اجراهای بعد اول از همین‌ها استفاده می‌شود؛ رکوردهای بی‌فایده دور ریخته می‌شوند و تا مدتی
    (۱ تا ۴۸ ساعت، با هر شکستِ تازه بیشتر) دوباره امتحان نمی‌شوند. فقط وقتی رکورد خوب کم باشد دنبال رکورد جدید می‌گردد.
  • قوی‌سازی در برابر فیلتر: اثر انگشت TLS مرورگر (uTLS chrome) برای همه‌ی کانفیگ‌ها، چند پروفایل فرگمنت با حافظه‌ی\n    پروفایلِ موفق برای هر رکورد، رزولوی DoH وقتی DNS محلی جواب جعلی/خالی می‌دهد (به‌جای دورریختن رکورد خوب)،\n    و جایگزینی «آی‌پی تمیز» برای کانفیگ‌های پشت کلودفلر که آی‌پی اصلی‌شان مسدود است.\n  • هوشمندتر: یادگیری از رفتار «همین شبکه» (کدام نوع کانفیگ/راهبرد فرگمنت اینجا جواب می‌دهد؛ تست‌های بی‌فایده رد می‌شوند)،\n    آستانه‌ی نسبی برای هر کانفیگ (افت کیفیت نسبت به حالت عادی‌اش)، حالت کاهش‌یافته وقتی هیچ کانفیگ سریعی نیست،\n    عقب‌نشینیِ نمایی در اسکن‌های بی‌نتیجه، تشخیص تغییر شبکه (Wi‑Fi↔موبایل) و تنوع بیشتر در انتخاب آماده‌باش.\n  • کانفیگ شخصیِ سنجاق‌شده (--mine / --mine-file / --mine-sub): همیشه اولویت دارد، هرگز دورریخته یا ذخیره نمی‌شود،\n    و --only-mine فقط با آن‌ها کار می‌کند (بدون هیچ سورس عمومی). --doctor وضعیت سیستم را می‌سنجد و گزارشی\n    بدون اطلاعات محرمانه در ~/.smartbypass/report.txt می‌نویسد.\n  • پایداری و بازیابی از خرابی: اگر برنامه ناگهانی بسته شود (بستن پنجره، خاموشی، kill) پروکسی سیستم در اجرای بعد\n    خودکار به حالت قبل برمی‌گردد (یا --reset-proxy)، Xray های بازمانده بسته می‌شوند، از اجرای دوبل جلوگیری می‌شود،\n    و سقف فایل‌های باز بالا می‌رود.\n  • سازگاری و عیب‌یابی: تشخیص خودکار قابلیت‌های Xray نصب‌شده (xhttp/reality/fragment/…؛ ناسازگارها کنار گذاشته می‌شوند)،\n    ثبت دلیل رد شدن کانفیگ توسط Xray، پارسر مقاوم‌تر، فایل تنظیمات (--save-config)، --update-xray،\n    آمار بازدهی هر سورس، و --version.\n  • موتور دوم sing-box برای Hysteria2 و TUIC (پروتکل‌های مبتنی بر QUIC)؛ تنبل و فقط در صورت نیاز دانلود می‌شود.\n  • --gui: رابط گرافیکی (پنل وب محلی در پنجره‌ی برنامه‌مانند): اتصال/قطع، تنظیمات، کانفیگ شخصی، لاگ، ابزارها.\n  • بیدارباش آنی: اگر Xray بمیرد یا از خواب سیستم برگردید، بدون انتظار برای چرخه‌ی بعدی بررسی می‌شود.
  • داشبورد محلی: http://127.0.0.1:10810    لاگ: ~/.smartbypass/log.txt

اجرا:   python smartbypass.py --system-proxy
"""
from __future__ import annotations

import argparse
import asyncio
import atexit
import base64
import collections
import hashlib
import ipaddress
import html
import http.client
import io
import json
import math
import os
import platform
import random
import hmac
import re
import secrets
import shlex
import shutil
import signal
import socket
import ssl
import subprocess
import sys
import tarfile
import tempfile
import types
import unicodedata
import threading
import time
import traceback
import zipfile
try:
    import resource
except ImportError:      # ویندوز
    resource = None
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Optional
from urllib.parse import parse_qs, unquote, urljoin, urlparse

for _stream in ("stdout", "stderr"):          # نسخه‌ی .exe بدون کنسول (--windowed): stdout/stderr وجود ندارند
    if getattr(sys, _stream, None) is None:
        setattr(sys, _stream, open(os.devnull, "w", encoding="utf-8"))

VERSION = "3.46"
HOME = Path.home() / ".smartbypass"
CACHE = HOME / "cache.json"

# سورس‌ها را با --source یا --sources-file عوض/اضافه کنید (لینک ساب، فایل متنی، یا https://t.me/s/CHANNEL)
# سورس‌های پیش‌فرض (v3.29): چهار سورسِ قدیمی (soroushmirzaei، ebrasha، barry-far/V2ray-Configs، Epodonios) دیگر
# وجود ندارند و ۴۰۴ می‌دهند؛ جایشان سورس‌های زنده‌ی همین چند ماه آمده است. (آدرس‌های قدیمیِ کاربر در config.json دست‌نخورده می‌مانند.)
DEFAULT_SOURCES = [
    "https://raw.githubusercontent.com/barry-far/V2ray-Config/main/All_Configs_Sub.txt",
    "https://raw.githubusercontent.com/barry-far/V2ray-Config/main/Sub1.txt",
    "https://raw.githubusercontent.com/mahdibland/V2RayAggregator/master/sub/sub_merge.txt",
    "https://raw.githubusercontent.com/coldwater-10/V2ray-Config-Lite/main/All_Configs_Sub.txt",
    "https://raw.githubusercontent.com/peasoft/NoMoreWalls/master/list.txt",
    "https://raw.githubusercontent.com/mahdibland/ShadowsocksAggregator/master/Eternity.txt",
    "https://raw.githubusercontent.com/ripaojiedian/freenode/main/sub",
]
URL_204 = "https://www.gstatic.com/generate_204"
TRACE_URL = "https://www.cloudflare.com/cdn-cgi/trace"
SPEED_URL = "https://speed.cloudflare.com/__down?bytes={}"
CHECK_URL = "https://www.youtube.com/generate_204"   # باید از پشت کانفیگ در دسترس باشد (--check-url "" = خاموش)
LOCAL_CHECK = ("www.digikala.com", 443)               # برای تشخیص قطع بودن اینترنتِ خودِ کاربر (پیش‌فرض)
# چند میزبانِ جایگزین: اگر یکی روی شبکه‌ای بسته باشد (WinError 10013 / فایروال)، بقیه بررسی می‌شوند
LOCAL_CHECKS = (("www.digikala.com", 443), ("www.google.com", 443), ("1.1.1.1", 443), ("www.aparat.com", 443))
SPEED_BYTES_SCAN = 700_000
SPEED_BYTES_MON = 800_000
SPEED_TIMEOUT = 10.0
BAD_TTL = 600     # ثانیه
RACE = 4          # تعداد کاندیدی که همزمان تست می‌شوند
UPGRADE_GAIN = 1.35   # آماده‌باش وقتی جای فعال را می‌گیرد که «کیفیت»اش دست‌کم این‌قدر برابر بهتر باشد (ضد رفت‌وبرگشت)
BEST_TIMEOUT = 35.0   # حداکثر انتظار برای تست هم‌زمانِ کاندیدها هنگام انتخاب بهترین
BEST_GRACE = 4.0      # بعد از رسیدن به تعداد کافیِ نتیجه، برای کاندیدهای کندتر فقط این‌قدر دیگر صبر کن
PRIO_SLOTS = 8        # صف جدا برای تست‌های فوری (آماده‌باش/قطعی)، تا پشت اسکنِ ۱۵۰تایی نمانند
STALL_SEC = 8     # اتصالی که بعد از ارسال داده، این‌قدر جوابی نگیرد «Stall» حساب می‌شود

LOGS: collections.deque = collections.deque(maxlen=200)
LOGFILE: Optional[Path] = None
STOP = threading.Event()
CTX = ssl.create_default_context()
EX = ThreadPoolExecutor(max_workers=64, thread_name_prefix="sb")


class EngineError(Exception):
    """خطای قابل‌گزارش به کاربر (در حالت CLI به پیام خروج، در حالت گرافیکی به پیام پنل تبدیل می‌شود)."""


_NEWLINES = re.compile(r"\r\n|\r|\n|\u2028|\u2029")


def clean_remark(s: str, limit: int = 80) -> str:
    """نامِ کانفیگ از لینکِ منبعِ ناشناس می‌آید: کاراکترهای کنترلی (خط جدید، NUL، ESC)، کاراکترهای جهت‌دهنده‌ی دوطرفه
    (RLO و هم‌خانواده‌ها که نمایش را وارونه می‌کنند)، نامرئی‌ها (ZWSP، BOM) و طول‌های غول‌پیکر حذف می‌شود.
    نیم‌فاصله‌ی فارسی (ZWNJ) و ZWJ و ایموجی/پرچم می‌ماند."""
    out = []
    for c in str(s or ""):
        if c in "\u200c\u200d":
            out.append(c)
        elif c.isspace():
            out.append(" ")
        elif unicodedata.category(c) not in ("Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp"):
            out.append(c)
        if len(out) >= limit * 4:                      # قطع زودهنگام: نام ۱۰۰هزارکاراکتری وقت نگیرد
            break
    return re.sub(r" {2,}", " ", "".join(out)).strip()[:limit]


LOGFILE_MAX = 5 * 1024 * 1024          # ۵ مگابایت؛ بعد از آن لاگ چرخانده می‌شود (فایل قبلی → .1)
_LOGFILE_SIZE = -1                      # -1 = هنوز خوانده نشده


def _logfile_rotate() -> None:
    """اگر فایل لاگ از حد گذشت، آن را به .1 منتقل کن (فقط یک نسخه‌ی قبلی نگه داشته می‌شود)."""
    global _LOGFILE_SIZE
    if LOGFILE is None:
        return
    try:
        if _LOGFILE_SIZE < 0:
            _LOGFILE_SIZE = LOGFILE.stat().st_size if LOGFILE.exists() else 0
        if _LOGFILE_SIZE < LOGFILE_MAX:
            return
        old = LOGFILE.with_name(LOGFILE.name + ".1")
        try:
            if old.exists():
                old.unlink()
        except OSError:
            pass
        os.replace(LOGFILE, old)
        _LOGFILE_SIZE = 0
    except OSError:
        pass


def log(msg: str) -> None:
    global _LOGFILE_SIZE
    msg = _NEWLINES.sub(" ⏎ ", str(msg))                # یک فراخوانی = دقیقاً یک خط (جلوی ساختن خط لاگِ جعلی)
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    LOGS.append(line)
    try:
        print(line, flush=True)
    except Exception:
        pass
    if LOGFILE is not None:
        try:
            _logfile_rotate()
            with open(LOGFILE, "a", encoding="utf-8") as f:
                f.write(line + "\n")
            if _LOGFILE_SIZE >= 0:
                _LOGFILE_SIZE += len(line) + 1
        except OSError:
            pass


def log_exc(where: str, e: BaseException) -> None:
    """خطای غیرمنتظره را با «مکانِ دقیق» (فایل:خط:تابع) ثبت می‌کند؛ هر فراخوانی چند خطِ مستقل می‌نویسد (هر خط = یک log())."""
    try:
        write_crash(where, e)
        frames = traceback.extract_tb(e.__traceback__)[-4:]
        log(f"⚠ خطا در {where}: {type(e).__name__}: {e}")
        for fr in frames:
            log(f"    ↳ {os.path.basename(fr.filename)}:{fr.lineno} در {fr.name}()" + (f" ← {fr.line}" if fr.line else ""))
    except Exception:
        log(f"⚠ خطا در {where}: {e!r}")


def write_crash(where: str, e: BaseException) -> None:
    """ردِ کاملِ خطا (traceback) در ~/.smartbypass/crash.txt؛ بدون لینک/رمز (redact)، حداکثر ~200KB. برای گزارش مشکل."""
    try:
        HOME.mkdir(parents=True, exist_ok=True)
        path = HOME / "crash.txt"
        old = path.read_text(encoding="utf-8", errors="ignore") if path.exists() else ""
        tb = "".join(traceback.format_exception(type(e), e, e.__traceback__))
        entry = f"=== {time.strftime('%Y-%m-%d %H:%M:%S')} | v{VERSION} | py{sys.version.split()[0]} | {where}\n{tb}\n"
        atomic_write(path, redact((old + entry)[-200_000:]))
    except Exception:
        pass


def _pair(v, default=(0.0, 0.0)) -> tuple:
    """هر ساختارِ «جفت‌مانند» (لیست/تاپل با ۲ یا بیشتر عدد) را به (a, b) تبدیل می‌کند؛ ورودیِ خراب = مقدار پیش‌فرض.
    (برای دادهٔ ذخیره‌شده‌ی نسخه‌های قبلی که ممکن است طول متفاوتی داشته باشد؛ هرگز نباید موتور را از کار بیندازد.)"""
    try:
        a, b = float(v[0]), float(v[1])
        if math.isfinite(a) and math.isfinite(b):
            return a, b
    except Exception:
        pass
    return default


async def arun(fn, *args):
    return await asyncio.get_running_loop().run_in_executor(EX, fn, *args)


def atomic_write(path, data, mode: Optional[int] = None) -> None:
    """نوشتن امن: اول در فایل موقت کنار مقصد، بعد جایگزینی اتمیک؛ وسط کار قطع شود، فایل قبلی سالم می‌ماند.
    mode (مثلاً 0o600) از لحظه‌ی ساخت اعمال می‌شود، نه بعد از آن؛ پس رمزها هیچ‌وقت با دسترسی باز روی دیسک نمی‌نشینند."""
    path = Path(path)
    tmp = path.with_name(path.name + f".{os.getpid()}.tmp")
    raw = data if isinstance(data, bytes) else data.encode("utf-8")
    fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode if mode is not None else 0o644)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(raw)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


_HEX64 = re.compile(r"\b[0-9a-fA-F]{64}\b")


def parse_sha256(text: str, name: str = "") -> str:
    """SHA-256 را از متن فایل checksum درمی‌آورد؛ هم قالب Xray («SHA2-256= <hex>») و هم sha256sum («<hex>  نام»).
    پیدا نشد = رشته‌ی خالی."""
    lines = text.splitlines()
    for ln in lines:
        if re.search(r"sha-?2?-?256", ln, re.I):
            m_ = _HEX64.search(ln)
            if m_:
                return m_.group(0).lower()
    for ln in lines:
        m_ = _HEX64.search(ln)
        if m_ and (not name or name in ln or len([x for x in lines if x.strip()]) == 1):
            return m_.group(0).lower()
    return ""


def app_self_update(manifest_url: str, script_path: str, proxy_port=None) -> tuple:
    """بروزرسانی خودکار خود برنامه: مانیفست (JSON: {"version","sha256","url"}) را می‌گیرد،
    فایل جدید را از «url» می‌خواند، هشش را می‌سنجد و در جای امن می‌نویسد.
    خروجی: (وضعیت، پیام)؛ وضعیت‌ها: up_to_date | updated | bad_manifest | bad_hash | download_failed | io_error."""
    try:
        r = http_get(manifest_url, proxy_port, 30.0, True, 1 << 18)
        if not (200 <= r.status < 300) or not r.body:
            return ("download_failed", "manifest")
        man = json.loads(r.body.decode("utf-8", "ignore"))
        ver = str(man.get("version", "")).strip()
        want = parse_sha256(str(man.get("sha256", "")))
        url = str(man.get("url", "")).strip()
        if not re.fullmatch(r"\d+(\.\d+){1,3}", ver) or not want or not url:
            return ("bad_manifest", "")
        cur = VERSION
        def vt(v):
            return tuple(int(x) for x in v.split("."))
        if vt(ver) <= vt(cur):
            return ("up_to_date", cur)
        r2 = http_get(url, proxy_port, 120.0, True, 1 << 26)
        if not (200 <= r2.status < 300) or not r2.body:
            return ("download_failed", "payload")
        if not check_sha256(r2.body, want, "update"):
            return ("bad_hash", "")
        dst = Path(script_path).resolve()
        bak = dst.with_suffix(dst.suffix + ".bak")
        tmp = dst.with_suffix(dst.suffix + ".new")
        tmp.write_bytes(r2.body)
        try:
            if bak.exists():
                bak.unlink()
            if dst.exists():
                dst.replace(bak)
            tmp.replace(dst)
        except OSError:
            return ("io_error", "")
        return ("updated", ver)
    except (ValueError, KeyError):
        return ("bad_manifest", "")
    except OSError:
        return ("download_failed", "network")


def check_sha256(data: bytes, expected: str, what: str) -> bool:
    """True = تأیید شد، False = checksum در دسترس نبود (هشدار داده می‌شود). اگر checksum بود و نخواند: EngineError."""
    if not expected:
        log(f"⚠ checksum برای {what} در دسترس نبود؛ صحت فایل تأیید نشد")
        return False
    got = hashlib.sha256(data).hexdigest()
    if got != expected.lower():
        raise EngineError(f"checksum فایل {what} نمی‌خواند (فایل خراب یا دستکاری‌شده است)؛ نصب انجام نشد.")
    log(f"✓ checksum {what} تأیید شد")
    return True


async def fetch_sha256(url: str, name: str = "", ports: Optional[list] = None) -> str:
    for pp in (ports or [None]):
        r = await arun(http_get, url, pp, 30.0, True, 65536)
        if 200 <= r.status < 300 and r.body:
            return parse_sha256(r.body.decode("utf-8", "ignore"), name)
    return ""


#  کدگذار QR خالص‌پایتون (حالت بایت، سطح تصحیح M، نسخه‌های ۱ تا ۱۰؛ بدون وابستگی)
_QR_EXP = [0] * 512
_QR_LOG = [0] * 256
_x = 1
for _i in range(255):
    _QR_EXP[_i] = _x
    _QR_LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _QR_EXP[_i] = _QR_EXP[_i - 255]


def _qr_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return _QR_EXP[_QR_LOG[a] + _QR_LOG[b]]


def _qr_gen_poly(ec: int) -> list:
    poly = [1]
    for i in range(ec):
        nxt = poly + [0]
        for j in range(len(poly)):
            nxt[j + 1] ^= _qr_mul(poly[j], _QR_EXP[i])
        poly = nxt
    return poly


def _qr_rs(data: bytes, ec: int) -> bytes:
    """کدواژه‌های تصحیح خطا (Reed-Solomon) برای یک بلوک."""
    gen = _qr_gen_poly(ec)
    rem = list(data) + [0] * ec
    for i in range(len(data)):
        f = rem[i]
        if f:
            for j in range(ec + 1):
                rem[i + j] ^= _qr_mul(gen[j], f)
    return bytes(rem[len(data):])


# نسخه -> (بلوک‌ها به شکل [(گروه، ظرفیت داده)]، کدواژه‌های EC هر بلوک، مراکز الگوی هم‌راستایی)
_QR_VER = {
    1: ([(1, 16)], 10, []),
    2: ([(1, 28)], 16, [6, 18]),
    3: ([(1, 44)], 26, [6, 22]),
    4: ([(2, 32)], 18, [6, 26]),
    5: ([(2, 43)], 24, [6, 30]),
    6: ([(4, 27)], 16, [6, 34]),
    7: ([(4, 31)], 18, [6, 22, 38]),
    8: ([(2, 38), (2, 39)], 22, [6, 24, 42]),
    9: ([(3, 36), (2, 37)], 22, [6, 26, 46]),
    10: ([(4, 43), (1, 44)], 26, [6, 28, 50]),
}


def _qr_format_bits(mask: int) -> int:
    d = (0b00 << 3) | mask                     # سطح تصحیح M
    rem = d << 10
    for i in range(14, 9, -1):
        if rem & (1 << i):
            rem ^= 0x537 << (i - 10)
    return ((d << 10) | rem) ^ 0x5412


def _qr_format_cells(n: int) -> tuple:
    """مختصات استاندارد ۱۵ جایگاه اطلاعات فرمت (دو نسخهٔ مستقل) — مطابق ISO/IEC 18004."""
    r1 = (0, 1, 2, 3, 4, 5, 7, 8) + (8,) * 7
    c1 = (8,) * 8 + tuple(range(6, -1, -1))
    r2 = (8,) * 8 + tuple(range(n - 7, n))
    c2 = tuple(range(n - 1, n - 9, -1)) + (8,) * 7
    return tuple(zip(r1, c1, r2, c2))


def _qr_version_bits(ver: int) -> int:
    rem = ver << 12
    for i in range(17, 11, -1):
        if rem & (1 << i):
            rem ^= 0x1F25 << (i - 12)
    return (ver << 12) | rem


def qr_matrix(text: str, max_version: int = 10) -> Optional[list]:
    """ماتریس QR (فهرستی از رشته‌های «۰/۱») یا None اگر متن بیش از ظرفیت باشد."""
    data = text.encode("utf-8")
    chosen = None
    for ver in range(1, max_version + 1):
        groups, _, _ = _QR_VER[ver]
        cap = sum(g * c for g, c in groups)
        header = 4 + (16 if ver >= 10 else 8)
        if 4 + header + 8 * len(data) <= cap * 8:
            chosen = ver
            break
    if chosen is None:
        return None
    groups, ec, align = _QR_VER[chosen]
    capbytes = sum(g * c for g, c in groups)
    nblk = sum(g for g, _ in groups)
    total = capbytes + nblk * ec

    bits = "0100" + (format(len(data), "016b") if chosen >= 10 else format(len(data), "08b")) \
        + "".join(format(b, "08b") for b in data)
    bits += "0" * min(4, capbytes * 8 - len(bits))     # پایان‌دهنده
    bits += "0" * (-len(bits) % 8)
    raw = bytearray(int(bits[i:i + 8], 2) for i in range(0, len(bits), 8))
    padb = capbytes - len(raw)
    i = 0
    while padb > 0:                                    # پرکننده استاندارد 0xEC 0x11
        raw.append(0xEC if i % 2 == 0 else 0x11)
        i += 1
        padb -= 1
    if len(raw) != capbytes:
        return None

    blocks, pos = [], 0
    for g, c in groups:
        for _ in range(g):
            blocks.append(bytes(raw[pos:pos + c]))
            pos += c
    ecc = b"".join(_qr_rs(b, ec) for b in blocks)
    inter = bytearray()
    for i in range(max(len(b) for b in blocks)):
        for b in blocks:
            if i < len(b):
                inter.append(b[i])
    for i in range(ec):
        for j in range(len(blocks)):
            inter.append(ecc[j * ec + i])
    stream = "".join(format(b, "08b") for b in inter)[:total * 8]

    n = 17 + 4 * chosen
    m = [[0] * n for _ in range(n)]
    fn = [[False] * n for _ in range(n)]

    def setf(r: int, c: int, v: int) -> None:
        m[r][c], fn[r][c] = v & 1, True

    for r0, c0 in ((0, 0), (0, n - 7), (n - 7, 0)):    # الگوهای یابنده (۷×۷ کامل)
        for dr in range(7):
            for dc in range(7):
                ring = max(abs(dr - 3), abs(dc - 3))
                setf(r0 + dr, c0 + dc, 0 if ring == 2 else 1)
    for i in range(8):
        setf(7, i, 0), setf(i, 7, 0), setf(7, n - 1 - i, 0), setf(i, n - 8, 0)
        setf(n - 8, i, 0), setf(n - 1 - i, 7, 0)
    if align:
        for r0 in align:
            for c0 in align:
                if fn[r0][c0]:
                    continue
                for dr in range(-2, 3):
                    for dc in range(-2, 3):
                        setf(r0 + dr, c0 + dc, 0 if max(abs(dr), abs(dc)) == 1 else 1)
    for i in range(n - 16):                            # الگوهای زمان‌بندی
        v = (i + 1) % 2
        setf(6, 8 + i, v), setf(8 + i, 6, v)
    setf(n - 8, 8, 1)                                  # ماژول تیره

    for r1, c1, r2, c2 in _qr_format_cells(n):         # جایگاه‌های اطلاعات فرمت پیش از گذاری داده قفل می‌شوند
        setf(r1, c1, 0)
        setf(r2, c2, 0)

    if chosen >= 7:                                    # جایگاه‌های اطلاعات نسخه هم قفل می‌شوند
        for i in range(18):
            a = n - 11 + i % 3
            b2 = i // 3
            setf(a, b2, 0)
            setf(b2, a, 0)

    si = 0                                             # گذاری زیگزاگی داده با ماسک ۰ (مطابق ISO)
    for right in range(n - 1, 0, -2):
        if right <= 6:
            right -= 1
        upward = ((right + 1) & 2) == 0
        for vert in range(n):
            for j in range(2):
                c = right - j
                rr = (n - 1 - vert) if upward else vert
                if fn[rr][c]:
                    continue
                v = int(stream[si]) if si < len(stream) else 0
                si += 1
                if (rr + c) % 2 == 0:                  # ماسک ۰
                    v ^= 1
                m[rr][c] = v

    f = _qr_format_bits(0)
    for j, (r1, c1, r2, c2) in enumerate(_qr_format_cells(n)):   # اطلاعات فرمت (دو نسخه مستقل، LSB اول)
        b = (f >> j) & 1
        setf(r1, c1, b)
        setf(r2, c2, b)
    if chosen >= 7:
        vb = _qr_version_bits(chosen)
        for i in range(18):
            bit = (vb >> i) & 1
            a = n - 11 + i % 3
            b2 = i // 3
            setf(a, b2, bit)
            setf(b2, a, bit)
    return ["".join(str(v) for v in row) for row in m]


# --------------------------------------------------------------------------- #
#  کلاینت HTTP بدون وابستگی (http.client + تونل CONNECT از طریق پروکسی محلی)
# --------------------------------------------------------------------------- #
class Resp:
    __slots__ = ("status", "ttfb", "nbytes", "body", "dur")

    def __init__(self, status=0, ttfb=0.0, nbytes=0, body=b"", dur=0.0):
        self.status, self.ttfb, self.nbytes, self.body, self.dur = status, ttfb, nbytes, body, dur


HDRS = {"User-Agent": "Mozilla/5.0 SmartBypass", "Accept": "*/*", "Accept-Encoding": "identity"}


_SRC_DNS: dict = {}


def public_ips(host: str) -> list:
    """آی‌پی‌های قابل‌اعتماد برای یک «دامنه‌ی عمومی» وقتی DNS سیستم جواب خالی یا جعلی (خصوصی، 10.10.34.x، لوپ‌بک) می‌دهد:
    با DoH (آی‌پی ثابتِ سرویس؛ بدون نیاز به DNS محلی) حل می‌شود. خروجیِ خالی = DNS سیستم سالم است (یا نام داخلی/آی‌پی است)
    و اتصال مثل قبل با نام انجام می‌شود."""
    h = (host or "").strip().lower()
    if not h or is_ip(h) or unsafe_host(h):
        return []
    now = time.time()
    ent = _SRC_DNS.get(h)
    if ent and ent[0] > now:
        return ent[1]
    ips: list = []
    if not [i for i in _system_resolve(h) if not bad_ip(i)]:
        ips = doh_resolve(h)
    _SRC_DNS[h] = (now + (600 if ips else 60), ips)
    return ips


def _connect_pinned(port: int, ips: list, timeout):
    err: Optional[OSError] = None
    for ip in ips[:4]:
        try:
            sock = socket.create_connection((ip, port), timeout)
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            return sock
        except OSError as e:
            err = e
    raise err or OSError("هیچ آدرسی برای اتصال نبود")


class _PinnedHTTP(http.client.HTTPConnection):
    """اتصال به آی‌پیِ از‌پیش‌حل‌شده، با Host اصلی (وقتی DNS سیستم جعلی است)."""

    def __init__(self, *a, pins=(), **kw):
        super().__init__(*a, **kw)
        self._pins = list(pins)

    def connect(self):
        if not self._pins:
            return super().connect()
        self.sock = _connect_pinned(self.port, self._pins, self.timeout)


class _PinnedHTTPS(http.client.HTTPSConnection):
    """مثل بالا، ولی SNI و اعتبارسنجیِ گواهی همچنان روی «نامِ اصلی» انجام می‌شود (نه آی‌پی)."""

    def __init__(self, *a, pins=(), **kw):
        super().__init__(*a, **kw)
        self._pins = list(pins)

    def connect(self):
        if not self._pins:
            return super().connect()
        sock = _connect_pinned(self.port, self._pins, self.timeout)
        self.sock = self._context.wrap_socket(sock, server_hostname=self.host)


GOOGLE_SEARCH = "https://www.google.com/search?q=weather&hl=en"
GCAP_TTL = 3600.0                       # تا یک ساعت بعد از کپچا، رکورد امتیازش کم می‌شود


def google_captcha(port: int, timeout: float = 8.0) -> Optional[bool]:
    """True = گوگل از این خروجی کپچا/«ترافیک غیرعادی» می‌دهد؛ False = جستجو آزاد است؛ None = نتیجه‌ی قطعی نداریم."""
    u = urlparse(GOOGLE_SEARCH)
    conn = None
    try:
        conn = _open(u, port, timeout)
        conn.request("GET", _target(u, True), headers=HDRS)     # ریدایرکت دنبال نمی‌شود: Location به /sorry/ همان کپچاست
        r = conn.getresponse()
        loc = r.getheader("Location") or ""
        body = r.read(60000).decode("utf-8", "ignore").lower() if 200 <= r.status < 300 else ""
        if r.status == 429 or "/sorry" in loc or "google.com/sorry" in loc:
            return True
        if 200 <= r.status < 300 and ("unusual traffic" in body or "recaptcha" in body and "<form" in body and "id=\"captcha-form\"" in body):
            return True
        if 200 <= r.status < 400:
            return False
    except (OSError, http.client.HTTPException, ValueError):
        return None
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
    return None


def _open(u, proxy_port, timeout):
    https = u.scheme == "https"
    port = u.port or (443 if https else 80)
    if proxy_port:
        if https:
            c = http.client.HTTPSConnection("127.0.0.1", proxy_port, timeout=timeout, context=CTX)
            c.set_tunnel(u.hostname, port)
            return c
        return http.client.HTTPConnection("127.0.0.1", proxy_port, timeout=timeout)
    pins = public_ips(u.hostname)
    if https:
        return _PinnedHTTPS(u.hostname, port, timeout=timeout, context=CTX, pins=pins)
    return _PinnedHTTP(u.hostname, port, timeout=timeout, pins=pins)


def _target(u, via_proxy):
    path = (u.path or "/") + (("?" + u.query) if u.query else "")
    return u.geturl() if (via_proxy and u.scheme == "http") else path


def http_get(url, proxy_port=None, timeout=8.0, keep=True, limit=1 << 20, headers=None) -> Resp:
    """GET با ددلاین کل؛ پاسخ ناقص (timeout وسط دانلود) هم برگردانده می‌شود تا سرعت نسبی قابل محاسبه باشد."""
    t0 = time.perf_counter()
    deadline = t0 + timeout
    for _ in range(4):  # حداکثر ۳ ریدایرکت
        u = urlparse(url)
        conn = None
        try:
            conn = _open(u, proxy_port, timeout)
            conn.request("GET", _target(u, bool(proxy_port)), headers={**HDRS, **(headers or {})})
            resp = conn.getresponse()
            th = time.perf_counter()
            loc = resp.getheader("Location")
            if resp.status in (301, 302, 307, 308) and loc:
                url = urljoin(url, loc)
                continue
            body, n = bytearray(), 0
            try:
                while not STOP.is_set() and time.perf_counter() < deadline:
                    ch = resp.read(32768)
                    if not ch:
                        break
                    n += len(ch)
                    if keep and len(body) < limit:
                        body += ch[: limit - len(body)]
            except (OSError, http.client.HTTPException):
                pass
            return Resp(resp.status, th - t0, n, bytes(body), time.perf_counter() - th)
        except (OSError, http.client.HTTPException, ValueError):
            return Resp()
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
    return Resp()


def latency_probe(port: int, url: str = URL_204, timeout: float = 6.0) -> Optional[float]:
    """دو درخواست روی یک اتصال: اولی گرم‌کننده (TLS/تونل)، دومی اندازه‌گیری تأخیر واقعی (ms)."""
    u = urlparse(url)
    conn = None
    try:
        conn = _open(u, port, timeout)
        for i in range(2):
            t = time.perf_counter()
            conn.request("GET", _target(u, True), headers=HDRS)
            r = conn.getresponse()
            r.read()
            if not (200 <= r.status < 300):
                return None
            if i == 1:
                return (time.perf_counter() - t) * 1000
    except (OSError, http.client.HTTPException, ValueError):
        return None
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
    return None


def speed_test(port: int, nbytes: int, timeout: float = SPEED_TIMEOUT) -> float:
    r = http_get(SPEED_URL.format(nbytes), port, timeout, keep=False)
    if not (200 <= r.status < 300) or r.nbytes == 0:
        return 0.0
    return r.nbytes * 8 / max(r.dur, 0.02) / 1e6


def exit_info(port: int) -> Optional[dict]:
    r = http_get(TRACE_URL, port, 6.0, limit=4096)
    if not (200 <= r.status < 300):
        return None
    d = dict(ln.split("=", 1) for ln in r.body.decode("utf-8", "ignore").splitlines() if "=" in ln)
    return {"ip": d.get("ip", ""), "loc": d.get("loc", "")} if d.get("ip") else None


def reach_ok(port: int, url: str) -> bool:
    if not url:
        return True
    r = http_get(url, port, 6.0, keep=False)
    return 200 <= r.status < 300


def _local_ok_sync() -> bool:
    """اتصال TCP به چند میزبانِ محلی؛ اگر یکی جواب داد یعنی اینترنتِ خودِ کاربر وصل است.
    (یک میزبانِ تک مثل digikala می‌تواند روی بعضی شبکه‌ها/فایروال‌ها بسته باشد و برنامه اشتباهاً
     «اینترنت محلی قطع است» بگوید و اسکن/بازبینی/تست را بی‌دلیل رد کند — همان چیزی که در v3.29 دیدیم.)"""
    for host, port in LOCAL_CHECKS:
        try:
            s = socket.create_connection((host, port), timeout=3)
            s.close()
            return True
        except Exception:
            continue
    return False


async def local_ok() -> bool:
    try:
        return await asyncio.wait_for(asyncio.to_thread(_local_ok_sync), 8)
    except Exception:
        return False


# --------------------------------------------------------------------------- #
#  پارس کانفیگ‌ها
# --------------------------------------------------------------------------- #
DEFAULT_FP = "chrome"     # اثر انگشت uTLS برای کانفیگ‌هایی که fp ندارند ("none" = خاموش)
FRAG_PROFILES = [None,
                 {"packets": "tlshello", "length": "100-200", "interval": "10-20"},
                 {"packets": "tlshello", "length": "10-30", "interval": "10-20"},
                 {"packets": "1-3", "length": "50-100", "interval": "5-10"}]
DOH_URLS = ["https://1.1.1.1/dns-query?name={}&type=A", "https://8.8.8.8/resolve?name={}&type=A"]
PRIVATE_OK = False        # فقط برای تست (آی‌پی‌های محلی هم معتبر حساب شوند)
DNS_CACHE: dict = {}      # host -> (انقضا، ip_override، ip_واقعی)
IP_TTL = 12 * 3600        # عمر آی‌پیِ جایگزین (DoH یا تمیز) قبل از حل مجدد
CF_RANGES = ["173.245.48.0/20", "103.21.244.0/22", "103.22.200.0/22", "103.31.4.0/22", "141.101.64.0/18",
             "108.162.192.0/18", "190.93.240.0/20", "188.114.96.0/20", "197.234.240.0/22", "198.41.128.0/17",
             "162.158.0.0/15", "104.16.0.0/13", "104.24.0.0/14", "172.64.0.0/13", "131.0.72.0/22"]


# پروفایل مصرف: (توان سرعت، مقیاس تأخیر ms، توان strike، توان قابلیت‌اعتماد)
PROFILES = {"balanced": (1.0, 500.0, 1.0, 1.0),     # پیش‌فرض
            "gaming": (0.5, 150.0, 1.0, 1.0),       # تأخیر کم مهم‌تر از سرعت
            "download": (1.5, 1500.0, 1.0, 1.0),    # سرعت بالا مهم‌تر از تأخیر
            "stable": (1.0, 500.0, 2.0, 2.0)}       # پایداری و سابقه‌ی خوب
PROFILE = "balanced"
SUB_REFRESH = 1800.0                  # فاصله‌ی تازه‌سازی ساب‌های شخصی (ثانیه)
SRC_FAIL_BASE, SRC_FAIL_MAX, SRC_WEAK_WAIT = 900.0, 21600.0, 21600.0
# عقب‌نشینیِ «سورسِ خراب» فقط تا این تعداد بار پشت‌سرهم جمع می‌شود؛ بعد از آن دوباره از ۱۵ دقیقه شروع می‌کند.
# (وگرنه یک سورسِ موقتاً خراب بعد از ۶ بار شکست تا ۶ ساعت — و با ادامه‌ی شکست‌ها عملاً تا ابد — کنار می‌ماند و
#  کانفیگ‌های تازه‌اش هیچ‌وقت دیده نمی‌شوند.)
SRC_FAIL_CAP = 5
SRC_RETRY_WINDOW = 600.0     # سورسِ در عقب‌نشینی حداکثر هر ۱۰ دقیقه یک بار دوباره امتحان می‌شود


@dataclass
class Node:
    uri: str
    name: str
    host: str
    port: int
    outbound: dict
    key: str
    tcp: float = 0.0
    latency: float = 0.0
    speed: float = 0.0

    @property
    def ssl_like(self) -> bool:
        """پورت‌های متعارف TLS در کلودفلر؛ برای رتبه‌بندی ماهیت ترنسپورت اهمیت دارد نه عدد پورت."""
        if self.outbound.get("streamSettings", {}).get("security") in ("reality", "tls"):
            return 0 < self.port < 65536 and self._is_encrypted_port()
        return False

    def _is_encrypted_port(self) -> bool:
        # هر پورتی که خود کاربر تنظیم کرده معتبر است؛ امتیاز بر اساس امنیت لایه‌ی
        # ترنسپورت (reality/tls) داده می‌شود، نه پورت خاص.
        return True
    tested_at: float = 0.0
    strikes: int = 0
    loc: str = ""
    frag: int = 0          # شماره‌ی پروفایل فرگمنت (0 = خاموش)
    ip: str = ""           # آی‌پیِ جایگزین (DoH یا آی‌پی تمیز)؛ SNI/Host همان دامنه‌ی اصلی می‌ماند
    ip_ts: float = 0.0
    rip: str = ""          # آی‌پیِ واقعیِ سرور (برای تشخیص کلودفلر)
    ok: int = 0            # تعداد تست‌های موفق (با نیمه‌شدن دوره‌ای تا قدیمی‌ها کم‌اثر شوند)
    fails: int = 0
    streak: int = 0        # شکست‌های پشت‌سرهم
    last_ok: float = 0.0
    m_lat: float = 0.0     # آخرین اندازه‌گیری خام (قبل از میانگین‌گیری)
    m_sp: float = 0.0
    last_stage: str = ""   # آخرین مرحله‌ی تست که رکورد در آن ماند ("" = موفق)
    mine: bool = False     # کانفیگ شخصیِ سنجاق‌شده (سرور خودِ کاربر)
    src: str = ""          # سورسی که این رکورد از آن آمده
    engine: str = "xray"   # "xray" یا "singbox" (Hysteria2/TUIC)
    insecure: bool = False # رکوردی که اعتبارسنجی گواهی را خاموش می‌خواهد
    gcap: float = 0.0      # آخرین زمانی که گوگل از خروجی این کانفیگ کپچا داد

    def score(self) -> float:
        lat = self.latency or self.tcp or 1000.0
        rel = (self.ok + 1) / (self.ok + self.fails + 2)      # قابلیت اعتماد (لاپلاس)
        pen = 0.35 if (self.gcap and time.time() - self.gcap < GCAP_TTL) else 1.0     # خروجیِ کپچاخور
        sp, lt, st, rl = PROFILES.get(PROFILE, PROFILES["balanced"])
        return ((self.speed or 0.5) ** sp / (1.0 + lat / lt) / (1 + self.strikes) ** st * rel ** rl
                * (3.0 if self.mine else 1.0) * pen)


def b64d(s: str) -> str:
    s = re.sub(r"\s+", "", s).replace("-", "+").replace("_", "/")
    return base64.b64decode(s + "=" * (-len(s) % 4)).decode("utf-8", "ignore")


def stream(net: str, sec: str, p: dict) -> dict:
    net = {"h2": "http", "splithttp": "xhttp", "gun": "grpc"}.get(net or "tcp", net or "tcp")
    sec = sec or "none"
    if net not in ("tcp", "ws", "grpc", "http", "httpupgrade", "xhttp"):
        raise ValueError(f"unsupported network: {net}")      # مثلاً kcp/quic: تست کردنش فقط وقت تلف می‌کند
    if sec not in ("none", "tls", "reality"):
        raise ValueError(f"unsupported security: {sec}")
    s: dict = {"network": net, "security": sec}
    host, path = p.get("host", ""), p.get("path") or "/"
    if net == "ws":
        s["wsSettings"] = {"path": path, "headers": {"Host": host} if host else {}}
    elif net == "grpc":
        s["grpcSettings"] = {"serviceName": p.get("serviceName", ""), "multiMode": p.get("mode") == "multi"}
    elif net == "http":
        s["httpSettings"] = {"path": path, "host": [h for h in host.split(",") if h]}
    elif net == "httpupgrade":
        s["httpupgradeSettings"] = {"path": path, "host": host}
    elif net == "xhttp":
        s["xhttpSettings"] = {"path": path, "host": host, "mode": p.get("mode") or "auto"}
    elif net == "tcp" and p.get("type") == "http":
        s["tcpSettings"] = {"header": {"type": "http", "request": {"path": [path], "headers": {"Host": [host]}}}}
    if sec == "tls":
        t: dict = {"allowInsecure": False}
        if p.get("sni"):
            t["serverName"] = p["sni"]
        if p.get("alpn"):
            t["alpn"] = p["alpn"].split(",")
        if p.get("fp"):
            t["fingerprint"] = p["fp"]
        s["tlsSettings"] = t
    elif sec == "reality":
        s["realitySettings"] = {
            "serverName": p.get("sni", ""), "fingerprint": p.get("fp") or "chrome",
            "publicKey": p.get("pbk", ""), "shortId": p.get("sid", ""), "spiderX": p.get("spx", ""),
        }
    return s


def _qp(q: dict) -> dict:
    return {
        "host": q.get("host", ""), "path": q.get("path", "/"), "sni": q.get("sni") or q.get("peer", ""),
        "alpn": q.get("alpn", ""), "fp": q.get("fp", ""), "pbk": q.get("pbk", ""), "sid": q.get("sid", ""),
        "spx": q.get("spx", ""), "serviceName": q.get("serviceName", ""), "mode": q.get("mode", ""),
        "type": q.get("headerType", "none"),
    }


def parse_vmess(uri: str):
    d = json.loads(b64d(uri[8:].split("#")[0]))
    host, port = str(d["add"]).strip(), int(str(d["port"]).strip())
    sec = "tls" if d.get("tls") == "tls" else "none"
    ob = {
        "protocol": "vmess",
        "settings": {"vnext": [{"address": host, "port": port, "users": [
            {"id": d["id"], "alterId": int(d.get("aid") or 0), "security": d.get("scy") or "auto"}]}]},
        "streamSettings": stream(d.get("net", "tcp"), sec, {
            "host": d.get("host", ""), "path": d.get("path") or "/", "sni": d.get("sni") or d.get("host", ""),
            "alpn": d.get("alpn", ""), "fp": d.get("fp", ""), "serviceName": d.get("path", ""),
            "type": d.get("type", "none")}),
    }
    return host, port, d.get("ps", ""), ob


def parse_vless(uri: str):
    u = urlparse(uri)
    q = {k: v[0] for k, v in parse_qs(u.query).items()}
    if not u.username:
        raise ValueError("vless without id")
    ob = {
        "protocol": "vless",
        "settings": {"vnext": [{"address": u.hostname, "port": u.port, "users": [
            {"id": u.username, "encryption": q.get("encryption", "none"), "flow": q.get("flow", "")}]}]},
        "streamSettings": stream(q.get("type", "tcp"), q.get("security", "none"), _qp(q)),
    }
    return u.hostname, u.port, unquote(u.fragment), ob


def parse_trojan(uri: str):
    u = urlparse(uri)
    q = {k: v[0] for k, v in parse_qs(u.query).items()}
    if not u.username:
        raise ValueError("trojan without password")
    ob = {
        "protocol": "trojan",
        "settings": {"servers": [{"address": u.hostname, "port": u.port, "password": unquote(u.username)}]},
        "streamSettings": stream(q.get("type", "tcp"), q.get("security", "tls"), _qp(q)),
    }
    return u.hostname, u.port, unquote(u.fragment), ob


def parse_ss(uri: str):
    if "plugin=" in uri.lower():
        raise ValueError("shadowsocks plugin not supported")
    name = unquote(uri.split("#", 1)[1]) if "#" in uri else ""
    main = uri[5:].split("#")[0].split("?")[0]
    if "@" in main:
        ui, hp = main.rsplit("@", 1)
        ui = ui if ":" in ui else b64d(ui)
    else:
        ui, hp = b64d(main).rsplit("@", 1)
    method, pw = unquote(ui).split(":", 1)
    host, port = hp.rsplit(":", 1)
    host, port = host.strip("[]"), int(port)
    ob = {"protocol": "shadowsocks",
          "settings": {"servers": [{"address": host, "port": port, "method": method, "password": pw}]}}
    return host, port, name, ob


def _quic_tls(q: dict, host: str) -> dict:
    sni = q.get("sni") or q.get("peer") or ("" if is_ip(host) else host)
    ins = str(q.get("insecure", q.get("allow_insecure", q.get("allowInsecure", "0")))).lower() in ("1", "true")
    tls: dict = {"enabled": True, "insecure": ins}
    if sni:
        tls["server_name"] = sni
    tls["alpn"] = q["alpn"].split(",") if q.get("alpn") else ["h3"]
    if q.get("pinSHA256") or q.get("pinsha256"):
        tls["insecure"] = True          # پین گواهی به تنظیمات sing-box نگاشت نمی‌شود؛ مثل insecure رفتار می‌کنیم
    return tls


def parse_hy2(uri: str):
    u = urlparse(uri)
    q = {k: v[0] for k, v in parse_qs(u.query).items()}
    auth = unquote(u.username or "") + ((":" + unquote(u.password)) if u.password else "")
    if not auth or not u.hostname:
        raise ValueError("hysteria2 without auth/host")
    ob = {"type": "hysteria2", "server": u.hostname, "server_port": u.port or 443, "password": auth,
          "tls": _quic_tls(q, u.hostname)}
    if q.get("obfs"):
        if q["obfs"] != "salamander":
            raise ValueError("unsupported obfs")
        ob["obfs"] = {"type": "salamander", "password": q.get("obfs-password") or q.get("obfs_password", "")}
    return u.hostname, u.port or 443, unquote(u.fragment), {"protocol": "hysteria2", "singbox": ob}


def parse_tuic(uri: str):
    u = urlparse(uri)
    q = {k: v[0] for k, v in parse_qs(u.query).items()}
    if not (u.username and u.password and u.hostname):
        raise ValueError("tuic needs uuid:password")      # TUIC v4 (فقط token) پشتیبانی نمی‌شود
    ob = {"type": "tuic", "server": u.hostname, "server_port": u.port or 443, "uuid": unquote(u.username),
          "password": unquote(u.password), "congestion_control": q.get("congestion_control", "bbr"),
          "udp_relay_mode": q.get("udp_relay_mode", "native"), "tls": _quic_tls(q, u.hostname)}
    return u.hostname, u.port or 443, unquote(u.fragment), {"protocol": "tuic", "singbox": ob}


PARSERS = {"vmess": parse_vmess, "vless": parse_vless, "trojan": parse_trojan, "ss": parse_ss,
           "hysteria2": parse_hy2, "hy2": parse_hy2, "tuic": parse_tuic}
URI_RE = re.compile(r"(?:vmess|vless|trojan|ss|hysteria2|hy2|tuic)://[^\s<>\"'`]+")


def parse_any(uri: str) -> Optional[Node]:
    uri = uri.strip()
    try:
        host, port, name, ob = PARSERS[uri.split("://", 1)[0]](uri)
        if not host or not port:
            return None
        key = hashlib.sha1(json.dumps(ob, sort_keys=True).encode()).hexdigest()[:12]
        n = Node(uri, clean_remark(name) or host, host, int(port), ob, key)
        if "singbox" in ob:
            n.engine = "singbox"
            n.insecure = bool(ob["singbox"].get("tls", {}).get("insecure"))
        return n
    except Exception:
        return None


def extract_uris(text: str) -> list:
    found = URI_RE.findall(html.unescape(text))
    if not found:
        try:
            found = URI_RE.findall(b64d(text))
        except Exception:
            pass
    return found


def mirrors(url: str) -> list:
    """اگر raw.githubusercontent فیلتر/کند بود، از آینه‌ی jsDelivr هم امتحان می‌شود."""
    m = re.match(r"https://raw\.githubusercontent\.com/([^/]+)/([^/]+)/([^/]+)/(.+)", url)
    return [url] + ([f"https://cdn.jsdelivr.net/gh/{m[1]}/{m[2]}@{m[3]}/{m[4]}"] if m else [])


def prior(n: Node) -> float:
    """رتبه‌بندی اولیه (قبل از تست): ترنسپورت‌هایی که معمولاً از DPI جان سالم به در می‌برند جلوتر تست می‌شوند."""
    if n.engine == "singbox":
        return 1.0 - n.tcp / 2000.0           # QUIC: TCP-پینگ معنی ندارد؛ رتبه‌ی خنثی-مثبت
    ss = n.outbound.get("streamSettings") or {}
    sec, net = ss.get("security", "none"), ss.get("network", "tcp")
    p = {"reality": 3.0, "tls": 2.0}.get(sec, 0.0)
    if n.ssl_like:
        p += 1.0
    if sec == "tls" and net in ("ws", "grpc", "xhttp", "httpupgrade"):
        p += 0.5
    if sec == "none":
        p -= 1.0
    return p - n.tcp / 2000.0


# --------------------------------------------------------------------------- #
#  Xray: دانلود و اجرا
# --------------------------------------------------------------------------- #
# دامنه‌های ایرانیِ غیر-.ir که همیشه مستقیم می‌روند (علاوه بر geosite:category-ir اگر فایل geo موجود باشد)
BUILTIN_IR_DOMAINS = ["digikala.com", "dgkala.com", "aparat.com", "filimo.com", "telewebion.com", "eitaa.com",
                      "bale.ai", "sheypoor.com", "torob.com", "okala.com", "tapsi.cab"]
GEO_URLS = {
    "geoip.dat": "https://github.com/Chocolate4U/Iran-v2ray-rules/releases/latest/download/geoip.dat",
    "geosite.dat": "https://github.com/Chocolate4U/Iran-v2ray-rules/releases/latest/download/geosite.dat",
}
POISON_CIDR = "10.10.34.0/24"   # جواب جعلیِ DNS برای سایت‌های مسدودشده؛ نباید «محلی» حساب شود
EMBED_IP_RE = re.compile(r"(?:^|\.)(\d{1,3})[.-](\d{1,3})[.-](\d{1,3})[.-](\d{1,3})\.(?:sslip|nip)\.io$", re.I)


def embedded_ip(host: str) -> str:
    """sslip.io / nip.io: آی‌پی داخل خودِ نام است (a.b.c.d.sslip.io) و نیازی به DNS ندارد؛ در برابر DNS جعلی هم مقاوم است."""
    m_ = EMBED_IP_RE.search(host or "")
    if not m_:
        return ""
    parts = [int(x) for x in m_.groups()]
    if any(p > 255 for p in parts):
        return ""
    ip = ".".join(str(p) for p in parts)
    return "" if bad_ip(ip) else ip


PRIVATE_CIDRS = ["127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "169.254.0.0/16"]


CAP_TESTS = {
    "utls": ("vless://u@h.example:443?type=tcp&security=tls&sni=h.example&fp=chrome#c", 0),
    "fragment": ("vless://u@h.example:443?type=tcp&security=tls&sni=h.example#c", 1),
    "grpc": ("vless://u@h.example:443?type=grpc&security=tls&sni=h.example&serviceName=s#c", 0),
    "xhttp": ("vless://u@h.example:443?type=xhttp&security=tls&sni=h.example&path=/x#c", 0),
    "httpupgrade": ("vless://u@h.example:443?type=httpupgrade&security=tls&sni=h.example&path=/x#c", 0),
    "reality": ("vless://u@h.example:443?type=tcp&security=reality&sni=x.com&pbk=" + "A" * 43 + "&sid=ab#c", 0),
}
_XRAY_ERRS: set = set()


def _note_xray_error(msg: str) -> None:
    """دلیل رد شدن کانفیگ توسط Xray (مثلاً نسخه‌ی قدیمی) فقط یک‌بار به‌ازای هر پیام در لاگ می‌آید."""
    msg = (msg or "").strip()
    if not msg:
        return
    first = redact(msg.splitlines()[0])[:240]
    if first not in _XRAY_ERRS:
        _XRAY_ERRS.add(first)
        log(f"⚠ Xray کانفیگ را رد کرد: {first}")


def _xray_test(xray: str, cfg: dict) -> bool:
    fd, path = tempfile.mkstemp(suffix=".json", prefix="sb_t_")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(cfg, f)
        kw = {"creationflags": 0x08000000} if os.name == "nt" else {}
        r = subprocess.run([xray, "run", "-test", "-c", path], capture_output=True, timeout=20, **kw)
        return r.returncode == 0
    except Exception:
        return False
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def detect_caps(xray: str) -> dict:
    """هر قابلیت را با `xray run -test` روی یک کانفیگ حداقلی می‌سنجد (آیا این نسخه‌ی Xray آن را می‌فهمد؟)."""
    caps = {}
    for name, (uri, frag) in CAP_TESTS.items():
        n = parse_any(uri)
        if n is None:
            caps[name] = True
            continue
        n.frag = frag
        caps[name] = _xray_test(xray, make_config(n, 1, None, None))
    return caps


def get_caps(xray: str) -> dict:
    """نتیجه برای هر نسخه/فایل Xray (مسیر، اندازه، زمان) در ~/.smartbypass/caps.json کش می‌شود."""
    try:
        st = os.stat(xray)
        key = f"{xray}|{st.st_size}|{int(st.st_mtime)}"
    except OSError:
        key = xray
    cf = HOME / "caps.json"
    try:
        d = json.loads(cf.read_text())
        if d.get("key") == key and isinstance(d.get("caps"), dict):
            return d["caps"]
    except Exception:
        pass
    caps = detect_caps(xray)
    try:
        HOME.mkdir(parents=True, exist_ok=True)
        cf.write_text(json.dumps({"key": key, "caps": caps}))
    except OSError:
        pass
    return caps


def fragment_ok(n: Node) -> bool:
    return (n.outbound.get("streamSettings") or {}).get("security") in ("tls", "reality")


def is_ip(s: str) -> bool:
    try:
        ipaddress.ip_address(s.strip("[]"))
        return True
    except ValueError:
        return False


def bad_ip(ip: str) -> bool:
    """آی‌پیِ نامعتبر برای یک دامنه‌ی عمومی (جواب جعلی DNS: خصوصی، لوپ‌بک، 10.10.34.x ...)."""
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return True
    if PRIVATE_OK and a.is_loopback:      # فقط برای تست
        return False
    return (a.is_private or a.is_loopback or a.is_reserved or a.is_multicast or a.is_unspecified
            or a.is_link_local or a in ipaddress.ip_network(POISON_CIDR))


_HOST_LABEL = re.compile(r"^(?!-)[a-z0-9_-]{1,63}(?<!-)$")      # «_» در عمل resolve می‌شود و خطر امنیتی نیست
_INTERNAL_SUFFIXES = (".local", ".localhost", ".internal", ".lan", ".home", ".corp", ".intranet", ".localdomain", ".home.arpa")


def unsafe_host(host: str) -> str:
    """دلیلِ نامعتبر/داخلی بودنِ آدرسِ سرورِ یک کانفیگ «عمومی»؛ رشته‌ی خالی = سالم.
    کانفیگ‌های عمومی از منابع ناشناس می‌آیند: اگر به 127.0.0.1، شبکه‌ی خانه (192.168.x.x، 10.x)، آدرس متادیتای ابری
    (169.254.169.254) یا یک نام داخلی اشاره کنند، تست‌شان یعنی Xray شما به سرویس‌های داخلی وصل شود و بایت بفرستد
    (کاوش پورت‌های شبکه‌ی خودتان). نام‌های عددیِ جعلی («2130706433»، «127.1»، «0x7f.1») را هم سیستم‌عامل آی‌پیِ
    لوپ‌بک می‌فهمد، پس آن‌ها هم رد می‌شوند. کانفیگ‌های «شخصی» مستثنا هستند (ممکن است سرور واقعاً در LAN باشد)."""
    h = (host or "").strip().strip("[]").rstrip(".").lower()
    if not h:
        return "خالی"
    if is_ip(h):
        a = ipaddress.ip_address(h)
        if isinstance(a, ipaddress.IPv6Address):               # ::ffff:127.0.0.1 و 64:ff9b::7f00:1 آی‌پیِ v4 را پنهان می‌کنند
            emb = a.ipv4_mapped or (ipaddress.IPv4Address(int(a) & 0xFFFFFFFF) if a in ipaddress.ip_network("64:ff9b::/96") else None)
            if emb is not None and bad_ip(str(emb)):
                return "آدرس داخلی/رزروشده"
        return "آدرس داخلی/رزروشده" if bad_ip(h) else ""
    try:
        h = h.encode("idna").decode("ascii")
    except UnicodeError:
        return "نام نامعتبر"
    if len(h) > 253:
        return "نام نامعتبر"
    if h == "localhost" or h.endswith(_INTERNAL_SUFFIXES):
        return "نام داخلی"
    labels = h.split(".")
    if len(labels) < 2 or not all(_HOST_LABEL.match(x) for x in labels) or labels[-1].isdigit():
        return "نام نامعتبر/عددی"
    return ""


def _system_resolve(host: str) -> list:
    try:
        return sorted({ai[4][0] for ai in socket.getaddrinfo(host, None, socket.AF_INET)})
    except OSError:
        return []


def doh_resolve(host: str, via_port: Optional[int] = None, timeout: float = 4.0) -> list:
    """رزولوی DoH با آی‌پی ثابتِ سرویس (نیازی به DNS محلی ندارد). اگر فیلترشکن وصل بود، از آن هم می‌گذرد."""
    for tpl in DOH_URLS:
        for route in ([via_port] if via_port else []) + [None]:
            r = http_get(tpl.format(host), route, timeout, True, 65536, {"Accept": "application/dns-json"})
            if not (200 <= r.status < 300):
                continue
            try:
                ips = [x["data"] for x in json.loads(r.body).get("Answer", [])
                       if x.get("type") == 1 and not bad_ip(x.get("data", ""))]
            except Exception:
                continue
            if ips:
                return ips
    return []


def in_cf(ip: str) -> bool:
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return any(a in ipaddress.ip_network(r) for r in CF_RANGES)


def cf_fronted(n: "Node") -> bool:
    """کانفیگِ مبتنی بر CDN (ws/grpc/... روی TLS) که آی‌پی سرورش در رنج کلودفلر است."""
    ss = n.outbound.get("streamSettings") or {}
    return (ss.get("security") == "tls" and ss.get("network") in ("ws", "grpc", "httpupgrade", "xhttp", "http")
            and bool(n.rip) and in_cf(n.rip))


def apply_ip(ob: dict, host: str, ip: str) -> None:
    """آدرس سرور را با آی‌پی عوض می‌کند و SNI/Host را روی دامنه‌ی اصلی نگه می‌دارد."""
    st = ob.get("settings", {})
    for k in ("vnext", "servers"):
        for e in st.get(k, []):
            e["address"] = ip
    if is_ip(host):
        return
    ss = ob.get("streamSettings") or {}
    tls = ss.get("tlsSettings")
    if tls is not None and not tls.get("serverName"):
        tls["serverName"] = host
    rs = ss.get("realitySettings")
    if rs is not None and not rs.get("serverName"):
        rs["serverName"] = host
    ws = ss.get("wsSettings")
    if ws is not None and not ws.setdefault("headers", {}).get("Host"):
        ws["headers"]["Host"] = host
    for k in ("httpupgradeSettings", "xhttpSettings"):
        v = ss.get(k)
        if v is not None and not v.get("host"):
            v["host"] = host
    hs = ss.get("httpSettings")
    if hs is not None and not hs.get("host"):
        hs["host"] = [host]
    gs = ss.get("grpcSettings")
    if gs is not None and not gs.get("authority"):
        gs["authority"] = host


async def tcp_rtt(host: str, port: int, timeout: float = 3.0) -> Optional[float]:
    t = time.perf_counter()
    try:
        _, w = await asyncio.wait_for(asyncio.open_connection(host, port), timeout)
        w.close()
        return (time.perf_counter() - t) * 1000
    except Exception:
        return None


def make_config(node: Node, http_port: int, socks_port: Optional[int] = None, opts: Optional[dict] = None) -> dict:
    """کانفیگ Xray. opts فقط برای بک‌اندهای اصلی است (روتینگ مستقیم .ir، DoH)؛ تست‌های موقت بدون opts."""
    inbounds = [{"tag": "http", "listen": "127.0.0.1", "port": http_port, "protocol": "http", "settings": {}}]
    if socks_port:
        inbounds.append({"tag": "socks", "listen": "127.0.0.1", "port": socks_port,
                         "protocol": "socks", "settings": {"udp": True, "auth": "noauth"}})
    ob = json.loads(json.dumps(node.outbound))
    ob["tag"] = "proxy"
    outbounds = [ob, {"protocol": "freedom", "tag": "direct"}, {"protocol": "blackhole", "tag": "block"}]
    if node.ip:
        apply_ip(ob, node.host, node.ip)
    tls = (ob.get("streamSettings") or {}).get("tlsSettings")
    if tls is not None and not tls.get("fingerprint") and DEFAULT_FP not in ("", "none"):
        tls["fingerprint"] = DEFAULT_FP          # شبیه‌ساز ClientHello مرورگر؛ ClientHello پیش‌فرضِ Go راحت شناسایی می‌شود
    idx = int(node.frag or 0)
    if idx and fragment_ok(node):
        prof = FRAG_PROFILES[min(idx, len(FRAG_PROFILES) - 1)]
        ob["streamSettings"].setdefault("sockopt", {})["dialerProxy"] = "fragment"
        outbounds.append({"tag": "fragment", "protocol": "freedom", "settings": {"fragment": dict(prof)},
                          "streamSettings": {"sockopt": {"tcpNoDelay": True}}})
    cfg: dict = {"log": {"loglevel": "none"}, "inbounds": inbounds, "outbounds": outbounds}
    opts = opts or {}
    if opts.get("routing"):
        geo = bool(opts.get("geo"))
        doms = list(opts.get("direct_domains") or [])
        if geo:
            doms.append("geosite:category-ir")
        rules = []
        blk = list(opts.get("block_domains") or []) + (["geosite:category-ads-all"] if geo and opts.get("block_ads") else [])
        if blk:                                   # مسدودسازی تبلیغات/ردیاب‌ها و دامنه‌های دلخواه (بالاترین اولویت)
            rules.append({"type": "field", "domain": blk, "outboundTag": "block"})
        if opts.get("proxy_domains"):             # دامنه‌هایی که حتماً از فیلترشکن بروند (حتی اگر .ir یا مستقیم باشند)
            rules.append({"type": "field", "domain": list(opts["proxy_domains"]), "outboundTag": "proxy"})
        if doms:
            rules.append({"type": "field", "domain": doms, "outboundTag": "direct"})
        # پاسخ جعلی DNS (10.10.34.x) برای سایت‌های مسدود: حتماً از فیلترشکن، نه مستقیم
        rules.append({"type": "field", "ip": [POISON_CIDR], "outboundTag": "proxy"})
        rules.append({"type": "field", "ip": PRIVATE_CIDRS + (["geoip:ir"] if geo else []), "outboundTag": "direct"})
        cfg["routing"] = {"domainStrategy": "IPIfNonMatch" if geo else "AsIs", "rules": rules}
    if opts.get("paranoid"):                  # حالت پارانویا: هیچ ترافیکی بیرون از تونل نریزد
        cfg.setdefault("outbounds", []).append({"protocol": "blackhole", "tag": "block6"})
        cfg.setdefault("routing", {"domainStrategy": "IPIfNonMatch", "rules": []})
        rules = cfg["routing"]["rules"]
        rules.insert(0, {"type": "field", "ip": ["::/0"], "outboundTag": "block"})     # هیچ IPv6 نریزد
        rules.insert(1, {"type": "field", "ip": ["224.0.0.0/3", "169.254.0.0/16",
                                            "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"],
                         "outboundTag": "block", "inboundTag": ["socks"]})              # لوکال از تونل نرود
        rules.insert(2, {"type": "field", "domain": ["geosite:category-ads-all"],
                         "outboundTag": "block"})                                       # تبلیغ/ردیاب
    if opts.get("doh"):
        cfg["dns"] = {"servers": ["https+local://1.1.1.1/dns-query", "localhost"]}
    return cfg


_PIDS: set = set()
_used_ports: set = set()


def _kill_pid(pid: int) -> None:
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            os.kill(pid, signal.SIGKILL)
    except Exception:
        pass


def free_port() -> int:
    while True:
        p = random.randint(20000, 45000)
        if p in _used_ports:
            continue
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", p))
            except OSError:
                continue
        _used_ports.add(p)
        return p


def raise_fd_limit() -> None:
    """سقف فایل‌های بازِ پیش‌فرض (۱۰۲۴ در لینوکس/مک) با اسکن همزمان و تب‌های زیاد پر می‌شود."""
    if resource is None:
        return
    try:
        soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
        want = 8192 if hard == resource.RLIM_INFINITY else min(hard, 8192)
        if soft != resource.RLIM_INFINITY and soft < want:
            resource.setrlimit(resource.RLIMIT_NOFILE, (want, hard))
    except (ValueError, OSError):
        pass


def _pid_mark(pid: int, on: bool) -> None:
    """هر Xray که می‌سازیم یک فایلِ خالی با نام PID در ~/.smartbypass/pids دارد (برای پاک‌سازی بعد از خرابی)."""
    try:
        d = HOME / "pids"
        if on:
            d.mkdir(parents=True, exist_ok=True)
            (d / str(pid)).touch()
        else:
            (d / str(pid)).unlink(missing_ok=True)
    except OSError:
        pass


def _proc_cmdline(pid: int) -> str:
    try:
        if os.name == "nt":
            r = subprocess.run(["powershell", "-NoProfile", "-Command",
                                f"(Get-CimInstance Win32_Process -Filter 'ProcessId={pid}').CommandLine"],
                               capture_output=True, text=True, timeout=10, creationflags=0x08000000)
            if not r.stdout.strip():          # PowerShell بسته/کند بود: wmic (در ویندوزهای قدیمی‌تر)
                r = subprocess.run(["wmic", "process", "where", f"processid={pid}", "get", "commandline", "/value"],
                                   capture_output=True, text=True, timeout=10, creationflags=0x08000000)
                return r.stdout.replace("CommandLine=", "").strip()
        else:
            r = subprocess.run(["ps", "-p", str(pid), "-o", "command="], capture_output=True, text=True, timeout=5)
        return r.stdout.strip()
    except Exception:
        return ""


def _proc_name(pid: int) -> str:
    """نام فایل اجرایی پروسه (کوچک‌حروف)؛ خالی = پروسه وجود ندارد/خوانده نشد."""
    try:
        if os.name == "nt":
            r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
                               capture_output=True, text=True, timeout=10, creationflags=0x08000000)
            line = r.stdout.strip().splitlines()[0] if r.stdout.strip() else ""
            return line.split(",")[0].strip('"').lower() if line.startswith('"') else ""
        r = subprocess.run(["ps", "-p", str(pid), "-o", "comm="], capture_output=True, text=True, timeout=5)
        return os.path.basename(r.stdout.strip()).lower()
    except Exception:
        return ""


def _is_ours(cmd: str, name: str) -> bool:
    if "sb_" in cmd and ".json" in cmd and "run" in cmd:
        return True
    # خط فرمان خوانده نشد (PowerShell/wmic خالی داد): فایل PID را خودمان نوشته‌ایم، پس نامِ هسته کافی است
    return not cmd and name.split(".")[0] in ("xray", "sing-box")


def reap_orphans() -> int:
    """Xray های بازمانده از اجرای قبلیِ بدخیم‌بسته‌شده را می‌بندد. فقط PIDهایی که خودمان ثبت کرده‌ایم و هنوز
    پروسه‌ی Xray/sing-box هستند بسته می‌شوند؛ فایلِ PID فقط پس از اطمینان از مرگ پروسه پاک می‌شود."""
    try:                                   # فایل‌های موقتِ قدیمیِ ما در temp (بیش از یک روز)
        for f in Path(tempfile.gettempdir()).glob("sb_*"):
            if time.time() - f.stat().st_mtime > 86400:
                f.unlink()
    except OSError:
        pass
    d = HOME / "pids"
    if not d.exists():
        return 0
    killed = 0
    for f in list(d.iterdir()):
        try:
            pid = int(f.name)
        except ValueError:
            continue
        if pid == os.getpid() or pid in _PIDS:
            continue                      # این پروسه‌ها زنده و مال همین اجرا هستند: فایلشان را هم نگه می‌داریم
        name = _proc_name(pid)
        if name:                          # پروسه هنوز زنده است
            if _is_ours(_proc_cmdline(pid), name):
                _kill_pid(pid)
                killed += 1
                if _proc_name(pid):       # هنوز زنده؟ فایل را نگه دار تا اجرای بعد دوباره تلاش کند
                    log(f"⚠ بستن پروسه‌ی بازمانده‌ی {pid} ({name}) موفق نبود")
                    continue
            # PID به برنامه‌ی دیگری رسیده؛ لمس نمی‌شود
        try:
            f.unlink()
        except OSError:
            pass
    if killed:
        log(f"🧹 {killed} پروسه‌ی Xrayِ بازمانده از اجرای قبلی بسته شد")
    return killed


def port_free(p: int) -> bool:
    try:
        with socket.socket() as sk:
            sk.bind(("127.0.0.1", p))
        return True
    except OSError:
        return False


def parse_listening_pid(text: str, port: int) -> int:
    """PID پروسه‌ای را که پورت را شنود می‌کند از خروجی netstat -ano (ویندوز)، ss یا lsof درمی‌آورد؛ 0 = پیدا نشد.
    (netstat در ویندوزهای غیرانگلیسی کلمه‌ی وضعیت را ترجمه می‌کند؛ پس به آن تکیه نمی‌کنیم: شنونده یعنی آدرس مقابل «:0».)"""
    for ln in text.splitlines():
        m_ = re.match(r"^\s*TCP\s+\S+:(\d+)\s+\S+:0\s+\S+\s+(\d+)\s*$", ln)
        if m_ and int(m_.group(1)) == port:
            return int(m_.group(2))
        if f":{port} " in ln + " " and "pid=" in ln:
            m_ = re.search(r"pid=(\d+)", ln)
            if m_:
                return int(m_.group(1))
    m_ = re.search(r"^p(\d+)$", text, re.M)          # lsof -Fp
    return int(m_.group(1)) if m_ and "pid=" not in text else 0


def port_owner(port: int) -> str:
    """نام و PID پروسه‌ای که پورت را گرفته (برای پیام خطای روشن)؛ در صورت ناتوانی رشته‌ی خالی."""
    try:
        pid, name = 0, ""
        if os.name == "nt":
            kw = {"creationflags": 0x08000000}
            out = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True, timeout=10, **kw).stdout
            pid = parse_listening_pid(out, port)
            if pid:
                t_ = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
                                    capture_output=True, text=True, timeout=10, **kw).stdout
                m_ = re.match(r'\s*"([^"]+)"', t_)
                name = m_.group(1) if m_ else ""
        else:
            ss, lsof = shutil.which("ss"), shutil.which("lsof")
            if ss:
                pid = parse_listening_pid(subprocess.run([ss, "-H", "-ltnp", f"sport = :{port}"], capture_output=True,
                                                         text=True, timeout=5).stdout, port)
            elif lsof:
                pid = parse_listening_pid(subprocess.run([lsof, "-nP", f"-iTCP:{port}", "-sTCP:LISTEN", "-Fp"],
                                                         capture_output=True, text=True, timeout=5).stdout, port)
            if pid:
                name = subprocess.run(["ps", "-p", str(pid), "-o", "comm="], capture_output=True, text=True, timeout=5).stdout.strip()
        return f"{name or '?'} (PID {pid})" if pid else ""
    except Exception:
        return ""


def panel_alive(port: int) -> bool:
    """آیا همین الان یک پنل گرافیکیِ SmartBypass روی این پورت بالاست؟ (بدون تکیه بر خط فرمان پروسه‌ها)"""
    r = http_get(f"http://127.0.0.1:{port}/api/status", None, 1.5, True, 1 << 20)
    if not (200 <= r.status < 300):
        return False
    try:
        d = json.loads(r.body)
    except ValueError:
        return False
    return isinstance(d, dict) and d.get("gui") is True and "version" in d


class History:
    """تاریخچه‌ی ۲۴ ساعته‌ی تأخیر/سرعت (هر ۳۰ ثانیه یک نمونه) برای نمودار «چه ساعتی شبکه ضعیف است»."""
    SAMPLE = 30
    KEEP = 86400
    FIELDS = ("lat", "speed", "down")   # ترتیب ستون‌ها پس از زمان

    def __init__(self):
        self.pts: list = []                # [t, lat|None, speed|None, down_mbps|None]
        self.loaded = False
        self.last_save = 0.0

    def _file(self) -> Path:
        return HOME / "history.json"

    def load(self) -> None:
        self.loaded = True
        try:
            raw = json.loads(self._file().read_text())
            now = time.time()
            out = []
            for r in raw if isinstance(raw, list) else []:
                rec = self._parse_point(r, now)
                if rec is not None:
                    out.append(rec)
            self.pts = sorted(out)[-(self.KEEP // self.SAMPLE):]
        except Exception:
            self.pts = []

    def _parse_point(self, r, now: float):
        """اعتبارسنجی عمومی یک نمونه‌ی تاریخچه: (زمان، {معیار: عدد})؛ سازگار با رکوردهای قدیمی."""
        if not isinstance(r, (list, tuple)) or len(r) < 2:
            return None
        ts = r[0]
        if not isinstance(ts, (int, float)) or now - ts >= self.KEEP:
            return None
        vals = {}
        for k, v in zip(self.FIELDS, r[1:]):
            vals[k] = float(v) if isinstance(v, (int, float)) else None
        return [float(ts)] + [vals.get(k) for k in self.FIELDS]

    def add(self, lat, speed, down, now: Optional[float] = None) -> None:
        if not self.loaded:
            self.load()
        now = now or time.time()
        self.pts.append([now, lat, speed, down])
        cut = now - self.KEEP
        while self.pts and self.pts[0][0] < cut:
            self.pts.pop(0)
        if now - self.last_save > 300:
            self.save()

    def save(self) -> None:
        self.last_save = time.time()
        try:
            HOME.mkdir(parents=True, exist_ok=True)
            atomic_write(self._file(), json.dumps([[round(r[0]), *(None if x is None else round(x, 2) for x in r[1:])]
                                                   for r in self.pts]).encode())
        except Exception:
            pass

    def query(self, span: float, buckets: int = 120, now: Optional[float] = None) -> dict:
        if not self.loaded:
            self.load()
        now = now or time.time()
        start = now - span
        step = span / buckets
        acc = [[[], [], []] for _ in range(buckets)]
        total = conn = 0
        hours: dict = {}
        for t, lat, sp, dn in self.pts:
            if t < start:
                continue
            i = min(int((t - start) / step), buckets - 1)
            total += 1
            if lat is not None:
                conn += 1
                acc[i][0].append(lat)
            if sp is not None:
                acc[i][1].append(sp)
            if dn is not None:
                acc[i][2].append(dn)
            if lat is not None:
                hh = time.localtime(t).tm_hour
                hours.setdefault(hh, [[], []])
                hours[hh][0].append(lat)
                if sp is not None:
                    hours[hh][1].append(sp)

        def avg(v):
            return round(sum(v) / len(v), 2) if v else None
        lat = [avg(b[0]) for b in acc]
        spd = [avg(b[1]) for b in acc]
        dn = [avg(b[2]) for b in acc]
        lv = [x for x in lat if x is not None]
        sv = [x for x in spd if x is not None]
        hr = [{"h": h, "lat": avg(v[0]), "speed": avg(v[1]), "n": len(v[0])} for h, v in sorted(hours.items())]
        ok = [x for x in hr if x["speed"] is not None and x["n"] >= 4]
        summ = {"samples": total, "uptime": round(conn / total, 3) if total else None,
                "lat_avg": avg(lv), "lat_max": max(lv) if lv else None,
                "speed_avg": avg(sv), "speed_max": max(sv) if sv else None,
                "best_hour": max(ok, key=lambda x: x["speed"])["h"] if ok else None,
                "worst_hour": min(ok, key=lambda x: x["speed"])["h"] if ok else None}
        return {"span": span, "step": step, "t0": start, "lat": lat, "speed": spd, "down": dn, "hours": hr, "summary": summ}


HIST = History()


def ip_in_ranges(ip: str, cidrs: list) -> bool:
    try:
        import ipaddress
        a = ipaddress.ip_address(ip.strip())
        return any(a in ipaddress.ip_network(c, strict=False) for c in cidrs if (":" in c) == (a.version == 6))
    except ValueError:
        return False


def _curl_ip(url: str, v6: bool = False) -> str:
    """آی‌پیِ دیده‌شده از مسیر «معمولیِ سیستم» (curl پروکسی سیستم را نمی‌شناسد؛ فقط TUN آن را می‌گیرد)."""
    exe = shutil.which("curl")
    if not exe:
        return ""
    try:
        kw = {"creationflags": 0x08000000} if os.name == "nt" else {}
        r = subprocess.run([exe, "-6" if v6 else "-4", "-s", "-m", "8", url], capture_output=True, text=True, timeout=12, **kw)
        t = r.stdout.strip()
        return t if re.fullmatch(r"[0-9a-fA-F:.]{3,45}", t) else ""
    except Exception:
        return ""


def _nslookup(domain: str) -> tuple:
    """(سرور DNS، فهرست پاسخ‌ها) از nslookup سیستم؛ nslookup خودش از TUN رد می‌شود (برخلاف پایتونِ مستثنا)."""
    exe = shutil.which("nslookup")
    if not exe:
        return "", []
    try:
        kw = {"creationflags": 0x08000000} if os.name == "nt" else {}
        r = subprocess.run([exe, domain], capture_output=True, text=True, timeout=15, **kw)
    except Exception:
        return "", []
    out = r.stdout.replace("\r", "")
    server = ""
    m = re.search(r"Address:\s*([0-9a-fA-F:.#]+)", out)
    if m:
        server = m[1].split("#")[0]
    body = out.split("Name:", 1)[1] if "Name:" in out else ""
    ans = re.findall(r"([0-9]{1,3}(?:\.[0-9]{1,3}){3}|[0-9a-fA-F]*:[0-9a-fA-F:]+)", body)
    return server, ans


def leak_test(proxy_port: Optional[int], tun_on: bool, geo_dir: Optional[str]) -> list:
    """تست نشت IP/DNS؛ خروجی: خط‌های قابل نمایش (✓ سالم، ⚠ نشت، ℹ توضیح)."""
    L: list = []
    iran: list = []
    if geo_dir:
        try:
            iran = geo_cidrs(str(Path(geo_dir) / "geoip.dat"), "IR")
        except Exception:
            iran = []

    def fetch(pp):
        r = http_get("https://api.ipify.org", pp, 10.0, True, 256)
        return r.body.decode("ascii", "ignore").strip() if 200 <= r.status < 300 else ""
    direct = fetch(None)
    via = fetch(proxy_port) if proxy_port else ""
    L.append("— IP —")
    L.append(f"IP واقعی شما (مسیر مستقیمِ خودِ برنامه): {direct or 'نامشخص'}")
    if proxy_port:
        L.append((f"✓ IP خروجی فیلترشکن: {via}" if via and via != direct else
                  f"⚠ IP خروجی فیلترشکن: {via or 'نامشخص'} (با IP واقعی یکی است یا دریافت نشد)"))
    else:
        L.append("ℹ اتصالی فعال نیست؛ تست فیلترشکن انجام نشد.")
    sysv4 = _curl_ip("https://api.ipify.org")
    sysv6 = _curl_ip("https://api6.ipify.org", True)

    def leaky(ip: str) -> bool:
        if iran:
            return ip_in_ranges(ip, iran)
        return ip == direct
    if not sysv4:
        L.append("ℹ تست مسیر سیستم (curl) در دسترس نبود؛ این بخش رد شد.")
    elif leaky(sysv4):
        if tun_on:
            L.append(f"⚠ TUN روشن است ولی IPv4 برنامه‌های بدون پروکسی هنوز واقعی است: {sysv4}")
        else:
            L.append(f"ℹ برنامه‌های بدون پروکسی (مثل curl و بازی‌ها) مستقیم می‌روند: {sysv4} — برای پوشش کل سیستم TUN را روشن کنید.")
    else:
        L.append(f"✓ ترافیک برنامه‌های بدون پروکسی هم از فیلترشکن می‌گذرد: {sysv4}")
    if sysv6:
        if leaky(sysv6):
            L.append(f"⚠ نشت IPv6: {sysv6} (آدرس واقعی/ایرانی). IPv6 را در کارت شبکه خاموش کنید یا TUN را روشن کنید.")
        else:
            L.append(f"✓ IPv6 سیستم از فیلترشکن می‌گذرد: {sysv6}")
    else:
        L.append("✓ IPv6 سیستم آدرسی نداد (نشتی دیده نشد).")
    L.append("— DNS —")
    server, ans = _nslookup("twitter.com")
    if not ans:
        L.append("ℹ nslookup پاسخی نداد؛ تست DNS رد شد.")
    else:
        poisoned = any(a.startswith("10.10.34.") for a in ans)
        fake = any(a.startswith(("198.18.", "198.19.")) or a.lower().startswith("fc00:") for a in ans)
        L.append(f"سرور DNS سیستم: {server or 'نامشخص'} — پاسخ برای twitter.com: {', '.join(ans[:3])}")
        if poisoned:
            L.append("⚠ نشت DNS: پاسخِ جعلیِ ISP (10.10.34.x) آمد؛ DNS سیستم از تونل رد نمی‌شود. TUN را روشن کنید.")
        elif fake:
            L.append("✓ DNS از داخل تونل حل می‌شود (fake-ip)؛ ISP سؤال DNS شما را نمی‌بیند.")
        else:
            L.append("ℹ پاسخِ واقعی و بدون سانسور آمد؛ احتمالاً DNS شما از مسیری غیر از ISP (مثلاً DoH/VPN) می‌رود.")
    return L


def running_panel_version(port: int) -> str:
    """نسخه‌ی پنلِ در حال اجرا ("" = ناشناخته)."""
    r = http_get(f"http://127.0.0.1:{port}/api/status", None, 2.0, True, 1 << 20)
    try:
        d = json.loads(r.body) if 200 <= r.status < 300 else {}
        return str(d.get("version", "")) if isinstance(d, dict) else ""
    except ValueError:
        return ""


def replace_old_instance(pid: int, port: int) -> bool:
    """نسخه‌ی قدیمیِ برنامه هنوز در پس‌زمینه باز است (پنل را فقط پنهان/بسته‌ی ظاهری کرده‌اید) و نسخه‌ی تازه را قبول نمی‌کند.
    اول مؤدبانه خروج می‌خواهیم (پروکسی سیستم و Xray ها تمیز بسته می‌شوند)، اگر نشد پروسه‌ی قدیمی بسته می‌شود.
    True = قفل آزاد شد و می‌توانیم ادامه دهیم."""
    try:
        import urllib.request
        rq = urllib.request.Request(f"http://127.0.0.1:{port}/api/quit", data=b"{}", method="POST",
                                    headers={"X-SB": "1", "Content-Type": "application/json"})
        urllib.request.urlopen(rq, timeout=3).read()
    except Exception:
        pass
    for _ in range(40):                       # تا ~۱۰ ثانیه صبر برای خروج تمیز
        time.sleep(0.25)
        if acquire_instance_lock() == 0:
            return True
    if pid > 0 and pid != os.getpid() and _proc_name(pid):
        _kill_pid(pid)
        for _ in range(20):
            time.sleep(0.25)
            if acquire_instance_lock() == 0:
                return True
    return False


def fatal_gui(msg: str) -> None:
    """نسخه‌ی گرافیکی در ویندوز بدون کنسول اجرا می‌شود؛ خطای راه‌اندازی باید دیده شود، نه بی‌صدا گم شود."""
    log(f"خطای راه‌اندازی: {msg}")
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, msg, "SmartBypass", 0x10)
            return
        except Exception:
            pass
    try:
        print(msg, file=sys.stderr)
    except Exception:
        pass


_LOCK_FH = None


def acquire_instance_lock() -> int:
    """0 = قفل گرفته شد؛ وگرنه PID نسخه‌ی در حال اجرا (یا -1 اگر ناشناخته). قفل واقعیِ سطح سیستم‌عامل است
    (flock / msvcrt.locking) و با مردن پروسه — حتی با kill -9 — خودکار آزاد می‌شود؛ نیازی به حدس زدن از روی خط فرمان نیست."""
    global _LOCK_FH
    if _LOCK_FH is not None:
        return 0
    try:
        HOME.mkdir(parents=True, exist_ok=True)
        fh = open(HOME / "instance.lock", "a+")
        try:
            if os.name == "nt":
                import msvcrt
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            fh.close()
            try:
                pid = int((HOME / "instance.pid").read_text().strip())
            except (OSError, ValueError):
                pid = 0
            return pid if pid > 0 else -1
        (HOME / "instance.pid").write_text(str(os.getpid()))
        _LOCK_FH = fh
    except Exception:
        pass          # هر مشکل غیرمنتظره: کاربر را بی‌دلیل بلاک نمی‌کنیم
    return 0


def release_instance_lock() -> None:
    global _LOCK_FH
    fh, _LOCK_FH = _LOCK_FH, None
    try:
        if fh is not None:
            fh.close()                      # بستن فایل، قفل را آزاد می‌کند
        pf = HOME / "instance.pid"
        if pf.exists() and pf.read_text().strip() == str(os.getpid()):
            pf.unlink()
    except OSError:
        pass


_WIN_HANDLER = None


def _install_win_ctrl_handler() -> None:
    """ویندوز: بستن پنجره‌ی کنسول/خروج از حساب/خاموشی، برنامه را بدون اجرای atexit می‌کُشد؛ این هندلر قبلش
    پروکسی سیستم را برمی‌گرداند و Xray ها را می‌بندد."""
    global _WIN_HANDLER
    try:
        import ctypes
        proto = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_uint)

        def h(ev):
            if ev in (2, 5, 6):          # CLOSE / LOGOFF / SHUTDOWN
                # این رویدادها روی رشته‌ی خودِ ویندوز اجرا می‌شوند: کارِ سنگین (netsh) اینجا مسدود می‌شود و
                # اگر نرسد، kill switch / پروکسی سیستم روی سیستم می‌ماند و اینترنت بسته می‌شود. پس فقط کارِ سریع.
                threading.Thread(target=_cleanup, daemon=False).start()
            return 0
        _WIN_HANDLER = proto(h)
        ctypes.windll.kernel32.SetConsoleCtrlHandler(_WIN_HANDLER, True)
    except Exception:
        pass


async def ensure_xray(a, force: bool = False, proxy_port: Optional[int] = None) -> str:
    exe = ("xray" + _EXE_SUFFIX_OVERRIDE) if _EXE_SUFFIX_OVERRIDE is not None else ("xray.exe" if os.name == "nt" else "xray")
    HOME.mkdir(parents=True, exist_ok=True)
    if a.xray_path:
        return a.xray_path
    found = str(HOME / exe) if (HOME / exe).exists() else shutil.which("xray")   # نسخه‌ی مدیریت‌شده‌ی خودمان اول
    if found and not force:
        return found
    arm = platform.machine().lower() in ("arm64", "aarch64")
    asset = {
        "Windows": "Xray-windows-64.zip",
        "Linux": "Xray-linux-arm64-v8a.zip" if arm else "Xray-linux-64.zip",
        "Darwin": "Xray-macos-arm64-v8a.zip" if arm else "Xray-macos-64.zip",
    }.get(platform.system())
    if not asset:
        raise EngineError("سیستم‌عامل پشتیبانی نمی‌شود؛ xray را دستی نصب کنید یا --xray-path بدهید.")

    def install(blob: bytes) -> str:
        try:
            with zipfile.ZipFile(io.BytesIO(blob)) as z:
                blobs = {n_: z.read(n_) for n_ in z.namelist() if n_ in (exe, "geoip.dat", "geosite.dat")}
        except zipfile.BadZipFile:
            raise EngineError(f"فایل {asset} کامل/سالم نیست (دانلود نیمه‌کاره؟). دوباره تلاش کنید.")
        if exe not in blobs:
            raise EngineError(f"فایل {exe} داخل {asset} پیدا نشد.")
        for name, data in blobs.items():
            if name != exe and (HOME / name).exists():
                continue                      # فهرست ایرانیِ موجود با فایل عمومیِ داخل zip جایگزین نشود
            atomic_write(HOME / name, data, 0o755 if name == exe else None)
        return str(HOME / exe)

    # ۱) بسته‌ای که کاربر خودش دانلود کرده (پوشه‌ی برنامه یا Downloads) — بدون نیاز به شبکه
    stem = asset[:-4]
    local = find_local_archive(re.compile(rf"^{re.escape(stem)}( \(\d+\))?\.zip$", re.I))
    if local is not None:
        try:
            r_ = install(local.read_bytes())
            log(f"Xray از فایل دانلودشده‌ی شما نصب شد: {local}")
            return r_
        except EngineError as e:
            log(f"⚠ فایل {local.name} قابل استفاده نبود ({e}); دانلود از اینترنت امتحان می‌شود")

    ports = [proxy_port, None] if proxy_port else [None]
    url = f"https://github.com/XTLS/Xray-core/releases/latest/download/{asset}"
    log(f"دانلود Xray-core ... ({asset})")
    body, why = await arun(download_resumable, url, ports, 0)
    if body is None:
        raise EngineError(f"دانلود Xray ناموفق بود ({why}). فایل {asset} را با مرورگر از GitHub بگیرید و در پوشه‌ی Downloads "
                          f"یا {HOME} بگذارید؛ برنامه خودش پیدایش می‌کند (یا {exe} را مستقیم در {HOME} بگذارید).")
    check_sha256(body, await fetch_sha256(url + ".dgst", asset, ports), asset)
    return install(body)


def find_geo(xray: str) -> Optional[str]:
    """پوشه‌ای که هم geoip.dat و هم geosite.dat در آن است (کنار xray، پوشه‌ی برنامه، یا مسیرهای معمول)."""
    cands = []
    env = os.environ.get("XRAY_LOCATION_ASSET")
    if env:
        cands.append(Path(env))
    try:
        cands.append(Path(xray).resolve().parent)
    except OSError:
        pass
    cands += [HOME, Path("/usr/local/share/xray"), Path("/usr/share/xray"), Path("/opt/xray")]
    for d in cands:
        if (d / "geoip.dat").exists() and (d / "geosite.dat").exists():
            return str(d)
    return None


async def ensure_geo(xray: str) -> Optional[str]:
    d = find_geo(xray)
    if d:
        return d
    HOME.mkdir(parents=True, exist_ok=True)
    log("فایل‌های geo پیدا نشد؛ دانلود فهرست ایران ...")
    for name, url in GEO_URLS.items():
        r = await arun(http_get, url, None, 120.0, True, 60 << 20)
        if not (200 <= r.status < 300) or len(r.body) < 100_000:
            return None
        try:
            check_sha256(r.body, await fetch_sha256(url + ".sha256sum", name), name)
        except EngineError as e:
            log(f"✗ {e} (مسیریابی ایران بدون فایل geo ادامه می‌یابد)")
            return None
        atomic_write(HOME / name, r.body)
    return find_geo(xray)


def validate_geo(xray: str, opts: dict) -> bool:
    """با `xray run -test` مطمئن می‌شویم کانفیگِ دارای geosite/geoip در این نسخه و این فایل‌ها معتبر است."""
    dummy = parse_any("vless://u@127.0.0.1:1?type=tcp&security=none#t")
    fd, path = tempfile.mkstemp(suffix=".json", prefix="sb_t_")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(make_config(dummy, 1, None, opts), f)
        env = dict(os.environ, XRAY_LOCATION_ASSET=opts["asset_dir"]) if opts.get("asset_dir") else None
        kw = {"creationflags": 0x08000000} if os.name == "nt" else {}
        r = subprocess.run([xray, "run", "-test", "-c", path], capture_output=True, timeout=20, env=env, **kw)
        return r.returncode == 0
    except Exception:
        return False
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


SINGBOX_API = "https://api.github.com/repos/SagerNet/sing-box/releases/latest"


def make_singbox_config(node: Node, http_port: int, socks_port: Optional[int] = None, opts: Optional[dict] = None) -> dict:
    ob = json.loads(json.dumps(node.outbound["singbox"]))
    ob["tag"] = "proxy"
    if node.ip:
        ob["server"] = node.ip
        tls = ob.get("tls")
        if tls is not None and not tls.get("server_name") and not is_ip(node.host):
            tls["server_name"] = node.host
    inbounds = [{"type": "http", "tag": "in-http", "listen": "127.0.0.1", "listen_port": http_port}]
    if socks_port:
        inbounds.append({"type": "socks", "tag": "in-socks", "listen": "127.0.0.1", "listen_port": socks_port})
    rules: list = []
    opts = opts or {}
    if opts.get("routing"):
        suf = []
        for d in opts.get("direct_domains") or []:
            if d.startswith("domain:"):
                v = d[len("domain:"):]
                suf.append(v if "." in v else "." + v)       # TLD (مثل ir) فقط به‌صورت پسوند
        if suf:
            rules.append({"domain_suffix": suf, "outbound": "direct"})
        rules.append({"ip_cidr": PRIVATE_CIDRS, "outbound": "direct"})
    return {"log": {"level": "error"}, "inbounds": inbounds,
            "outbounds": [ob, {"type": "direct", "tag": "direct"}],
            "route": {"rules": rules, "final": "proxy"}}


def find_singbox(a=None) -> Optional[str]:
    exe = "sing-box.exe" if os.name == "nt" else "sing-box"
    p = getattr(a, "singbox_path", None) if a is not None else None
    if p:
        return p
    if (HOME / exe).exists():
        return str(HOME / exe)
    return shutil.which("sing-box")


def find_local_archive(pat) -> Optional[Path]:
    """جدیدترین بسته‌ی sing-box که کاربر خودش دانلود کرده (پوشه‌ی برنامه، Downloads، پوشه‌ی جاری)."""
    best, bt = None, 0.0
    for d in (HOME, Path.home() / "Downloads", Path.cwd()):
        try:
            for f in d.iterdir():
                if f.is_file() and pat.match(f.name) and f.stat().st_mtime > bt:
                    best, bt = f, f.stat().st_mtime
        except OSError:
            continue
    return best


def extract_exe(blob: bytes, name: str, exe: str) -> bytes:
    data = None
    try:
        if name.endswith(".zip"):
            with zipfile.ZipFile(io.BytesIO(blob)) as z:
                for nm in z.namelist():
                    if os.path.basename(nm) == exe:
                        data = z.read(nm)
        else:
            with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as t_:
                for m_ in t_.getmembers():
                    if m_.isfile() and os.path.basename(m_.name) == exe:
                        data = t_.extractfile(m_).read()
    except (zipfile.BadZipFile, tarfile.TarError, EOFError, OSError):
        raise EngineError("بسته‌ی sing-box کامل/سالم نیست؛ دوباره دانلود کنید.")
    if not data:
        raise EngineError("فایل اجرایی داخل بسته‌ی sing-box پیدا نشد.")
    return data


def extract_dlls(blob: bytes, name: str) -> dict:
    """DLL های کنار sing-box.exe در بسته‌ی ویندوز (مثل libcronet.dll) — برخی نسخه‌ها برای اجرا لازم دارند."""
    out: dict = {}
    try:
        if name.endswith(".zip"):
            with zipfile.ZipFile(io.BytesIO(blob)) as z:
                for nm in z.namelist():
                    if nm.lower().endswith(".dll") and nm.count("/") <= 1:
                        out[os.path.basename(nm)] = z.read(nm)
    except (zipfile.BadZipFile, OSError):
        pass
    return out


def download_resumable(url: str, ports: list, size: int = 0, total: float = 600.0) -> tuple:
    """دانلود فایل بزرگ با ادامه‌ی دانلود (Range) و تلاش مجدد؛ هر تلاش یک پورت پروکسی (یا مستقیم) را امتحان می‌کند.
    برمی‌گرداند (bytes | None، علت‌ی شکست)."""
    buf = bytearray()
    why = "پاسخی نیامد"
    end = time.time() + total
    attempt = 0
    while time.time() < end and attempt < 12 and not STOP.is_set():
        pp = ports[attempt % len(ports)]
        attempt += 1
        cur = url
        conn = None
        try:
            for _ in range(6):                                  # ریدایرکت‌ها
                u = urlparse(cur)
                conn = _open(u, pp, 30.0)
                hd = dict(HDRS)
                if buf:
                    hd["Range"] = f"bytes={len(buf)}-"
                conn.request("GET", _target(u, bool(pp)), headers=hd)
                resp = conn.getresponse()
                loc = resp.getheader("Location")
                if resp.status in (301, 302, 303, 307, 308) and loc:
                    cur = urljoin(cur, loc)
                    conn.close()
                    conn = None
                    continue
                break
            if buf and resp.status != 206:
                buf.clear()                                     # سرور Range را نپذیرفت (پاسخ بدون 206 = کل فایل): از اول
            elif not (200 <= resp.status < 300):
                why = f"HTTP {resp.status}"
                continue
            while time.time() < end and not STOP.is_set():
                ch = resp.read(65536)
                if not ch:
                    break
                buf += ch
            if size and len(buf) < size:
                why = f"ناقص ماند ({len(buf)} از {size} بایت)"
                continue
            if len(buf) > 100_000:
                return bytes(buf), ""
            why = "فایل خالی/کوچک"
        except (OSError, http.client.HTTPException, ValueError) as e:
            why = f"{type(e).__name__}: {str(e)[:80]}"
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
        time.sleep(min(2.0 * attempt, 6.0))
    return None, why


async def ensure_singbox(a, force: bool = False, proxy_port: Optional[int] = None) -> str:
    """sing-box را پیدا می‌کند یا آخرین نسخه را از GitHub می‌گیرد (نام فایل شامل نسخه است؛ پس از API استفاده می‌شود)."""
    # نام فایل اجرایی داخل بسته‌ی sing-box: روی ویندوز sing-box.exe، بقیه sing-box.
    # _EXE_SUFFIX_OVERRIDE فقط برای تست‌ها است (تا تستِ بسته‌ی لینوکسی روی ویندوز هم کار کند).
    exe = ("sing-box" + _EXE_SUFFIX_OVERRIDE) if _EXE_SUFFIX_OVERRIDE is not None else ("sing-box.exe" if os.name == "nt" else "sing-box")
    HOME.mkdir(parents=True, exist_ok=True)
    found = find_singbox(a)
    if found and not force:
        return found
    os_name = {"Windows": "windows", "Linux": "linux", "Darwin": "darwin"}.get(platform.system())
    mach = platform.machine().lower()
    arch = "arm64" if mach in ("arm64", "aarch64") else ("amd64" if mach in ("x86_64", "amd64") else None)
    if not os_name or not arch:
        raise EngineError("سیستم‌عامل/معماری برای دریافت خودکار sing-box پشتیبانی نمی‌شود؛ --sing-box-path بدهید.")
    log("دریافت sing-box (برای Hysteria2/TUIC) ...")
    ports = [proxy_port, None] if proxy_port else [None]       # GitHub مستقیم فیلتر است؛ از خودِ فیلترشکنِ در حال اجرا استفاده می‌کنیم
    pat = re.compile(rf"^sing-box-[0-9][\w.\-]*?-{os_name}-{arch}( \(\d+\))?\.(zip|tar\.gz)$")

    # ۱) بسته‌ای که کاربر خودش دانلود کرده (پوشه‌ی برنامه یا Downloads) — بدون نیاز به شبکه
    local = find_local_archive(pat)
    if local is not None:
        try:
            blob_ = local.read_bytes()
            data = extract_exe(blob_, local.name, exe)
            for dn, dd in extract_dlls(blob_, local.name).items():
                atomic_write(HOME / dn, dd)
            atomic_write(HOME / exe, data, 0o755)
            log(f"sing-box از فایل دانلودشده‌ی شما نصب شد: {local}")
            return str(HOME / exe)
        except EngineError as e:
            log(f"⚠ فایل {local.name} قابل استفاده نبود ({e}); دانلود از اینترنت امتحان می‌شود")

    async def fetch(url, timeout, limit, hdrs=None):
        r = None
        for pp in ports:
            r = await arun(http_get, url, pp, timeout, True, limit, hdrs)
            if 200 <= r.status < 300 and r.body:
                return r
        return r

    r = await fetch(SINGBOX_API, 30.0, 5 << 20, {"Accept": "application/vnd.github+json"})
    if r is None or not (200 <= r.status < 300):
        raise EngineError("دریافت فهرست نسخه‌های sing-box از GitHub ممکن نشد (فیلتر؟)"
                          + ("" if proxy_port else " — اول به یک کانفیگ وصل شوید و دوباره امتحان کنید")
                          + f". یا خودتان از github.com/SagerNet/sing-box/releases فایل sing-box-…-{os_name}-{arch}.zip را بگیرید و "
                          f"در پوشه‌ی Downloads یا {HOME} بگذارید؛ برنامه خودش پیدایش می‌کند (راهنما: MANUAL-INSTALL-fa.md).")
    asset = next((x for x in json.loads(r.body).get("assets", []) if pat.match(x.get("name", ""))), None)
    if asset is None:
        raise EngineError(f"فایل مناسب {os_name}-{arch} در آخرین نسخه‌ی sing-box پیدا نشد.")
    body, why = await arun(download_resumable, asset["browser_download_url"], ports, int(asset.get("size") or 0))
    if body is None:
        raise EngineError(f"دانلود sing-box ناموفق بود ({why}). فایل {asset['name']} را با مرورگر بگیرید و در پوشه‌ی Downloads "
                          f"یا {HOME} بگذارید؛ برنامه خودش پیدایش می‌کند.")
    dg = str(asset.get("digest") or "")                       # GitHub: "sha256:<hex>"
    check_sha256(body, dg.split(":", 1)[1] if dg.lower().startswith("sha256:") else "", asset["name"])
    data = extract_exe(body, asset["name"], exe)
    for dn, dd in extract_dlls(body, asset["name"]).items():
        atomic_write(HOME / dn, dd)
    atomic_write(HOME / exe, data, 0o755)
    return str(HOME / exe)


class XrayProc:
    def __init__(self, xray: str, node: Optional[Node], http_port: int, socks_port: Optional[int] = None,
                 opts: Optional[dict] = None):
        self.xray, self.node, self.http_port, self.socks_port, self.opts = xray, node, http_port, socks_port, opts
        self.proc: Optional[subprocess.Popen] = None
        self.cfg: Optional[str] = None
        self.errf: Optional[str] = None
        self.last_err = ""

    def alive(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def _build_cfg(self) -> dict:
        return make_config(self.node, self.http_port, self.socks_port, self.opts)

    def _argv(self) -> list:
        return [self.xray, "run", "-c", self.cfg]

    async def _ready(self) -> bool:
        try:
            _, w = await asyncio.open_connection("127.0.0.1", self.http_port)
            w.close()
            return True
        except OSError:
            return False

    async def start(self) -> bool:
        cfg = self._build_cfg()
        fd, self.cfg = tempfile.mkstemp(suffix=".json", prefix="sb_")
        with os.fdopen(fd, "w") as f:
            json.dump(cfg, f)
        kw = {"creationflags": 0x08000000} if os.name == "nt" else {}
        if self.opts and self.opts.get("asset_dir"):
            kw["env"] = dict(os.environ, XRAY_LOCATION_ASSET=self.opts["asset_dir"])
        try:
            ef = tempfile.NamedTemporaryFile(prefix="sb_e_", suffix=".txt", delete=False)
            self.errf = ef.name
            try:
                self.proc = subprocess.Popen(self._argv(), stdin=subprocess.DEVNULL,
                                             stdout=subprocess.DEVNULL, stderr=ef, **kw)
            finally:
                ef.close()
        except OSError:
            await self.stop()
            return False
        _PIDS.add(self.proc.pid)
        _pid_mark(self.proc.pid, True)
        for _ in range(50):
            if self.proc.poll() is not None:
                break
            if await self._ready():
                return True
            await asyncio.sleep(0.1)
        try:
            if self.errf:
                self.last_err = Path(self.errf).read_text(errors="ignore")[:600]
                if not isinstance(self, TunProc):
                    _note_xray_error(self.last_err)
        except OSError:
            pass
        await self.stop()
        return False

    async def stop(self) -> None:
        """توقف Xray. پاک‌سازی ثبت‌ها (PID، فایل‌ها، پورت‌ها) در finally است تا حتی اگر این کار وسط انتظار لغو شود، اجرا شود."""
        p = self.proc
        try:
            if p is not None and p.poll() is None:
                try:
                    p.terminate()
                except OSError:
                    pass
                for _ in range(30):
                    if p.poll() is not None:
                        break
                    await asyncio.sleep(0.1)
        finally:
            if p is not None:
                if p.poll() is None:
                    _kill_pid(p.pid)
                _PIDS.discard(p.pid)
                _pid_mark(p.pid, False)
            if self.cfg:
                try:
                    os.remove(self.cfg)
                except OSError:
                    pass
                self.cfg = None
            if self.errf:
                try:
                    os.remove(self.errf)
                except OSError:
                    pass
                self.errf = None
            _used_ports.discard(self.http_port)
            if self.socks_port:
                _used_ports.discard(self.socks_port)


_LAST_NID = ""


def net_id() -> str:
    """شناسه‌ی شبکه = سه بایت اولِ آی‌پی محلی. آی‌پیِ کارت TUN خودمان شبکه‌ی جدید حساب نمی‌شود."""
    global _LAST_NID
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sk:
            sk.connect(("8.8.8.8", 80))
            nid = ".".join(sk.getsockname()[0].split(".")[:3])
    except OSError:
        return "offline"
    if nid == TUN_PREFIX:
        return _LAST_NID or "offline"
    _LAST_NID = nid
    return nid


HTTPS_PORT = 443                                    # پورت استاندارد HTTPS (IANA)
CF_TLS_PORTS = frozenset({8443, 2053, 2083, 2087, 2096})   # پورت‌های TLS کلادفلر


def port_tag(port: int) -> str:
    """برچسب پورت برای آمار Knowledge: پیش‌فرض HTTPS، پورت‌های TLS کلادفلر، یا سایر."""
    if port == HTTPS_PORT:
        return "443"
    if port in CF_TLS_PORTS:
        return "cf"
    return "other"


def features(n: "Node") -> list:
    tag = port_tag(n.port)
    if n.engine == "singbox":
        return [f"proto={n.outbound['protocol']}", "sec=quic", "net=udp", f"port={tag}"]
    ss = n.outbound.get("streamSettings") or {}
    return [f"proto={n.outbound['protocol']}", f"sec={ss.get('security', 'none')}",
            f"net={ss.get('network', 'tcp')}", f"port={tag}"]


class Knowledge:
    """آمار یادگیری‌شده «روی همین شبکه»: نرخ موفقیت هر ویژگیِ کانفیگ، و اینکه کدام راهبرد (بدون فرگمنت/پروفایل‌ها/
    آی‌پی تمیز) برای رکوردهای تازه برنده شده است."""

    def __init__(self):
        self.nets: dict = {}
        self.cur = "offline"

    def table(self) -> dict:
        return self.nets.setdefault(self.cur, {})

    def switch(self, nid: str) -> None:
        self.cur = nid
        self.nets[nid] = self.nets.pop(nid, {})       # شبکه‌ی فعلی همیشه آخرین است (برای ذخیره‌ی ۵ شبکه‌ی اخیر)

    FEATURE_HALF_LIFE = 7 * 86400.0      # آمار ویژگی‌ها: نیمه‌عمر ۷ روز
    WIN_HALF_LIFE = 3 * 86400.0          # راهبردهای برنده: نیمه‌عمر ۳ روز (فیلترینگ زود عوض می‌شود)

    @staticmethod
    def _decay(v, half_life: float, now: float) -> tuple:
        """(شمارنده‌ی اول، شمارنده‌ی دوم) بعد از زوال؛ ورودی‌های قدیمی (بدون زمان) بدون زوال خوانده می‌شوند."""
        a, b = _pair(v)
        try:
            ts = float(v[2]) if len(v) > 2 else 0.0
        except Exception:
            ts = 0.0
        if ts > 0:
            f = 0.5 ** (max(0.0, now - ts) / half_life)
            return a * f, b * f
        return a, b

    def add(self, bucket: str, ok: bool) -> None:
        t, now = self.table(), time.time()
        s_, n_ = self._decay(t.get(bucket, [0, 0, 0]), self.FEATURE_HALF_LIFE, now)
        s_, n_ = s_ + int(ok), n_ + 1
        if n_ > 400:
            s_, n_ = s_ / 2, n_ / 2
        t[bucket] = [s_, n_, now]

    def rate(self, bucket: str) -> float:
        s_, n_ = self._decay(self.table().get(bucket, [0, 0, 0]), self.FEATURE_HALF_LIFE, time.time())
        return (s_ + 1) / (n_ + 2)

    def learned(self, n: "Node") -> float:
        """مجموع لگاریتمِ نسبتِ نرخ موفقیتِ ویژگی‌ها به حالت خنثی (0 = بدون اطلاعات)."""
        return sum(math.log(self.rate(b) / 0.5) for b in features(n))

    def add_win(self, strat: str) -> None:
        t, now = self.table(), time.time()
        c, _ = self._decay(t.get("win=" + strat, [0, 0, 0]), self.WIN_HALF_LIFE, now)
        t["win=" + strat] = [c + 1, 0, now]

    def wins(self) -> dict:
        now = time.time()
        return {k[4:]: self._decay(v, self.WIN_HALF_LIFE, now)[0] for k, v in self.table().items() if k.startswith("win=")}

    def plain_hopeless(self) -> bool:
        w = self.wins()
        tot = sum(w.values())
        return tot >= 12 and w.get("plain", 0) / tot < 0.05


def fmt_wait(sec: float) -> str:
    sec = max(0.0, float(sec))
    return f"{sec:.0f} ثانیه" if sec < 90 else f"{sec / 60:.0f} دقیقه"


class NetHealth:
    """تشخیصِ «قطعیِ کل شبکه» از «خرابیِ تک‌تکِ کانفیگ‌ها».

    در قطعیِ بین‌الملل، حالتِ لیست‌سفید یا خفگیِ شدید «همه‌ی» تست‌ها هم‌زمان شکست می‌خورند. بدونِ این تشخیص برنامه فکر می‌کند
    همه‌ی کانفیگ‌ها خراب‌اند: انبارِ کانفیگ‌های خوب را دور می‌ریزد، آمارِ یادگیری‌شده را با شکست‌های جعلی آلوده می‌کند و مدام
    اسکن می‌کند (باتری و ترافیک). راهِ تشخیص: ≥۶ تستِ پیاپی بدونِ هیچ موفقیتی «مشکوک» است؛ آن‌وقت چند کانفیگِ «سابقه‌دار»
    (که قبلاً بارها کار کرده‌اند) را واقعاً تست می‌کنیم (canary). اگر آن‌ها هم جواب ندادند، شبکه مختل است و تا برگشتنش
    هیچ کانفیگِ سابقه‌داری دور ریخته نمی‌شود و بررسی‌ها با عقب‌نشینیِ نمایی (۱ دقیقه تا ۳۰ دقیقه) انجام می‌شود."""

    WINDOW = 900.0
    MIN_TESTS = 6
    BACKOFF0 = 60.0
    BACKOFF_MAX = 1800.0

    def __init__(self, clock=time.time):
        self.clock = clock
        self.events: collections.deque = collections.deque(maxlen=120)     # (زمان، موفق؟، سابقه‌دار؟)
        self.since = 0.0
        self.next_probe = 0.0
        self.backoff = self.BACKOFF0

    def observe(self, ok: bool, known_good: bool = False) -> None:
        self.events.append((self.clock(), bool(ok), bool(known_good)))

    def _recent(self) -> list:
        t0 = self.clock() - self.WINDOW
        return [e for e in self.events if e[0] >= t0]

    def suspect(self) -> bool:
        ev = self._recent()
        return len(ev) >= self.MIN_TESTS and not any(e[1] for e in ev)

    @property
    def blackout(self) -> bool:
        return self.since > 0

    def degraded(self) -> bool:
        return self.blackout or self.suspect()

    def enter(self) -> bool:
        """True = تازه وارد قطعی شدیم."""
        if self.blackout:
            self.probe_failed()
            return False
        self.since = self.clock()
        self.backoff = self.BACKOFF0
        self.next_probe = self.clock() + self.backoff
        return True

    def probe_failed(self) -> None:
        self.backoff = min(self.backoff * 2, self.BACKOFF_MAX)
        self.next_probe = self.clock() + self.backoff

    def probe_due(self) -> bool:
        return self.blackout and self.clock() >= self.next_probe

    def leave(self) -> bool:
        """True = از قطعی بیرون آمدیم. هر موفقیتی «مشکوک» بودن را هم پاک می‌کند."""
        was = self.blackout
        self.since = 0.0
        self.next_probe = 0.0
        self.backoff = self.BACKOFF0
        return was

    def reset(self) -> None:
        """شبکه عوض شد: سابقه‌ی شبکه‌ی قبلی بی‌معنی است."""
        self.events.clear()
        self.leave()

    def info(self, kept: int = 0) -> dict:
        return {"blackout": self.blackout, "since": self.since, "next": self.next_probe if self.blackout else 0.0, "kept": kept}


TUN_FAKE_RANGE = "198.18.0.0/15"
TUN_ADDR = "198.51.100.1/30"           # TEST-NET-2: با Docker/WSL/شبکه‌ی خانگی تداخل نمی‌کند
TUN_PREFIX = "198.51.100"
TUN_ADDR6 = "fdfe:dcba:9876::1/126"
TUN_FAKE6 = "fc00::/18"
TUN_MTU = 1400                          # داخل تونل‌های TLS/WS سرریز MTU باعث کندی و قطع‌شدن‌های تصادفی می‌شود
TUN_MIN_VERSION = (1, 11)


def singbox_version(path: str) -> Optional[tuple]:
    """نسخه‌ی sing-box نصب‌شده به‌صورت (major, minor)؛ None = خوانده نشد."""
    try:
        kw = {"creationflags": 0x08000000} if os.name == "nt" else {}
        r = subprocess.run([path, "version"], capture_output=True, text=True, timeout=10, **kw)
        m = re.search(r"version\s+(\d+)\.(\d+)", r.stdout)
        return (int(m[1]), int(m[2])) if m else None
    except Exception:
        return None


def is_admin() -> bool:
    try:
        if os.name == "nt":
            import ctypes
            return bool(ctypes.windll.shell32.IsUserAnAdmin())
        return os.geteuid() == 0
    except Exception:
        return False


def _pb(buf: bytes):
    """خواننده‌ی کمینه‌ی protobuf: (شماره‌ی فیلد، نوع، مقدار) برای فیلدهای varint و length-delimited."""
    i, n = 0, len(buf)
    while i < n:
        key = shift = 0
        while True:
            b = buf[i]; i += 1
            key |= (b & 0x7F) << shift
            shift += 7
            if not b & 0x80:
                break
        field, wt = key >> 3, key & 7
        if wt == 0:
            v = shift = 0
            while True:
                b = buf[i]; i += 1
                v |= (b & 0x7F) << shift
                shift += 7
                if not b & 0x80:
                    break
            yield field, 0, v
        elif wt == 2:
            ln = shift = 0
            while True:
                b = buf[i]; i += 1
                ln |= (b & 0x7F) << shift
                shift += 7
                if not b & 0x80:
                    break
            yield field, 2, buf[i:i + ln]
            i += ln
        elif wt in (1, 5):
            i += 8 if wt == 1 else 4
        else:
            raise ValueError("bad protobuf wire type")


# شماره فیلدهای پروتکل v2ray geoip/geosite و wire type های protobuf
_GEO_COUNTRY_CODE = 1    # country code در Country
_GEO_COUNTRY_NETS = 2    # repeated CIDR/domain در Country
_GEO_NET_IP = 1          # بایت‌های IP در CIDR
_GEO_NET_PREFIX = 2      # پیشوند در CIDR (varint)
_GEOSITE_ATTR_TYPE = 1   # نوع دامنه در geosite
_GEOSITE_ATTR_VALUE = 2  # مقدار دامنه در geosite
_GEOSITE_FULL = 2        # دامنه کامل
_GEOSITE_DOMAIN = 3      # دامنه پسوندی
_WIRE_VARINT = 0
_WIRE_LEN = 2
_SOCKS5_VER = 0x05       # VER در RFC 1928؛ مقدار پروتکل، نه ورودی خاص


def geo_cidrs(path: str, code: str = "IR") -> list:
    """بازه‌های IP یک کشور از geoip.dat (بدون وابستگی به Xray/sing-box)."""
    out: list = []
    data = Path(path).read_bytes()
    for f, wt, ent in _pb(data):
        if f != 1 or wt != 2:
            continue
        cc, cidrs = "", []
        for field, wire, val in _pb(ent):
            if wire != _WIRE_LEN:
                continue
            if field == _GEO_COUNTRY_CODE:
                cc = val.decode("ascii", "ignore")
            elif field == _GEO_COUNTRY_NETS:
                ip, pre = b"", 0
                for sub_field, sub_wire, sub_val in _pb(val):
                    if sub_wire == _WIRE_LEN and sub_field == _GEO_NET_IP:
                        ip = sub_val
                    elif sub_wire == _WIRE_VARINT and sub_field == _GEO_NET_PREFIX:
                        pre = sub_val
                if ip:
                    cidrs.append(f"{ipaddress.ip_address(ip)}/{pre}")
        if cc.upper() == code.upper():
            out += cidrs
    return out


def geo_domains(path: str, code: str = "CATEGORY-IR") -> tuple:
    """(پسوندها، دامنه‌های کامل) یک برچسب از geosite.dat؛ regex/keyword نادیده گرفته می‌شود."""
    suffix: list = []
    full: list = []
    data = Path(path).read_bytes()
    for f, wt, ent in _pb(data):
        if f != 1 or wt != 2:
            continue
        cc, doms = "", []
        for field, wire, val in _pb(ent):
            if field == _GEO_COUNTRY_CODE and wire == _WIRE_LEN:
                cc = val.decode("ascii", "ignore")
            elif field == _GEO_COUNTRY_NETS and wire == _WIRE_LEN:
                typ, dom = 0, ""
                for sub_field, sub_wire, sub_val in _pb(val):
                    if sub_field == _GEOSITE_ATTR_TYPE and sub_wire == _WIRE_VARINT:
                        typ = sub_val
                    elif sub_field == _GEOSITE_ATTR_VALUE and sub_wire == _WIRE_LEN:
                        dom = sub_val.decode("utf-8", "ignore")
                if dom and typ == _GEOSITE_FULL:
                    doms.append((0, dom))
                elif dom and typ == _GEOSITE_DOMAIN:
                    doms.append((1, dom))
        if cc.upper() == code.upper():
            for k, v in doms:
                (full if k else suffix).append(v)
    return suffix, full


def make_tun_config(socks_port: int, opts: Optional[dict] = None, version: tuple = (1, 12)) -> dict:
    """حالت TUN: کل ترافیک سیستم وارد یک کارت شبکه‌ی مجازی می‌شود و از رله‌ی SOCKS خودمان (با failover) می‌رود.
    DNS با fake-ip حل می‌شود تا نامِ دامنه تا سرور دور می‌رسد (بدون نشت و بدون پاسخ‌های جعلی DNS داخلی)."""
    opts = opts or {}
    suf = []
    for d in opts.get("direct_domains") or []:
        if d.startswith("domain:"):
            v = d[len("domain:"):]
            suf.append(v if "." in v else "." + v)
    suf = list(dict.fromkeys(suf + list(opts.get("ir_suffix") or [])))      # فهرست geosite (category-ir) هم مستقیم
    full = list(opts.get("ir_full") or [])
    cidrs = list(opts.get("ir_cidrs") or [])
    own = {"xray", "xray.exe", "sing-box", "sing-box.exe", os.path.basename(sys.executable or "").lower()}
    own.discard("")

    def _suf(key):
        out = []
        for d in opts.get(key) or []:
            v = d[len("domain:"):] if d.startswith("domain:") else d
            if v and "." in v:
                out.append(v)
        return list(dict.fromkeys(out))
    psuf, bsuf = _suf("proxy_domains"), _suf("block_domains")      # دامنه‌های دلخواه کاربر
    app_p = [x for x in (opts.get("app_proxy") or []) if x]
    app_d = [x for x in (opts.get("app_direct") or []) if x]
    if psuf:
        suf = [x for x in suf if x not in psuf]                      # «حتماً از فیلترشکن» بر «مستقیم» می‌چربد
    dns_rules: list = []
    if psuf:
        dns_rules.append({"domain_suffix": psuf, "query_type": ["A", "AAAA"], "server": "fake"})
    if suf or full:
        dr: dict = {"server": "local"}
        if suf:
            dr["domain_suffix"] = suf
        if full:
            dr["domain"] = full
        dns_rules.append(dr)
    dns_rules.append({"query_type": ["A", "AAAA"], "server": "fake"})
    if version >= (1, 12):
        dns = {"servers": [{"type": "local", "tag": "local"},
                           {"type": "fakeip", "tag": "fake", "inet4_range": TUN_FAKE_RANGE, "inet6_range": TUN_FAKE6}],
               "rules": dns_rules, "final": "local"}
    else:
        dns = {"servers": [{"tag": "local", "address": "local", "detour": "direct"},
                           {"tag": "fake", "address": "fakeip"}],
               "rules": dns_rules, "final": "local",
               "fakeip": {"enabled": True, "inet4_range": TUN_FAKE_RANGE, "inet6_range": TUN_FAKE6}}
    rules: list = [
        {"process_name": sorted(own), "action": "route", "outbound": "direct"},   # Xray/sing-box/خودِ برنامه از تونل رد نمی‌شوند (ضدِ حلقه)
        {"action": "sniff"},
        {"protocol": "dns", "action": "hijack-dns"},
    ]
    if app_d:                                   # برنامه‌هایی که کاربر گفته همیشه مستقیم بروند
        rules.append({"process_name": app_d, "action": "route", "outbound": "direct"})
    if app_p:                                   # برنامه‌هایی که همه‌ی ترافیکشان از فیلترشکن برود
        rules.append({"process_name": app_p, "action": "route", "outbound": "proxy"})
    if bsuf:
        rules.append({"domain_suffix": bsuf, "action": "reject"})
    if psuf:
        rules.append({"domain_suffix": psuf, "action": "route", "outbound": "proxy"})
    rules += [
        # QUIC/HTTP3 (UDP 443) روی بیشترِ سرورها خوب کار نمی‌کند و مرورگر تا تایم‌اوت منتظر می‌ماند؛ رد می‌شود تا فوراً به TCP برگردد
        {"network": "udp", "port": 443, "action": "reject"},
        {"ip_cidr": [TUN_FAKE_RANGE, TUN_FAKE6], "action": "route", "outbound": "proxy"},    # آی‌پی جعلی (fake-ip) همیشه از فیلترشکن
        {"ip_is_private": True, "action": "route", "outbound": "direct"},
    ]
    if suf or full:
        r: dict = {"action": "route", "outbound": "direct"}
        if suf:
            r["domain_suffix"] = suf
        if full:
            r["domain"] = full
        rules.append(r)
    if cidrs:                                  # آی‌پی‌های ایران (برای اتصال‌های مستقیم با آی‌پی)
        rules.append({"ip_cidr": cidrs, "action": "route", "outbound": "direct"})
    route = {"rules": rules, "final": "proxy", "auto_detect_interface": True}
    if version >= (1, 12):
        route["default_domain_resolver"] = "local"
    return {"log": {"level": "error"}, "dns": dns,
            "inbounds": [{"type": "tun", "tag": "tun-in", "interface_name": "SmartBypass",
                          "address": [TUN_ADDR, TUN_ADDR6], "mtu": TUN_MTU, "auto_route": True, "strict_route": True, "stack": "mixed"}],
            "outbounds": [{"type": "socks", "tag": "proxy", "server": "127.0.0.1", "server_port": socks_port, "version": "5"},
                          {"type": "direct", "tag": "direct"}],
            "route": route}


class TunProc(XrayProc):
    """sing-box در حالت TUN. به رله‌ی SOCKS برنامه وصل می‌شود، پس جابه‌جایی کانفیگ‌ها برایش شفاف است."""

    def __init__(self, singbox: str, socks_port: int, opts: Optional[dict], version: tuple):
        super().__init__(singbox, None, 0, socks_port, opts)
        self.version = version
        self._ticks = 0

    def _build_cfg(self) -> dict:
        return make_tun_config(int(self.socks_port or 0), self.opts, self.version)

    async def _ready(self) -> bool:
        self._ticks += 1
        return self._ticks > 25            # ~۲٫۵ ثانیه زنده ماندن = بالا آمدن کارت شبکه


class SingboxProc(XrayProc):
    """همان رابط XrayProc، با هسته‌ی sing-box (Hysteria2/TUIC)."""

    def _build_cfg(self) -> dict:
        return make_singbox_config(self.node, self.http_port, self.socks_port, self.opts)

    def _argv(self) -> list:
        return [self.xray, "run", "-c", self.cfg]


class Backend:
    """یک Xray در حال اجرا که Relay می‌تواند به آن وصل شود."""

    def __init__(self, node: Node, proc: XrayProc):
        self.node, self.proc = node, proc
        self.conns = 0
        self.since = time.time()
        self.lat = node.latency
        self.speed = node.speed
        self.measured = time.time()      # آخرین باری که lat/speed این بک‌اند اندازه‌گیری شد
        self.misses = 0                  # تعداد پروب‌های ناموفقِ پشت‌سرهمِ آماده‌باش
        self.base_lat = 0.0
        self.lat_n = 0

    def note_lat(self, lat: float) -> bool:
        """آستانه‌ی نسبی: آیا تأخیر از «حالت عادیِ همین کانفیگ» به‌طور معنادار بدتر شده؟ (پایه با نمونه‌های بد آلوده نمی‌شود)"""
        self.lat_n += 1
        if self.lat_n <= 5:
            self.base_lat = lat if self.lat_n == 1 else (self.base_lat * (self.lat_n - 1) + lat) / self.lat_n
            return False
        degraded = lat > max(2.5 * self.base_lat, self.base_lat + 300.0)
        if lat < 1.4 * self.base_lat:
            self.base_lat = 0.9 * self.base_lat + 0.1 * lat
        return degraded

    @property
    def http_port(self) -> int:
        return self.proc.http_port

    @property
    def socks_port(self) -> int:
        return self.proc.socks_port

    def alive(self) -> bool:
        return self.proc.alive()


# --------------------------------------------------------------------------- #
#  Relay: پروکسی TCP محلی که مقصدش را می‌شود بدون قطعی عوض کرد
# --------------------------------------------------------------------------- #
HEDGE_SEC = 5.0      # اگر بعد از ارسال داده‌ی مشتری، این‌قدر جوابی از سرور نیامد، اتصال روی کانفیگ دوم تکرار می‌شود
HEAD_TIMEOUT = 5.0   # انتظار برای پاسخ 200 به CONNECT
BUF_LIMIT = 65536    # بیشتر از این حجم بدون پاسخ ارسال شده باشد، تکرار اتصال ممکن نیست
OK200 = (b"HTTP/1.1 200", b"HTTP/1.0 200")
SOCKS_OK = b"\x05\x00\x00\x01\x00\x00\x00\x00\x00\x00"
SOCKS_FAIL = b"\x05\x05\x00\x01\x00\x00\x00\x00\x00\x00"


class Conn:
    def __init__(self, cr, cw, be, head: bytes, target: str):
        self.cr, self.cw, self.be, self.head, self.target = cr, cw, be, head, target
        self.br = self.bw = None
        self.counted = False
        self.buf: list = []
        self.bufn = 0
        self.rx = False
        self.closed = False
        self.hedged = False
        self.need_swap = False
        self.t_first = 0.0
        self.socks = False


LAN_USER = "sb"
LAN_FAIL_MAX, LAN_FAIL_WINDOW, LAN_LOCK_SEC = 8, 60.0, 300.0
_PW_RE = re.compile(r"^[\x21-\x7e]{8,64}$")          # حروف چاپی ASCII بدون فاصله


def lan_password_ok(pw) -> bool:
    return isinstance(pw, str) and bool(_PW_RE.match(pw))


def lan_gen_password() -> str:
    return secrets.token_urlsafe(9)


def lan_peer_ok(ip: str) -> bool:
    """فقط مشتری‌های شبکه‌ی خصوصی/محلی (LAN، لوپ‌بک، link-local)؛ اگر پورت اشتباهاً از اینترنت باز شد، بی‌فایده است."""
    try:
        a = ipaddress.ip_address(str(ip).split("%")[0])
    except ValueError:
        return False
    if getattr(a, "ipv4_mapped", None):
        a = a.ipv4_mapped
    return a.is_private or a.is_loopback or a.is_link_local


def lan_ip() -> str:
    """آدرس این کامپیوتر در شبکه‌ی محلی (بدون ارسال بسته)؛ خالی اگر پیدا نشد."""
    try:
        so = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            so.connect(("10.255.255.255", 1))
            ip = so.getsockname()[0]
        finally:
            so.close()
        return "" if ip.startswith("127.") else ip
    except OSError:
        return ""


_PROXY_AUTH_RE = re.compile(rb"(?im)^Proxy-Authorization:[ \t]*([^\r\n]*)\r\n")


class Relay:
    """پروکسی TCP محلی. نوع http برای CONNECT قابلیت «تکرار اتصال روی کانفیگ دیگر» دارد:
    اولین پرواز داده‌ی مشتری (مثلاً TLS ClientHello) نگه داشته می‌شود؛ اگر سرور اول ساکت ماند یا زود قطع شد،
    همان بایت‌ها روی کانفیگ دوم بازپخش می‌شوند و مشتری چیزی نمی‌فهمد. (سرور هنوز چیزی نپذیرفته؛ پس امن است.)"""

    def __init__(self, kind: str, route, on_fail=None, alt=None, on_hedge=None):
        self.kind, self.route, self.on_fail, self.alt, self.on_hedge = kind, route, on_fail, alt, on_hedge
        self.up = self.down = 0
        self.hedges = 0
        self.ttfbs: collections.deque = collections.deque(maxlen=300)   # (زمان، بک‌اند، ثانیه) تأخیر واقعی تا اولین بایت پاسخ
        self.stalls: collections.deque = collections.deque(maxlen=300)
        self.server = None
        self.host = "127.0.0.1"
        self.auth = None                       # (user, password) برای رله‌ی اشتراکیِ LAN؛ None = بدون رمز (فقط محلی)
        self.fails: dict = {}                  # ip -> [زمان‌های شکست]
        self.locked: dict = {}                 # ip -> تا چه زمانی قفل است
        self.peers: dict = {}                  # ip -> آخرین زمان اتصال موفق

    async def start(self, port: int) -> None:
        h = self.handle_http if self.kind == "http" else self.handle_socks
        self.server = await asyncio.start_server(h, self.host, port, backlog=512)

    # ---------- احراز هویت رله‌ی LAN ----------
    @staticmethod
    def _peer(w) -> str:
        pn = w.get_extra_info("peername")
        return pn[0] if pn else ""

    def gate(self, w) -> bool:
        """قبل از هر چیز: فقط IP خصوصی و غیرقفل."""
        if self.auth is None:
            return True
        ip = self._peer(w)
        if not lan_peer_ok(ip):
            return False
        return self.locked.get(ip, 0) <= time.time()

    def auth_fail(self, w) -> None:
        ip, now = self._peer(w), time.time()
        L = [t for t in self.fails.get(ip, []) if now - t < LAN_FAIL_WINDOW] + [now]
        self.fails[ip] = L
        if len(L) >= LAN_FAIL_MAX:
            self.locked[ip] = now + LAN_LOCK_SEC
            self.fails.pop(ip, None)
            log(f"⛔ چند رمز اشتباه پیاپی از {ip}؛ ۵ دقیقه مسدود شد")
        if len(self.fails) > 500:
            self.fails.clear()

    def auth_ok(self, w) -> None:
        self.fails.pop(self._peer(w), None)
        self.peers[self._peer(w)] = time.time()
        if len(self.peers) > 200:
            for k in sorted(self.peers, key=self.peers.get)[:100]:
                self.peers.pop(k, None)

    def check_basic(self, value: bytes) -> bool:
        try:
            parts = value.strip().split(None, 1)
            if len(parts) != 2 or parts[0].lower() != b"basic":
                return False
            u, _, pw = base64.b64decode(parts[1], validate=False).partition(b":")
        except Exception:
            return False
        ok_u = hmac.compare_digest(u, self.auth[0].encode())
        ok_p = hmac.compare_digest(pw, self.auth[1].encode())
        return ok_u and ok_p

    def active_peers(self, window: float = 300.0) -> int:
        now = time.time()
        return sum(1 for t in self.peers.values() if now - t < window)

    # ---------- SOCKS5: Relay خودش پروتکل را تمام می‌کند ----------
    async def handle_socks(self, cr, cw) -> None:
        """TCP CONNECT به CONNECT روی ورودی HTTP بک‌اند تبدیل می‌شود و دقیقاً همان مسیر تکرار/سوئیچ را می‌گیرد.
        UDP ASSOCIATE/BIND بدون تغییر به ورودی SOCKS بک‌اند پاس داده می‌شوند."""
        be = self.route()
        if be is None:
            if self.on_fail:
                self.on_fail()
            cw.close()
            return
        c = None
        try:
            hdr = await asyncio.wait_for(cr.readexactly(2), 15)
            if hdr[0] != _SOCKS5_VER:      # VER باید مطابق RFC 1928 باشد؛ در غیر این صورت کلاینت SOCKS نیست
                return
            methods = await asyncio.wait_for(cr.readexactly(hdr[1]), 15)
            if self.auth is not None:               # رله‌ی LAN: SOCKS5 با نام‌کاربری/رمز (RFC 1929)
                if not self.gate(cw) or 2 not in methods:
                    cw.write(b"\x05\xff")
                    await cw.drain()
                    return
                cw.write(b"\x05\x02")
                await cw.drain()
                v = await asyncio.wait_for(cr.readexactly(2), 15)
                u = await asyncio.wait_for(cr.readexactly(v[1]), 15)
                pl = await asyncio.wait_for(cr.readexactly(1), 15)
                pw = await asyncio.wait_for(cr.readexactly(pl[0]), 15)
                if v[0] != 1 or not (hmac.compare_digest(u, self.auth[0].encode()) & hmac.compare_digest(pw, self.auth[1].encode())):
                    self.auth_fail(cw)
                    cw.write(b"\x01\x01")
                    await cw.drain()
                    return
                self.auth_ok(cw)
                cw.write(b"\x01\x00")
                await cw.drain()
            else:
                if 0 not in methods:
                    cw.write(b"\x05\xff")
                    await cw.drain()
                    return
                cw.write(b"\x05\x00")
                await cw.drain()
            req = await asyncio.wait_for(cr.readexactly(4), 15)
            cmd, atyp = req[1], req[3]
            if atyp == 1:
                ab = await cr.readexactly(4)
                host = socket.inet_ntoa(ab)
            elif atyp == 3:
                ln = await cr.readexactly(1)
                ab = ln + await cr.readexactly(ln[0])
                host = ab[1:].decode("utf-8", "replace")
            elif atyp == 4:
                ab = await cr.readexactly(16)
                host = "[" + socket.inet_ntop(socket.AF_INET6, ab) + "]"
            else:
                cw.write(b"\x05\x08\x00\x01\x00\x00\x00\x00\x00\x00")
                await cw.drain()
                return
            pb = await cr.readexactly(2)
            port = int.from_bytes(pb, "big")
            if any(ch in host for ch in " \r\n\t"):
                return
            if cmd == 1:
                target = f"{host}:{port}"
                head = f"CONNECT {target} HTTP/1.1\r\nHost: {target}\r\n\r\n".encode()
                c = Conn(cr, cw, be, head, target)
                c.socks = True
                if await self._open_tunnel(c):
                    await self._tunnel(c, b"")
            else:
                c = Conn(cr, cw, be, b"", "")
                c.socks = True
                try:
                    br, bw = await asyncio.wait_for(asyncio.open_connection("127.0.0.1", be.socks_port), 3)
                    self._assign(c, be, br, bw)
                    bw.write(b"\x05\x01\x00")
                    await bw.drain()
                    if await asyncio.wait_for(br.readexactly(2), 5) != b"\x05\x00":
                        raise ValueError("bad greeting reply")
                    bw.write(req + ab + pb)
                    await bw.drain()
                except Exception:
                    cw.write(SOCKS_FAIL)
                    await cw.drain()
                    return
                st = {"rx": False, "closed": False}
                try:
                    await asyncio.gather(self.pipe(cr, bw, cw, True, st), self.pipe(br, cw, bw, False, st))
                finally:
                    st["closed"] = True
        except Exception:
            pass
        finally:
            if c is not None:
                self._close(c)
            else:
                try:
                    cw.close()
                except Exception:
                    pass

    async def pipe(self, r, w, other, up: bool, st: dict) -> None:
        loop = asyncio.get_running_loop()
        first = up
        try:
            while True:
                data = await r.read(65536)
                if not data:
                    break
                if up:
                    self.up += len(data)
                    if first:
                        first = False
                        loop.call_later(STALL_SEC, self._check, st)
                else:
                    self.down += len(data)
                    st["rx"] = True
                w.write(data)
                await w.drain()
            if w.can_write_eof():
                w.write_eof()
        except Exception:
            for x in (w, other):
                try:
                    x.close()
                except Exception:
                    pass

    def _check(self, st: dict) -> None:
        if not st["rx"] and not st["closed"]:
            self.stalls.append(time.time())

    def recent_stalls(self, window: float = 30.0) -> int:
        now = time.time()
        return sum(1 for t in self.stalls if now - t < window)

    # ---------- HTTP ----------
    async def _connect(self, be):
        try:
            return await asyncio.wait_for(asyncio.open_connection("127.0.0.1", be.http_port), 3)
        except Exception:
            return None

    def _assign(self, c: Conn, be, br, bw) -> None:
        c.be, c.br, c.bw = be, br, bw
        be.conns += 1
        c.counted = True

    def _release(self, c: Conn) -> None:
        if c.counted and c.be is not None:
            c.be.conns -= 1
        c.counted = False

    def _close(self, c: Conn) -> None:
        c.closed = True
        self._release(c)
        for w in (c.cw, c.bw):
            if w is not None:
                try:
                    w.close()
                except Exception:
                    pass

    async def _read_head(self, cr):
        buf = b""
        while b"\r\n\r\n" not in buf:
            ch = await asyncio.wait_for(cr.read(65536), 15)
            if not ch:
                return None, b""
            buf += ch
            if len(buf) > 131072:
                return None, b""
        i = buf.index(b"\r\n\r\n") + 4
        return buf[:i], buf[i:]

    async def _read_resp(self, br):
        data = b""
        try:
            while b"\r\n\r\n" not in data:
                ch = await asyncio.wait_for(br.read(65536), HEAD_TIMEOUT)
                if not ch:
                    return None
                data += ch
                if len(data) > 65536:
                    return None
            return data
        except Exception:
            return None

    async def handle_http(self, cr, cw) -> None:
        be = self.route()
        if be is None:
            if self.on_fail:
                self.on_fail()
            cw.close()
            return
        c = None
        try:
            if self.auth is not None and not self.gate(cw):
                return
            head, extra = await self._read_head(cr)
            if not head:
                return
            if self.auth is not None:               # رله‌ی LAN: Proxy-Authorization الزامی؛ سرِ آن به مقصد نمی‌رسد
                m = _PROXY_AUTH_RE.search(head)
                if m is None or not self.check_basic(m.group(1)):
                    self.auth_fail(cw)
                    cw.write(b"HTTP/1.1 407 Proxy Authentication Required\r\nProxy-Authenticate: Basic realm=\"SmartBypass\"\r\n"
                             b"Content-Length: 0\r\nConnection: close\r\n\r\n")
                    await cw.drain()
                    return
                self.auth_ok(cw)
                head = _PROXY_AUTH_RE.sub(b"", head)
            is_connect = head[:8].upper() == b"CONNECT "
            target = ""
            if is_connect:
                parts = head.split(b" ", 2)
                target = parts[1].decode("latin-1") if len(parts) > 1 else ""
            c = Conn(cr, cw, be, head, target)
            if is_connect:
                if await self._open_tunnel(c):
                    await self._tunnel(c, extra)
            else:
                await self._plain(c, head + extra)
        except Exception:
            pass
        finally:
            if c is not None:
                self._close(c)
            else:
                try:
                    cw.close()
                except Exception:
                    pass

    async def _plain(self, c: Conn, data: bytes) -> None:
        for be in (c.be, self.alt(c.be) if self.alt else None):
            if be is None:
                continue
            conn = await self._connect(be)
            if conn:
                self._assign(c, be, *conn)
                break
        else:
            if self.on_fail:
                self.on_fail()
            return
        c.bw.write(data)
        st = {"rx": False, "closed": False}
        try:
            await asyncio.gather(self.pipe(c.cr, c.bw, c.cw, True, st), self.pipe(c.br, c.cw, c.bw, False, st))
        finally:
            st["closed"] = True

    async def _open_tunnel(self, c: Conn) -> bool:
        """CONNECT را به Xray فعال می‌فرستد؛ اگر شکست خورد/جواب نداد، فوراً کانفیگ دوم."""
        be = c.be
        for _ in range(2):
            if be is None:
                break
            conn = await self._connect(be)
            if conn:
                br, bw = conn
                bw.write(c.head)
                resp = await self._read_resp(br)
                if resp is not None and resp[:12] in OK200:
                    self._assign(c, be, br, bw)
                    rest = resp.split(b"\r\n\r\n", 1)[1]
                    c.cw.write((SOCKS_OK + rest) if c.socks else resp)
                    await c.cw.drain()
                    if rest:
                        c.rx = True
                    return True
                bw.close()
            if self.on_fail:
                self.on_fail()
            be = self.alt(be) if self.alt else None
        try:
            c.cw.write(SOCKS_FAIL if c.socks else b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\n\r\n")
            await c.cw.drain()
        except Exception:
            pass
        return False

    async def _up(self, c: Conn) -> None:
        r, w, other = c.cr, c.bw, c.cw
        loop = asyncio.get_running_loop()
        try:
            while True:
                data = await r.read(65536)
                if not data:
                    break
                self.up += len(data)
                if not c.t_first:
                    c.t_first = time.time()
                    loop.call_later(STALL_SEC, self._check_conn, c)
                if not c.rx and c.bufn < BUF_LIMIT:      # پیش از نوشتن ذخیره می‌شود تا هیچ بایتی گم نشود
                    c.buf.append(data)
                    c.bufn += len(data)
                w.write(data)
                await w.drain()
            if w.can_write_eof():
                w.write_eof()
        except Exception:
            for x in (w, other):
                try:
                    x.close()
                except Exception:
                    pass

    async def _down(self, c: Conn) -> None:
        r, w, other = c.br, c.cw, c.bw
        try:
            while True:
                data = await r.read(65536)
                if not data:
                    if self._can_swap(c):
                        c.need_swap = True        # سرور قبل از هر جوابی بسته شد: روی کانفیگ دیگر تکرار کن
                        return
                    break
                self.down += len(data)
                if not c.rx:
                    c.rx = True
                    c.buf = []                # بعد از اولین جواب، بازپخش ممکن نیست؛ بافر نگه داشتن فقط حافظه می‌خورد
                    if c.t_first:
                        self.ttfbs.append((time.time(), c.be, time.time() - c.t_first))
                w.write(data)
                await w.drain()
            if w.can_write_eof():
                w.write_eof()
        except Exception:
            if self._can_swap(c):
                c.need_swap = True
                return
            for x in (w, other):
                try:
                    x.close()
                except Exception:
                    pass

    def _can_swap(self, c: Conn) -> bool:
        # سرور قبل از هر بایتی بسته شد (معمولاً یعنی Xray نتوانست به مقصد وصل شود): حتی اگر مشتری هنوز چیزی
        # نفرستاده باشد، می‌شود بی‌خطر روی کانفیگ دیگر تکرار کرد
        return (not c.rx and not c.hedged and self.alt is not None
                and c.bufn < BUF_LIMIT and not c.cw.is_closing())

    def _check_conn(self, c: Conn) -> None:
        if not c.rx and not c.closed:
            self.stalls.append(time.time())

    async def _hedge_wait(self, c: Conn) -> str:
        while True:
            await asyncio.sleep(0.25)
            if c.rx or c.closed or c.bufn >= BUF_LIMIT:
                return "no"
            if c.t_first and time.time() - c.t_first >= HEDGE_SEC:
                return "swap" if (self.alt and self.alt(c.be)) else "no"

    async def _prepare_alt(self, c: Conn):
        """اتصال دوم را آماده می‌کند: CONNECT، بلعیدن 200، بازپخش بایت‌های ذخیره‌شده."""
        alt = self.alt(c.be) if (self.alt and c.be is not None) else None
        if alt is None:
            return None
        conn = await self._connect(alt)
        if conn is None:
            return None
        br, bw = conn
        try:
            bw.write(c.head)
            resp = await self._read_resp(br)
            if resp is None or resp[:12] not in OK200:
                bw.close()
                return None
            n = len(c.buf)
            for d in list(c.buf):
                bw.write(d)
            await bw.drain()
            return {"be": alt, "br": br, "bw": bw, "rest": resp.split(b"\r\n\r\n", 1)[1], "n": n}
        except Exception:
            bw.close()
            return None

    def _commit(self, c: Conn, p: dict) -> None:
        old_be, old_bw = c.be, c.bw
        for d in c.buf[p["n"]:]:                 # داده‌هایی که حین آماده‌سازی از مشتری رسیده‌اند
            p["bw"].write(d)
        c.t_first = time.time()                   # TTFB از لحظه‌ی تکرار روی کانفیگ جدید حساب شود
        if p["rest"]:
            c.cw.write(p["rest"])
            c.rx = True
        try:
            old_bw.close()
        except Exception:
            pass
        self._release(c)
        self._assign(c, p["be"], p["br"], p["bw"])
        self.hedges += 1
        if self.on_hedge:
            self.on_hedge(old_be, c.target)

    async def _tunnel(self, c: Conn, extra: bytes) -> None:
        if extra:
            c.buf.append(extra)
            c.bufn += len(extra)
            c.t_first = time.time()
            c.bw.write(extra)
        up = asyncio.create_task(self._up(c))
        down = asyncio.create_task(self._down(c))
        try:
            while True:
                hedge = None
                waiters = {up, down}
                if not c.hedged and self.alt is not None:
                    hedge = asyncio.create_task(self._hedge_wait(c))
                    waiters.add(hedge)
                done, _ = await asyncio.wait(waiters, return_when=asyncio.FIRST_COMPLETED)
                swap = ((hedge is not None and hedge in done and hedge.result() == "swap")
                        or (down in done and c.need_swap))
                if hedge is not None:
                    if not hedge.done():
                        hedge.cancel()
                    await asyncio.gather(hedge, return_exceptions=True)
                if not swap:
                    await asyncio.gather(up, down, return_exceptions=True)
                    return
                p = await self._prepare_alt(c)
                if p is None or c.rx or c.bufn >= BUF_LIMIT:     # اتمیک: اگر سرور اول وسط کار جواب داد، تکرار نکن
                    if p is not None:
                        p["bw"].close()
                    c.hedged = True
                    if down.done():
                        c.need_swap = False
                        try:
                            c.cw.write_eof()
                        except Exception:
                            pass
                        await asyncio.gather(up, down, return_exceptions=True)
                        return
                    continue
                for t in (up, down):
                    t.cancel()
                await asyncio.gather(up, down, return_exceptions=True)
                self._commit(c, p)
                c.hedged = True
                c.need_swap = False
                up = asyncio.create_task(self._up(c))
                down = asyncio.create_task(self._down(c))
        finally:
            for t in (up, down):
                if not t.done():
                    t.cancel()


# --------------------------------------------------------------------------- #
#  پروکسی سیستم
# --------------------------------------------------------------------------- #
SYSPROXY: dict = {"on": False, "prev": None}


def _gs(*a) -> str:
    try:
        return subprocess.run(["gsettings", *a], capture_output=True, text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def _gs_str(v: str) -> str:
    return "'" + str(v).replace("\\", "\\\\").replace("'", "\\'") + "'"


def _mac_get(svc: str, kind: str) -> dict:
    """وضعیت فعلی پروکسی وب/امن یک سرویس شبکه‌ی مک: {'on': bool, 'host': str, 'port': int}."""
    flag = "-getwebproxy" if kind == "web" else "-getsecurewebproxy"
    try:
        out = subprocess.run(["networksetup", flag, svc], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return {"on": False, "host": "", "port": 0}
    kv = {k.strip().lower(): v.strip() for k, v in (ln.split(":", 1) for ln in out.splitlines() if ":" in ln)}
    try:
        port = int(kv.get("port", "0") or 0)
    except ValueError:
        port = 0
    return {"on": kv.get("enabled", "no").lower() == "yes", "host": kv.get("server", ""), "port": port}


def set_system_proxy(port: int, on: bool) -> None:
    """روشن: پروکسی سیستم روی 127.0.0.1:port. خاموش: وضعیتِ «قبل از ما» (روشن/خاموش بودن، آدرس و پورت) برمی‌گردد،
    نه اینکه فقط خاموش شود. وضعیت قبلی در SYSPROXY['prev'] و فایل sysproxy.json (برای بازیابی بعد از خرابی) نگه داشته می‌شود."""
    def run(*c):
        subprocess.run(list(c), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        sysn = platform.system()
        if sysn == "Windows":
            import ctypes
            import winreg
            path = r"Software\Microsoft\Windows\CurrentVersion\Internet Settings"
            if on and SYSPROXY["prev"] is None:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as k:
                    try:
                        en = winreg.QueryValueEx(k, "ProxyEnable")[0]
                    except OSError:
                        en = 0
                    try:
                        srv = winreg.QueryValueEx(k, "ProxyServer")[0]
                    except OSError:
                        srv = ""
                SYSPROXY["prev"] = (en, srv)
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_SET_VALUE) as k:
                if on:
                    winreg.SetValueEx(k, "ProxyEnable", 0, winreg.REG_DWORD, 1)
                    winreg.SetValueEx(k, "ProxyServer", 0, winreg.REG_SZ, f"127.0.0.1:{port}")
                else:
                    prev = SYSPROXY["prev"] or (0, "")
                    winreg.SetValueEx(k, "ProxyEnable", 0, winreg.REG_DWORD, int(prev[0]))
                    winreg.SetValueEx(k, "ProxyServer", 0, winreg.REG_SZ, prev[1] or "")   # قبلاً اگر خالی بود، آدرس ما می‌ماند
            ctypes.windll.Wininet.InternetSetOptionW(0, 39, 0, 0)
            ctypes.windll.Wininet.InternetSetOptionW(0, 37, 0, 0)
        elif sysn == "Darwin":
            out = subprocess.run(["networksetup", "-listallnetworkservices"],
                                 capture_output=True, text=True).stdout.splitlines()[1:]
            svcs = [s.lstrip("*") for s in out if s.strip()]
            if on and not isinstance(SYSPROXY["prev"], dict):
                SYSPROXY["prev"] = {s: {"web": _mac_get(s, "web"), "secure": _mac_get(s, "secure")} for s in svcs}
            prev = SYSPROXY["prev"] if isinstance(SYSPROXY["prev"], dict) else {}
            for svc in svcs:
                if on:
                    run("networksetup", "-setwebproxy", svc, "127.0.0.1", str(port))
                    run("networksetup", "-setsecurewebproxy", svc, "127.0.0.1", str(port))
                else:
                    for kind, setter, state in (("web", "-setwebproxy", "-setwebproxystate"),
                                                ("secure", "-setsecurewebproxy", "-setsecurewebproxystate")):
                        was = (prev.get(svc) or {}).get(kind)
                        if was and was.get("on") and was.get("host") and was.get("port"):
                            run("networksetup", setter, svc, was["host"], str(was["port"]))
                        else:
                            run("networksetup", state, svc, "off")
        elif shutil.which("gsettings"):
            sch = "org.gnome.system.proxy"
            if on and not isinstance(SYSPROXY["prev"], dict):
                SYSPROXY["prev"] = {"mode": _gs("get", sch, "mode").strip("'") or "none",
                                    **{k: [_gs("get", f"{sch}.{k}", "host").strip("'"),
                                           (re.findall(r"\d+", _gs("get", f"{sch}.{k}", "port")) or ["0"])[0]]
                                       for k in ("http", "https")}}
            if on:
                for k in ("http", "https"):
                    run("gsettings", "set", f"{sch}.{k}", "host", _gs_str("127.0.0.1"))
                    run("gsettings", "set", f"{sch}.{k}", "port", str(port))
                run("gsettings", "set", sch, "mode", _gs_str("manual"))
            else:
                prev = SYSPROXY["prev"] if isinstance(SYSPROXY["prev"], dict) else {}
                for k in ("http", "https"):
                    if k in prev:
                        run("gsettings", "set", f"{sch}.{k}", "host", _gs_str(prev[k][0]))
                        run("gsettings", "set", f"{sch}.{k}", "port", str(int(prev[k][1])))
                mode = prev.get("mode", "none")
                run("gsettings", "set", sch, "mode", _gs_str(mode if mode in ("none", "manual", "auto") else "none"))
        SYSPROXY["on"] = on
        try:
            mk = HOME / "sysproxy.json"
            if on:
                HOME.mkdir(parents=True, exist_ok=True)
                atomic_write(mk, json.dumps({"prev": SYSPROXY["prev"], "ts": time.time()}), 0o600)
            else:
                mk.unlink(missing_ok=True)
        except OSError:
            pass
    except Exception as e:
        log(f"تنظیم پروکسی سیستم ناموفق بود: {e}")


def recover_system_proxy() -> bool:
    """اگر اجرای قبلی تمیز بسته نشده بود (پروکسی سیستم هنوز به پورتی اشاره می‌کند که کسی گوش نمی‌دهد = اینترنت قطع)،
    پروکسی سیستم به حالت قبل برمی‌گردد."""
    mk = HOME / "sysproxy.json"
    if not mk.exists():
        return False
    try:
        prev = json.loads(mk.read_text()).get("prev")
        SYSPROXY["prev"] = prev if isinstance(prev, dict) else (tuple(prev) if prev else None)
    except Exception:
        pass
    log("ℹ اجرای قبلی بدون خروجِ تمیز بسته شده بود (کرش، خاموشیِ ناگهانی یا بستنِ اجباری)؛ پروکسی سیستم به حالت قبل برگردانده شد")
    set_system_proxy(0, False)
    try:
        mk.unlink(missing_ok=True)
    except OSError:
        pass
    return True


def restore_system_proxy() -> None:
    if SYSPROXY["on"]:
        set_system_proxy(0, False)


def _win_proxy_state() -> tuple:
    """(روشن؟، آدرس) پروکسی سیستم ویندوز؛ برای تشخیصِ باقی‌مانده‌ی اجرای قبلی."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Internet Settings") as k:
            en = winreg.QueryValueEx(k, "ProxyEnable")[0]
            srv = winreg.QueryValueEx(k, "ProxyServer")[0]
        return int(en), str(srv or "")
    except Exception:
        return 0, ""


def recover_stale_system_proxy() -> bool:
    """ویندوز: اگر پروکسی سیستم هنوز به 127.0.0.1:<پورت خودمان> اشاره می‌کند ولی نشانه‌ی ما (sysproxy.json) نیست
    (اجرای قبلی ناگهانی مرد یا پاک‌سازی‌اش نرسید)، خاموشش می‌کند؛ وگرنه مرورگر تا ابد «اینترنت قطع» می‌دهد.
    فقط پورتی که خودِ برنامه استفاده می‌کند (http_port/socks_port) دست می‌خورد، نه پروکسی دلخواه کاربر."""
    if not IS_WIN:
        return False
    try:
        en, srv = _win_proxy_state()
    except Exception:
        return False
    if not en or not srv:
        return False
    ports = {"10809", "10808"}          # پورت‌های پیش‌فرض خودمان (--http-port / --socks-port)
    if not any(srv.strip() == f"127.0.0.1:{p}" or srv.strip() == f"localhost:{p}" for p in ports):
        return False
    log("ℹ پروکسی سیستم هنوز به پورت خودمان اشاره می‌کرد (اجرای قبلی ناگهانی بسته شد)؛ خاموش شد")
    set_system_proxy(0, False)
    return True


# --------------------------------------------------------------------------- #
#  قوانین دلخواه (دامنه/برنامه)، شروع خودکار، اعلان، پشتیبان‌گیری
# --------------------------------------------------------------------------- #
RULE_KEYS = ("direct", "proxy", "block", "app_proxy", "app_direct")
_DOM_RE = re.compile(r"^[a-z0-9]([a-z0-9\-.]{0,251}[a-z0-9])?$")
_APP_RE = re.compile(r"^[\w.\- ()+]{1,64}$")


def clean_rules(raw) -> dict:
    """قوانین دلخواه را اعتبارسنجی/پاک‌سازی می‌کند (ValueError با پیام فارسی)."""
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise ValueError("قوانین باید یک شیء باشند")
    out: dict = {}
    for k in RULE_KEYS:
        items = raw.get(k, [])
        if isinstance(items, str):
            items = items.splitlines()
        if not isinstance(items, list) or len(items) > 300:
            raise ValueError("هر فهرست قانون حداکثر ۳۰۰ مورد می‌تواند داشته باشد")
        res: list = []
        for x in items:
            x = str(x).strip()
            if not x or x.startswith("#"):
                continue
            if k.startswith("app_"):
                if not _APP_RE.match(x):
                    raise ValueError(f"نام برنامه نامعتبر است (فقط نام فایل، مثل chrome.exe): {x[:40]}")
            else:
                x = x.lower()
                for pre in ("domain:", "*."):
                    if x.startswith(pre):
                        x = x[len(pre):]
                x = x.strip(".")
                if not _DOM_RE.match(x) or "." not in x:
                    raise ValueError(f"دامنه نامعتبر است (مثل example.com): {x[:60]}")
            if x not in res:
                res.append(x)
        out[k] = res
    return out


def autostart_cmd() -> list:
    if getattr(sys, "frozen", False):        # نسخه‌ی .exe (PyInstaller): خودِ فایل اجرایی رابط گرافیکی را بالا می‌آورد
        return [sys.executable, "--no-browser"]
    exe = sys.executable or "python"
    if IS_WIN:                              # pythonw: بدون پنجره‌ی کنسول
        w = Path(exe).with_name("pythonw.exe")
        exe = str(w) if w.exists() else exe
    script = str(Path(__file__).with_name("smartbypass_gui.pyw")) if Path(__file__).with_name("smartbypass_gui.pyw").exists() \
        else str(Path(__file__).resolve())
    args = [exe, script]
    if script.endswith("smartbypass.py"):
        args.append("--gui")
    return args + ["--no-browser"]


def autostart_set(enabled: bool) -> tuple:
    """(ok، پیام). ویندوز: Task Scheduler با بالاترین سطح (اگر ادمین باشیم؛ برای TUN/kill switch لازم است) وگرنه کلید Run کاربر.
    لینوکس: فایل .desktop در ~/.config/autostart. مک: پشتیبانی نمی‌شود."""
    try:
        cmd = autostart_cmd()
        if IS_WIN:
            line = " ".join(f'"{c}"' if " " in c else c for c in cmd)
            if enabled:
                if is_admin():
                    rc, out = _sh(["schtasks", "/Create", "/TN", "SmartBypass", "/TR", line, "/SC", "ONLOGON", "/RL", "HIGHEST", "/F"])
                    if rc != 0:
                        return False, f"ساخت وظیفه‌ی زمان‌بندی ناموفق بود: {out.strip()[:120]}"
                    _autostart_run_key(None)             # فقط یک روش فعال باشد
                    return True, "با ورود به ویندوز با دسترسی ادمین اجرا می‌شود (برای TUN و kill switch مناسب است)"
                rc = _autostart_run_key(line)
                if not rc:
                    return False, "ثبت در Startup ممکن نشد"
                return True, "با ورود به ویندوز اجرا می‌شود (بدون ادمین؛ برای TUN/kill switch برنامه را یک‌بار با Administrator باز کنید و این گزینه را دوباره ذخیره کنید)"
            _sh(["schtasks", "/Delete", "/TN", "SmartBypass", "/F"])
            _autostart_run_key(None)
            return True, "شروع خودکار خاموش شد"
        if sys.platform.startswith("linux"):
            f = Path.home() / ".config" / "autostart" / "smartbypass.desktop"
            if enabled:
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text("[Desktop Entry]\nType=Application\nName=SmartBypass\nExec=" + " ".join(shlex.quote(c) for c in cmd) + "\n"
                             "X-GNOME-Autostart-enabled=true\n", encoding="utf-8")
                return True, "با ورود به سیستم اجرا می‌شود"
            f.unlink(missing_ok=True)
            return True, "شروع خودکار خاموش شد"
        return False, "شروع خودکار روی این سیستم‌عامل پشتیبانی نمی‌شود"
    except Exception as e:
        return False, f"{type(e).__name__}: {str(e)[:100]}"


def _autostart_run_key(line: Optional[str]) -> bool:
    """HKCU\\...\\Run: مقدار می‌گذارد یا (line=None) پاک می‌کند."""
    try:
        import winreg
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE)
        try:
            if line is None:
                try:
                    winreg.DeleteValue(k, "SmartBypass")
                except FileNotFoundError:
                    pass
            else:
                winreg.SetValueEx(k, "SmartBypass", 0, winreg.REG_SZ, line)
        finally:
            winreg.CloseKey(k)
        return True
    except Exception:
        return False


_NOTIFY = {"on": True, "last": {}}


def notify(title: str, text: str = "") -> None:
    """اعلان سیستم‌عامل (بدون وابستگی). هر پیام یکسان حداکثر هر ۲۰ ثانیه؛ هر خطایی بی‌صدا نادیده گرفته می‌شود."""
    if not _NOTIFY["on"]:
        return
    now = time.time()
    key = title + "|" + text
    if now - _NOTIFY["last"].get(key, 0) < 20:
        return
    _NOTIFY["last"][key] = now
    threading.Thread(target=_notify_now, args=(title, text), daemon=True).start()


def _notify_now(title: str, text: str) -> None:
    try:
        env = dict(os.environ, SB_T=title[:120], SB_X=text[:240])
        if IS_WIN:
            ps = ("[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null;"
                  "$t=[Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent(1);"
                  "$x=$t.GetElementsByTagName('text');"
                  "$x.Item(0).AppendChild($t.CreateTextNode($env:SB_T)) | Out-Null;"
                  "$x.Item(1).AppendChild($t.CreateTextNode($env:SB_X)) | Out-Null;"
                  "$n=[Windows.UI.Notifications.ToastNotification]::new($t);"
                  "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\\WindowsPowerShell\\v1.0\\powershell.exe').Show($n)")
            subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], env=env, capture_output=True,
                           timeout=20, creationflags=0x08000000)
        elif sys.platform == "darwin":
            subprocess.run(["osascript", "-e", 'display notification (system attribute "SB_X") with title (system attribute "SB_T")'],
                           env=env, capture_output=True, timeout=10)
        elif shutil.which("notify-send"):
            subprocess.run(["notify-send", "-a", "SmartBypass", title, text], capture_output=True, timeout=10)
    except Exception:
        pass


BACKUP_FORMAT = "smartbypass-backup"


def make_backup() -> dict:
    """پشتیبان کامل تنظیمات + کانفیگ‌های دستی.

    رازها (پین پنل و رمز LAN) رمزنگاری‌شده بیرون می‌روند تا فایل پشتیبان روی دیسک/ابر
    متنِ خامِ رمز را نداشته باشد؛ apply_backup همان مقدارِ enc:v1: را بی‌تغییر برمی‌گرداند
    (load_config خودش رمزگشایی می‌کند).
    """
    cfg = load_config()
    for k in _SECRET_FIELDS:
        if cfg.get(k):
            try:
                cfg[k] = _enc_secret(cfg[k])
            except Exception:
                cfg.pop(k, None)
    return {"format": BACKUP_FORMAT, "version": VERSION, "time": int(time.time()),
            "config": cfg, "mine": mine_read()}


def apply_backup(data) -> dict:
    """بازیابی از فایل پشتیبان: همه‌چیز اعتبارسنجی می‌شود؛ هر بخشِ نامعتبر رد می‌شود و بقیه اعمال می‌شود.
    -> {"settings": بله/خیر، "mine": تعداد، "skipped": تعداد}"""
    if not isinstance(data, dict) or data.get("format") != BACKUP_FORMAT:
        raise ValueError("این فایل، پشتیبانِ SmartBypass نیست")
    res = {"settings": False, "mine": 0, "skipped": 0}
    cfg_in = data.get("config")
    if isinstance(cfg_in, dict):
        ui = ui_settings(cfg_in)
        ui["rules"] = cfg_in.get("rules") or {}
        ui.pop("lang", None)
        new = cfg_from_ui(ui, load_config(), 10810)
        for k in ("autostart", "notify", "profile"):          # کلیدهای تازه هم اگر معتبرند
            if k in cfg_in:
                new[k] = cfg_in[k] if k != "profile" or cfg_in[k] in PROFILES else "balanced"
        save_config(new)
        res["settings"] = True
    lines = []
    for ln in (data.get("mine") if isinstance(data.get("mine"), list) else []):
        ln = str(ln).strip()
        if ln.lower().startswith(("http://", "https://")) or parse_any(ln) is not None:
            if ln not in lines:
                lines.append(ln)
        else:
            res["skipped"] += 1
    if lines:
        old = mine_read()
        merged = old + [x for x in lines if x not in old]
        mine_write(merged)
        res["mine"] = len(merged) - len(old)
    return res


# --------------------------------------------------------------------------- #
#  Kill switch (فقط ویندوز، نیاز به ادمین): تا وقتی برنامه باز است، فقط ترافیکِ خودِ فیلترشکن (و شبکه‌ی محلی) آزاد است.
#  اگر فیلترشکن قطع شود، اینترنت «مستقیم» نمی‌رود. هر خروج/قطع‌کردنِ تمیز قوانین را برمی‌گرداند؛ بعد از کرش، اجرای
#  بعدیِ برنامه برمی‌گرداند. فرمان اضطراری:  smartbypass.py --killswitch-off
# --------------------------------------------------------------------------- #
IS_WIN = os.name == "nt"
_EXE_SUFFIX_OVERRIDE: Optional[str] = None     # تست‌ها: نام فایل اجرایی داخل بسته را ثابت می‌کند
KS_NAME = "SmartBypassKS"
KS_LAN = ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "169.254.0.0/16", "224.0.0.0/4", "255.255.255.255",
          "fe80::/10", "ff00::/8", "LocalSubnet"]


def _ks_file() -> Path:
    return HOME / "killswitch.json"


def _sh(args: list, timeout: float = 40.0) -> tuple:
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, creationflags=0x08000000 if os.name == "nt" else 0)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except Exception as e:
        return 1, str(e)


def ks_parse_policies(text: str) -> list:
    """سیاست‌های فعلی فایروال برای (Domain, Private, Public) به ترتیب؛ مستقل از زبان ویندوز."""
    m = re.findall(r"(?i)(block|allow)inbound\w*\s*,\s*(block|allow)outbound\w*", text or "")
    pol = [f"{a.lower()}inbound,{b.lower()}outbound" for a, b in m]
    return pol if len(pol) == 3 else ["blockinbound,allowoutbound"] * 3


def ks_active() -> bool:
    return _ks_file().exists()


def ks_enable(programs: list, tun: bool = False, iran_cidrs: Optional[list] = None) -> str:
    """"" = فعال شد؛ وگرنه علت خطا (و همه‌چیز برگردانده شده)."""
    if not IS_WIN:
        return "kill switch فعلاً فقط روی ویندوز پشتیبانی می‌شود"
    if not is_admin():
        return "نیاز به دسترسی ادمین دارد"
    rc, out = _sh(["netsh", "advfirewall", "show", "allprofiles", "firewallpolicy"])
    if rc != 0:
        return "خواندن وضعیت فایروال ممکن نشد (سرویس Windows Firewall خاموش است؟)"
    orig = ks_parse_policies(out)
    try:
        HOME.mkdir(parents=True, exist_ok=True)
        atomic_write(_ks_file(), json.dumps({"policies": orig, "t": int(time.time())}).encode())   # اول نشانه؛ تا هر کرشی قابل‌برگرداندن باشد
    except Exception as e:
        return f"ذخیره‌ی نشانه‌ی بازیابی ممکن نشد: {e}"
    ok = True
    for prog in dict.fromkeys(p for p in programs if p and os.path.exists(p)):
        rc, _ = _sh(["netsh", "advfirewall", "firewall", "add", "rule", f"name={KS_NAME}", "dir=out", "action=allow",
                     f"program={prog}", "enable=yes", "profile=any"])
        ok = ok and rc == 0
    ranges = list(KS_LAN)
    if tun:
        ranges += [TUN_FAKE_RANGE, TUN_FAKE6, "198.51.100.0/30", "fdfe:dcba:9876::/126"]
    chunks = [ranges]
    if tun and iran_cidrs:                    # در TUN سایت‌های ایرانی مستقیم می‌روند؛ پس بازه‌های ایران هم آزاد
        cur: list = []
        for c in iran_cidrs:
            cur.append(c)
            if len(",".join(cur)) > 6000:
                chunks.append(cur)
                cur = []
        if cur:
            chunks.append(cur)
    for ch in chunks:
        rc, _ = _sh(["netsh", "advfirewall", "firewall", "add", "rule", f"name={KS_NAME}", "dir=out", "action=allow",
                     "remoteip=" + ",".join(ch), "enable=yes", "profile=any"])
        ok = ok and rc == 0
    if ok:
        rc, _ = _sh(["netsh", "advfirewall", "set", "allprofiles", "firewallpolicy", "blockinbound,blockoutbound"])
        ok = rc == 0
    if not ok:
        ks_disable()
        return "اعمال قوانین فایروال ناموفق بود (همه‌چیز برگردانده شد)"
    return ""


def ks_state_failed(ks_state: str) -> bool:
    """kill switch فعال نشد/خودکار برداشته شد ولی ممکن است قوانینش جا مانده باشد؛ خروج باید پاکش کند."""
    return ks_state == "failed"


def ks_cleanup_on_exit() -> None:
    """قبل از خروج: هم نشانه‌ی killswitch.json را بردار، هم اگر قانون SmartBypassKS بی‌نشانه جا مانده بود پاکش کن."""
    try:
        if ks_active():
            ks_disable()
        elif IS_WIN:
            ks_disable_orphan()
    except Exception:
        pass


def ks_rule_exists() -> bool:
    """آیا قانون فایروالِ SmartBypassKS روی این سیستم هست؟ (مستقل از نشانه‌ی killswitch.json)"""
    rc, out = _sh(["netsh", "advfirewall", "firewall", "show", "rule", f"name={KS_NAME}"])
    return rc == 0 and KS_NAME.lower() in (out or "").lower()


def ks_policy_locked() -> bool:
    """آیا خروجیِ فایروال (در یکی از پروفایل‌ها) مسدود شده است؟ این نشانه‌ی همان «اینترنت قطع» است."""
    rc, out = _sh(["netsh", "advfirewall", "show", "allprofiles", "firewallpolicy"])
    if rc != 0:
        return False
    return any(p.endswith("blockoutbound") for p in ks_parse_policies(out))


def ks_disable_orphan() -> bool:
    """قانون SmartBypassKS بدون نشانه‌ی killswitch.json (خروج ناتمیز/بسته‌شدن ناگهانی) باقی مانده:
    پاکش می‌کند و سیاست پیش‌فرض امن را برمی‌گرداند. True = چیزی پاک شد.
    اگر قانون رفته باشد ولی خروجی‌های فایروال هنوز بسته باشد (نشانه‌ی گم‌شده/خراب)، همان سیاست هم باز می‌شود."""
    rule, locked = ks_rule_exists(), ks_policy_locked()
    if not (rule or locked):
        return False
    if rule:
        _sh(["netsh", "advfirewall", "firewall", "delete", "rule", f"name={KS_NAME}"])
    for prof in ("domainprofile", "privateprofile", "publicprofile"):
        _sh(["netsh", "advfirewall", "set", prof, "firewallpolicy", "blockinbound,allowoutbound"])
    log("🔓 قانون باقی‌مانده‌ی kill switch (بدون نشانه) برداشته شد")
    return True


def ks_disable() -> bool:
    """قوانین ما را حذف و سیاست فایروال را به حالت اولش برمی‌گرداند. هر بار ایمن است (idempotent).
    نشانه‌ی killswitch.json نباشد ولی قانون SmartBypassKS باقی مانده باشد (خروج ناتمیز/بسته‌شدن ناگهانی)،
    هم پاک‌سازی می‌شود؛ وگرنه اینترنت تا ابد بسته می‌ماند."""
    f = _ks_file()
    if not IS_WIN:
        return False
    if not f.exists():
        ks_disable_orphan()
        return False
    try:
        pol = json.loads(f.read_text()).get("policies")
    except Exception:
        pol = None
    if not (isinstance(pol, list) and len(pol) == 3 and all(isinstance(x, str) and re.fullmatch(r"(block|allow)inbound,(block|allow)outbound", x) for x in pol)):
        pol = ["blockinbound,allowoutbound"] * 3
    done = True
    for prof, val in zip(("domainprofile", "privateprofile", "publicprofile"), pol):
        rc, _ = _sh(["netsh", "advfirewall", "set", prof, "firewallpolicy", val])
        done = done and rc == 0
    _sh(["netsh", "advfirewall", "firewall", "delete", "rule", f"name={KS_NAME}"])
    if done:
        try:
            f.unlink()
        except OSError:
            pass
    return done


def tun_cleanup() -> None:
    """اگر پروسه‌ی TUN (sing-box) ناگهانی مرد/کشته شد، کارت مجازی و روت‌های 0/0 و DNS آن ممکن است جا بمانند
    و اینترنت را ببندند. فقط اگر کارت مجازی SmartBypass وجود داشت، کارت را می‌بندد و روت‌هایش را پاک می‌کند."""
    if not IS_WIN:
        return
    rc, out = _sh(["netsh", "interface", "show", "interface", "name=SmartBypass"])
    if rc != 0 or "SmartBypass" not in (out or ""):
        return                      # کارت مجازی وجود ندارد؛ دست به تنظیمات کاربر نمی‌زنیم
    try:
        _sh(["netsh", "interface", "set", "interface", "SmartBypass", "admin", "disable"])
    except Exception:
        pass
    try:
        _sh(["netsh", "interface", "ipv4", "delete", "route", "0.0.0.0/0", "SmartBypass"])
    except Exception:
        pass
    try:
        _sh(["netsh", "interface", "ipv6", "delete", "route", "::/0", "SmartBypass"])
    except Exception:
        pass


# --------------------------------------------------------------------------- #
#  «دکتر وب» — تعمیر کامل شبکه‌ی ویندوز با یک کلیک
# --------------------------------------------------------------------------- #
def _reg_get_dword(path: str, name: str) -> int:
    """خواندن یک مقدار DWORD از رجیستری (۰ اگر نبود)."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as k:
            v, _ = winreg.QueryValueEx(k, name)
            return int(v)
    except Exception:
        return 0


def _reg_del(key_path: str, names) -> bool:
    """حذف کلیدهای رجیستری (اگر نبودند، بی‌صدا رد می‌شود)."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as k:
            for nm in names:
                try:
                    winreg.DeleteValue(k, nm)
                except OSError:
                    pass
        return True
    except Exception:
        return False


def _reg_set_dword(key_path: str, name: str, val: int) -> bool:
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as k:
            winreg.SetValueEx(k, name, 0, winreg.REG_DWORD, int(val))
        return True
    except Exception:
        return False


def _flush_dns_cache() -> None:
    try:
        import ctypes
        ctypes.windll.Wininet.InternetSetOptionW(0, 39, 0, 0)   # INTERNET_OPTION_SETTINGS_CHANGED
        ctypes.windll.Wininet.InternetSetOptionW(0, 37, 0, 0)   # INTERNET_OPTION_REFRESH
    except Exception:
        pass


def _win_dns_state() -> dict:
    """تنظیمات DNS کارت‌های شبکه‌ی ویندوز: {name: [server,...]} (خالی = خودکار/DHCP)."""
    out: dict = {}
    try:
        rc, txt = _sh(["powershell", "-NoProfile", "-Command",
                       "Get-DnsClientServerAddress -AddressFamily IPv4 | "
                       "ForEach-Object { $_.InterfaceAlias + '|' + ($_.ServerAddresses -join ',') }"], 25.0)
        if rc != 0:
            return out
        for line in (txt or "").splitlines():
            if "|" in line:
                nm, srv = line.split("|", 1)
                out[nm.strip()] = [x for x in srv.split(",") if x.strip()]
    except Exception:
        pass
    return out


def doctor_web(progress=None) -> list:
    """«دکتر وب»: همه‌ی خرابکاری‌های احتمالیِ شبکه‌ی ویندوز را برمی‌گرداند تا اینترنتِ عادی برگردد.
    ترتیب: پروکسی سیستم → فایروال kill switch → کارت/روت‌های TUN → Winsock/TCP-IP → DNS → کش DNS.
    هر قدم یک خط گزارش فارسی برمی‌گرداند (خروجی هم در پنل نشان داده می‌شود)."""
    say = progress or (lambda m: None)
    lines: list = []

    def add(msg: str) -> None:
        lines.append(msg)
        try:
            say(msg)
        except Exception:
            pass

    add("🩺 دکتر وب: شروع بررسی و تعمیر شبکه…")

    # 1) پروکسی سیستم: خاموش کردن پروکسیِ جا‌مانده (فقط اگر به پورت خودمان اشاره می‌کند)
    try:
        if IS_WIN:
            en, srv = _win_proxy_state()
            if en and srv:
                ports = {"10809", "10808"}
                if any(srv.strip() in (f"127.0.0.1:{p}", f"localhost:{p}") for p in ports):
                    set_system_proxy(0, False)
                    add("✅ پروکسی سیستم (127.0.0.1) خاموش شد")
                else:
                    add(f"ℹ پروکسی سیستم روی {srv[:40]} است (مالِ ما نیست) — دست نخورد")
            else:
                add("✅ پروکسی سیستم خاموش است")
        else:
            restore_system_proxy()
            add("✅ پروکسی سیستم بررسی شد")
    except Exception as e:
        add(f"⚠ پروکسی سیستم: {e!r}")

    # 2) فایروال kill switch: قانون و سیاست‌ها
    if IS_WIN:
        try:
            if ks_active() or ks_rule_exists() or ks_policy_locked():
                ks_disable()
                ks_disable_orphan()
                add("✅ فایروال kill switch برداشته شد (قانون SmartBypassKS + سیاست خروجی)")
            else:
                add("✅ فایروال kill switch فعال نبود")
        except Exception as e:
            add(f"⚠ فایروال: {e!r}")

        # 3) کارت مجازی و روت‌های TUN
        try:
            rc, out = _sh(["netsh", "interface", "show", "interface", "name=SmartBypass"])
            if rc == 0 and "SmartBypass" in (out or ""):
                tun_cleanup()
                add("✅ کارت مجازی SmartBypass و روت‌های 0.0.0.0/0 و ::/0 پاک شد")
            else:
                add("✅ کارت مجازی TUN وجود ندارد")
        except Exception as e:
            add(f"⚠ کارت TUN: {e!r}")

        # 4) Winsock و TCP/IP (همان کاری که netsh winsock reset / netsh int ip reset می‌کند)
        try:
            rc1, _ = _sh(["netsh", "winsock", "reset"], 30.0)
            rc2, _ = _sh(["netsh", "int", "ip", "reset"], 30.0)
            if rc1 == 0 or rc2 == 0:
                add("✅ Winsock و TCP/IP بازنشانی شد (مثل netsh winsock reset و netsh int ip reset)")
            else:
                add("⚠ بازنشانی Winsock/TCP-IP نیاز به دسترسی ادمین دارد")
        except Exception as e:
            add(f"⚠ Winsock/TCP-IP: {e!r}")

        # 5) DNS: اگر DNS دستیِ خرابی گذاشته شده، به خودکار (DHCP) برگردان
        try:
            dns = _win_dns_state()
            bad = {n: v for n, v in dns.items() if v}
            if bad:
                changed = 0
                for nm, servers in bad.items():
                    # کارت‌های مجازی/تونل/لوپ‌بک DNS دستی دارند و باید همان بمانند
                    if re.search(r"loopback|pseudo|tunnel|teredo|isatap|wsl|docker|vethernet|smartbypass",
                                 nm, re.I):
                        continue
                    rc, _ = _sh(["netsh", "interface", "ipv4", "set", "dns", f"name={nm}", "source=dhcp"], 20.0)
                    if rc == 0:
                        changed += 1
                if changed:
                    add(f"✅ DNS {changed} کارت به حالت خودکار (DHCP) برگشت")
                else:
                    add("ℹ DNS دستی بود ولی تغییرش نیاز به ادمین دارد")
            else:
                add("✅ DNS همه‌ی کارت‌ها خودکار است")
        except Exception as e:
            add(f"⚠ DNS: {e!r}")

        # 6) کش DNS + رجیستری پروکسیِ خراب
        try:
            _sh(["ipconfig", "/flushdns"], 20.0)
            add("✅ کش DNS پاک شد")
        except Exception as e:
            add(f"⚠ کش DNS: {e!r}")
        try:
            _reg_del(r"Software\Microsoft\Windows\CurrentVersion\Internet Settings",
                     ["ProxyOverride", "AutoConfigURL"])
            _reg_set_dword(r"Software\Microsoft\Windows\CurrentVersion\Internet Settings", "ProxyEnable", 0)
            _flush_dns_cache()
            add("✅ تنظیمات پروکسی رجیستری پاک شد (ProxyOverride / AutoConfigURL)")
        except Exception as e:
            add(f"⚠ رجیستری پروکسی: {e!r}")

        # 6b) تشخیص خودکار پروکسی (WPAD) — اگر روشن باشد ویندوز دنبال pac می‌گردد و اینترنت کند/خراب می‌شود
        try:
            cur = _reg_get_dword(r"Software\Microsoft\Windows\CurrentVersion\Internet Settings",
                                 "AutoDetect")
            if cur:
                _reg_set_dword(r"Software\Microsoft\Windows\CurrentVersion\Internet Settings",
                               "AutoDetect", 0)
                add("✅ تشخیص خودکار پروکسی (WPAD) خاموش شد")
            else:
                add("✅ تشخیص خودکار پروکسی (WPAD) خاموش بود")
        except Exception as e:
            add(f"⚠ WPAD: {e!r}")

        # 6c) پروکسی سطح سرویس ویندوز (WinHTTP) — مرورگرها از آن استفاده نمی‌کنند ولی برخی برنامه‌ها می‌کنند
        try:
            rc, out = _sh(["netsh", "winhttp", "show", "proxy"], 20.0)
            m = re.search(r"(?i)(?:proxy server|پروکسی سرور)\s*[:：]\s*(\S+)", out or "")
            if m and m.group(1).lower() not in ("(null)", "direct", "none"):
                rc2, _ = _sh(["netsh", "winhttp", "reset", "proxy"], 20.0)
                add("✅ پروکسی WinHTTP بازنشانی شد" if rc2 == 0 else "⚠ پروکسی WinHTTP تنظیم بود ولی پاک نشد (ادمین لازم است)")
            else:
                add("✅ پروکسی WinHTTP تنظیم نبود")
        except Exception as e:
            add(f"⚠ WinHTTP: {e!r}")

        # 6d) قوانین فایروالِ دیگر که ممکن است بلوک کرده باشند (فقط گزارش، دست نمی‌خورد)
        try:
            rc, out = _sh(["netsh", "advfirewall", "show", "allprofiles", "state"], 20.0)
            off = len(re.findall(r"(?i)\bOFF\b", out or ""))
            if off:
                add(f"ℹ فایروال ویندوز در {off} پروفایل خاموش است (اگر عمدی است کاری لازم نیست)")
            else:
                add("✅ فایروال ویندوز روشن است")
        except Exception as e:
            add(f"⚠ وضعیت فایروال: {e!r}")

        # 6e) کارت‌های شبکه‌ی غیرفعال‌شده را دوباره روشن کن (اگر کاربر یا برنامه‌ای خاموششان کرده)
        try:
            rc, out = _sh(["netsh", "interface", "show", "interface"], 20.0)
            disabled = []
            for line in (out or "").splitlines():
                if not re.search(r"(?i)\bdisabled\b|غیرفعال", line):
                    continue
                # ستون‌ها: Admin State | State | Type | Interface Name — نام آخرین می‌آید
                nm = re.sub(r"\s+(?:Disabled|غیرفعال)\s*$", "", line).strip().split()[-1] if line.strip() else ""
                if nm and not re.search(r"(?i)loopback|smartbypass|tunnel|teredo|isatap|wsl|docker|vethernet", nm):
                    disabled.append(nm)
            if disabled:
                back = 0
                for nm in disabled[:6]:
                    rc2, _ = _sh(["netsh", "interface", "set", "interface", f"name={nm}", "admin=enable"], 20.0)
                    back += 1 if rc2 == 0 else 0
                add(f"✅ {back} کارت شبکه‌ی غیرفعال دوباره روشن شد" if back else
                    "⚠ کارت شبکه‌ی غیرفعال پیدا شد ولی روشن‌کردنش ادمین لازم دارد")
            else:
                add("✅ کارت شبکه‌ی غیرفعالی پیدا نشد")
        except Exception as e:
            add(f"⚠ کارت‌های شبکه: {e!r}")

    # 7) تست نهایی اینترنت
    try:
        ok = _local_ok_sync()
        add("🌐 اینترنت برقرار است" if ok else "⚠ اینترنت هنوز برقرار نشد — ممکن است قطعی از سمت ISP باشد")
    except Exception:
        add("⚠ تست نهایی اینترنت انجام نشد")

    add("🩺 دکتر وب تمام شد.")
    try:                                   # گزارش کامل، جدا از لاگِ کوتاهِ پنل
        HOME.mkdir(parents=True, exist_ok=True)
        atomic_write(HOME / "doctor-web.txt", redact("\n".join(lines) + "\n"))
    except Exception:
        pass
    return lines


def ks_recover() -> bool:
    """اجرای قبلی بدون خروج تمیز بسته شده و kill switch هنوز فعال است: برگردان تا اینترنت بی‌دلیل قطع نماند."""
    if ks_active() and ks_disable():
        log("🔓 kill switch اجرای قبلی (که تمیز بسته نشده بود) برداشته شد")
        return True
    if not ks_active() and IS_WIN and ks_disable_orphan():
        return True
    return False


@atexit.register
def _cleanup() -> None:
    try:
        (HOME / "panel.json").unlink(missing_ok=True)
    except OSError:
        pass
    restore_system_proxy()
    ks_cleanup_on_exit()
    for pid in list(_PIDS):
        _kill_pid(pid)
        _pid_mark(pid, False)
    release_instance_lock()


# --------------------------------------------------------------------------- #
#  داشبورد محلی
# --------------------------------------------------------------------------- #

def _logo_candidates() -> list:
    """همه‌ی جاهایی که ممکن است logo.png باشد: کنار اسکریپت، کنار exe، و داخل بسته‌ی PyInstaller."""
    out = []
    try:
        out.append(Path(__file__).with_name("logo.png"))
    except Exception:
        pass
    try:
        out.append(Path(sys.executable).with_name("logo.png"))          # کنار SmartBypass.exe
        out.append(Path(sys.executable).with_name("_internal") / "logo.png")
    except Exception:
        pass
    try:
        meip = getattr(sys, "_MEIPASS", None)                            # PyInstaller onefile/onedir
        if meip:
            out.append(Path(meip) / "logo.png")
    except Exception:
        pass
    try:
        out.append(Path.cwd() / "logo.png")
    except Exception:
        pass
    return out


def _logo_data_uri() -> str:
    """لوگوی برنامه (logo.png) به‌صورت data URI برای پنل وب — در exe هم پیدا می‌شود."""
    for p in _logo_candidates():
        try:
            if p.exists() and p.is_file():
                return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode("ascii")
        except Exception:
            continue
    return ""


_LOGO_URI: str = _logo_data_uri()

PAGE = r"""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light dark"><title>SmartBypass</title>
<link rel="icon" href="@@LOGO@@">
<script>(function(){try{var p=localStorage.getItem('sb_theme')||'auto';var d=p==='dark'||(p==='auto'&&matchMedia('(prefers-color-scheme: dark)').matches);document.documentElement.setAttribute('data-theme',d?'dark':'light');}catch(e){document.documentElement.setAttribute('data-theme','dark');}})();</script>
<style>
.rl{display:block;margin:0 0 10px}.rl>span{display:block;font-size:.82rem;margin-bottom:4px}.rl textarea{width:100%;min-height:64px}
.card.wide{grid-column:1/-1}.st-ok{color:#0d6b46;font-weight:600}html[data-theme=dark] .st-ok{color:var(--ok)}.st-bad{color:var(--bad,#c0392b)}.st-warn{color:var(--warn,#8f5a08);font-weight:600}
:root{--bg:#f2f5fa;--fg:#0f172a;--mut:#5a6a83;--card:#fff;--bd:#e2e8f2;--row:#f4f6fb;--side:#fff;--ok:#059669;--okbg:#dcfaee;--warn:#b45309;--warnbg:#fdf0d3;--bad:#dc2626;--badbg:#fde6e4;--pri:#2554d8;--prifg:#fff;--lat:#2f6bff;--dl:#059669;--rate:#7c3aed;--sh:0 1px 2px rgba(15,23,42,.05),0 8px 28px rgba(15,23,42,.06);--accent:var(--pri)}
:root{--mono:ui-monospace,"SF Mono",Consolas,monospace}
html[data-theme=dark]{--bg:#0b1220;--fg:#e8ecf4;--mut:#98a4b8;--pri:#5cc8ff;--prifg:#06243a;--card:#0f1521;--bd:#1c2434;--row:#151c2b;--side:#0c111b;--ok:#34d399;--okbg:rgba(52,211,153,.13);--warn:#fbbf24;--warnbg:rgba(251,191,36,.13);--bad:#f87171;--badbg:rgba(248,113,113,.13);--pri:#5b94ff;--lat:#60a5fa;--dl:#34d399;--rate:#a78bfa;--sh:0 1px 2px rgba(0,0,0,.35),0 10px 30px rgba(0,0,0,.28)}
html[data-st=running]{--accent:var(--ok)}html[data-st=starting],html[data-st=stopping]{--accent:var(--warn)}html[data-st=error]{--accent:var(--bad)}
*{box-sizing:border-box}
html{color-scheme:light dark}html[data-theme=dark]{color-scheme:dark}html[data-theme=light]{color-scheme:light}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.7 system-ui,"Segoe UI",Tahoma,sans-serif;-webkit-font-smoothing:antialiased;min-height:100vh}
body::before{content:"";position:fixed;inset:0;pointer-events:none;background:radial-gradient(760px 320px at 85% -60px,color-mix(in srgb,var(--accent) 16%,transparent),transparent 70%);transition:background .6s}
.i{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round;flex:none}
#shell{display:grid;grid-template-columns:236px minmax(0,1fr);min-height:100vh;position:relative}
#side{background:var(--side);border-inline-end:1px solid var(--bd);padding:18px 14px;display:flex;flex-direction:column;gap:6px;position:sticky;top:0;height:100vh}
.brand{display:flex;align-items:center;gap:10px;padding:2px 8px 16px}
.brand svg.logo{width:34px;height:34px;flex:none}
.brand b{font-size:1.1rem;line-height:1.15;display:block}.brand small{color:var(--mut);font-size:.75rem;display:block}
.nav-i{display:flex;align-items:center;justify-content:flex-start;gap:12px;width:100%;padding:10px 12px;border:0;border-radius:12px;background:transparent;color:var(--mut);font:inherit;font-weight:500;cursor:pointer;text-align:start;position:relative;transition:background .15s,color .15s}
.nav-i:hover{background:var(--row);color:var(--fg)}
.nav-i.on{background:color-mix(in srgb,var(--pri) 14%,transparent);color:var(--pri);font-weight:700}
.nav-i .cnt{margin-inline-start:auto;font-size:.72rem;font-weight:700;padding:0 8px;border-radius:99px;background:var(--row);color:var(--mut)}
.nav-i .dotd{position:absolute;inset-inline-end:12px;top:50%;width:8px;height:8px;margin-top:-4px;border-radius:50%;background:var(--warn)}
.side-foot{margin-top:auto;display:flex;flex-direction:column;gap:8px}
.foot-row{display:flex;gap:8px}
.foot-row button{flex:1}
#main{padding:22px 26px 40px;min-width:0}
.page{display:none;max-width:1040px;margin:0 auto}.page.on{display:block;animation:fade .25s}
@keyframes fade{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
.ph{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin:0 0 16px}
.ph h1{font-size:1.35rem;margin:0}
h2{font-size:1rem;margin:0}
.card{background:var(--card);border:1px solid var(--bd);border-radius:14px;padding:18px;margin-bottom:14px;box-shadow:var(--sh);position:relative}
.card-h{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;margin-bottom:12px}
.card-h .h-ic{width:20px;height:20px;color:var(--acc);flex:none;order:-1;margin-inline-end:-4px;opacity:.9}
.card-h h2{display:flex;align-items:center;gap:8px;flex:1;min-width:0}
.card-h h2{font-size:1.02rem;letter-spacing:-.01em}
.card.acc{border-color:color-mix(in srgb,var(--pri) 35%,var(--bd));background:linear-gradient(135deg,color-mix(in srgb,var(--pri) 7%,var(--card)),var(--card))}
.muted{color:var(--mut)}.small{font-size:.85rem}.hint{color:var(--mut);font-size:.8rem;line-height:1.5;max-width:56ch}
button{font:inherit;padding:8px 16px;border-radius:6px;border:1px solid var(--bd);background:var(--card);color:var(--fg);cursor:pointer;transition:border-color .15s,background .15s,opacity .15s,transform .1s;display:inline-flex;align-items:center;justify-content:center;gap:8px}
button:hover:not(:disabled){border-color:var(--mut)}button:active:not(:disabled){transform:scale(.98)}button:disabled{opacity:.42;cursor:default}
button.primary{background:var(--pri);color:var(--prifg);border-color:var(--pri);font-weight:600}button.primary:hover:not(:disabled){filter:brightness(1.08)}
button.danger{color:var(--bad);border-color:color-mix(in srgb,var(--bad) 45%,var(--bd))}
button.ghost{background:transparent}button.sm{padding:5px 12px;font-size:.85rem;border-radius:6px}
:focus-visible{outline:2px solid var(--pri);outline-offset:2px}
.num{direction:ltr;unicode-bidi:isolate;display:inline-block}
/* hero */
.eyebrow{font:600 11px/1.5 var(--mono);letter-spacing:.16em;color:var(--mut);text-transform:uppercase;margin-bottom:4px;direction:ltr;text-align:right}
.eyebrow b{color:var(--pri);font-weight:700}
.hero{display:grid;grid-template-columns:auto 1fr auto;gap:22px;align-items:center;padding:22px;overflow:hidden}
.hero::before{content:"";position:absolute;inset:0;background:radial-gradient(420px 200px at 100% 0,color-mix(in srgb,var(--accent) 13%,transparent),transparent 70%);pointer-events:none}
.hero>*{position:relative}
.power-wrap{display:flex;flex-direction:column;align-items:center;gap:8px}
.power{width:100px;height:100px;border-radius:50%;padding:0;border:2px solid var(--bd);background:var(--row);color:var(--mut);position:relative}
.power .i{width:40px;height:40px;stroke-width:2}
.power:hover:not(:disabled){border-color:var(--pri);color:var(--pri)}
.power.on{background:radial-gradient(circle at 32% 24%,color-mix(in srgb,var(--ok) 78%,#fff),var(--ok));border-color:transparent;color:#062014;box-shadow:0 0 0 7px color-mix(in srgb,var(--ok) 16%,transparent),0 12px 34px color-mix(in srgb,var(--ok) 38%,transparent);animation:glow 3s ease-in-out infinite}
.power.on:hover:not(:disabled){color:#062014;border-color:transparent;filter:brightness(1.06)}
.power.busy{border-color:transparent;color:var(--warn);background:var(--warnbg)}
.power.busy::after{content:"";position:absolute;inset:-2px;border-radius:50%;border:3px solid transparent;border-top-color:var(--warn);animation:rot 1s linear infinite}
.power.err{border-color:var(--bad);color:var(--bad)}
@keyframes glow{50%{box-shadow:0 0 0 12px color-mix(in srgb,var(--ok) 8%,transparent),0 12px 34px color-mix(in srgb,var(--ok) 38%,transparent)}}
@keyframes rot{to{transform:rotate(360deg)}}
.power-lbl{font-size:.8rem;color:var(--mut);font-weight:600}
.state{font-size:1.7rem;font-weight:800;line-height:1.25}
.hero .state-row{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.msg{font-size:.9rem;color:var(--mut);min-height:1.4em}.msg.warn{color:var(--warn)}
.active-line{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-top:8px}
.aname{font-weight:700;direction:ltr;unicode-bidi:isolate;min-width:0;max-width:min(100%,460px);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.chip-s{font-size:.76rem;padding:2px 10px;border-radius:99px;background:var(--row);border:1px solid var(--bd);color:var(--mut);white-space:nowrap;font-weight:500}
.chip-s.warn{background:var(--warnbg);color:var(--warn);border-color:transparent}
.hero-act{display:flex;flex-direction:column;gap:8px}
.cc{display:inline-flex;align-items:center;justify-content:center;min-width:32px;height:23px;padding:0 7px;border-radius:7px;font:800 .72rem/1 system-ui,sans-serif;letter-spacing:.05em;color:#fff;background:hsl(var(--h,215) 50% 42%);flex:none;direction:ltr}
/* route */
.path{display:flex;align-items:center;gap:0;padding:6px 2px 2px}
.pnode{display:flex;flex-direction:column;align-items:center;gap:4px;min-width:132px;max-width:320px;padding:12px 14px;border:1px solid var(--bd);border-radius:16px;background:var(--row);text-align:center}
.pnode .i{width:26px;height:26px;color:var(--mut)}
.pnode b{font-size:.9rem;line-height:1.3}.pnode small{color:var(--mut);font-size:.76rem;direction:ltr;unicode-bidi:isolate}
.pnode.act{min-width:0;overflow:hidden;border-color:color-mix(in srgb,var(--ok) 55%,var(--bd));background:color-mix(in srgb,var(--ok) 8%,var(--row))}
.pnode.act .nm1{min-width:0;display:flex;align-items:center;gap:6px;direction:ltr;unicode-bidi:isolate;font-weight:700;font-size:.9rem;max-width:300px}
.pnode.act .nm1 span:last-child{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.pnode.off{opacity:.55}
.finding{display:flex;align-items:center;gap:6px;font-size:.85rem;color:var(--warn);padding:4px 2px}
.banner{display:flex;align-items:center;gap:12px;padding:12px 16px;border:1px solid color-mix(in srgb,var(--warn) 55%,var(--bd));background:var(--warnbg);border-radius:16px;margin-bottom:14px}.banner>.i{color:var(--warn);width:26px;height:26px}.banner-t{flex:1;min-width:0}.banner-t b{display:block}.banner-t .small{color:var(--mut)}
.msg-act{display:flex;gap:8px;flex-wrap:wrap;margin-top:8px}.msg-act:empty{display:none}
.chartwrap .ctip{position:absolute;top:6px;transform:translateX(-50%);background:var(--fg);color:var(--bg);padding:3px 10px;border-radius:8px;font-size:.78rem;white-space:nowrap;pointer-events:none;z-index:2;direction:ltr}
.chartwrap .cline{position:absolute;top:0;bottom:0;width:1px;background:var(--mut);opacity:.7;pointer-events:none}
.plink{flex:1;height:2px;min-width:36px;background:var(--bd);position:relative;margin:0 -1px;border-radius:2px}
.plink.on{background:linear-gradient(90deg,var(--ok) 55%,transparent 0) 0 0/14px 2px repeat-x;animation:flow .7s linear infinite}
@keyframes flow{to{background-position-x:-14px}}
[dir=ltr] .plink.on{animation-name:flowl}@keyframes flowl{to{background-position-x:14px}}
.lanes{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:10px;margin-top:16px}
.lane{display:flex;align-items:center;gap:10px;padding:10px 12px;border:1px dashed color-mix(in srgb,var(--warn) 45%,var(--bd));border-radius:6px;background:color-mix(in srgb,var(--warn) 5%,transparent);min-width:0;flex-wrap:wrap}
.rk{width:24px;height:24px;border-radius:50%;background:var(--warnbg);color:var(--warn);font:800 .76rem/24px system-ui;text-align:center;flex:none}
.lane .ln-body{display:flex;flex-direction:column;min-width:0;flex:1 1 100%}
.lane .ln-m{white-space:normal}
.lane .ln-n{direction:ltr;unicode-bidi:isolate;font-size:.88rem;font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0;max-width:100%;line-height:1.35;align-self:flex-start}
.lane .ln-m{direction:ltr;unicode-bidi:isolate;font-size:.76rem;color:var(--mut);white-space:nowrap;line-height:1.35;align-self:flex-start}
[dir=ltr] .lane .ln-m{align-self:flex-start}
.rdy{width:8px;height:8px;border-radius:50%;background:var(--ok);flex:none}
.tring{width:42px;height:42px;flex:none;direction:ltr}
.tring circle{fill:none;stroke-width:3.4}
.tring .tring-bg{stroke:var(--bd)}
.tring .tring-fg{stroke:var(--pri);stroke-linecap:round;stroke-dasharray:97.39;transform:rotate(-90deg);transform-origin:center;transition:stroke-dashoffset .4s ease-out,stroke .4s}
.tring text{font:700 8.5px var(--mono);fill:var(--fg)}
.kpi .v,.ln-m{font-variant-numeric:tabular-nums}
.lane-empty{color:var(--mut);font-size:.88rem;padding:6px 2px}
.spin{display:inline-block;width:12px;height:12px;border:2px solid var(--bd);border-top-color:var(--warn);border-radius:50%;animation:rot .9s linear infinite;vertical-align:-2px;margin-inline-end:6px}
/* kpi */
.kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin-bottom:14px}
.stat-days{display:grid;gap:8px}
.stat-days .sd{display:grid;grid-template-columns:auto 1fr auto auto;gap:10px;align-items:center;padding:8px 10px;border:1px solid var(--bd);border-radius:6px;font-size:.9rem}
.stat-days .bar{height:8px;border-radius:4px;background:linear-gradient(90deg,var(--pri),#2dd4bf);min-width:2px}
.prof-row{display:flex;gap:10px;flex-wrap:wrap}
.prof{padding:10px 16px;border-radius:8px;border:1px solid var(--bd);background:var(--card);color:var(--fg);font-weight:600;cursor:pointer}
.prof:hover{border-color:var(--pri)}
.kpi{background:var(--card);border:1px solid var(--bd);border-radius:6px;padding:14px 16px 10px;box-shadow:var(--sh);overflow:hidden}
.kpi .k{color:var(--mut);font-size:.8rem;font-weight:600}
.kpi .v{font-size:clamp(1.35rem,2.3vw,1.8rem);font-weight:800;line-height:1.2;display:flex;align-items:baseline;gap:6px;margin-top:2px;white-space:nowrap}
.kpi .v small{font-size:.78rem;font-weight:500;color:var(--mut)}
.kpi .v.ok b{color:var(--ok)}.kpi .v.warn b{color:var(--warn)}.kpi .v.bad b{color:var(--bad)}
.kpi .sub{font-size:.78rem;color:var(--mut);min-height:1.3em}
.kpi svg.sp{display:block;width:calc(100% + 32px);height:34px;margin:6px -16px -10px;direction:ltr}
/* chart + events */
.two{display:grid;grid-template-columns:minmax(0,1.45fr) minmax(0,1fr);gap:14px}
.chartwrap{position:relative;direction:ltr}
svg#chart{width:100%;height:210px;background:var(--row);border-radius:14px;display:block}
.chartempty{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:var(--mut);font-size:.88rem;direction:inherit}
.legend{display:flex;gap:18px;flex-wrap:wrap;margin-top:10px;font-size:.84rem}
.legend span::before{content:"";display:inline-block;width:18px;height:3px;border-radius:2px;margin-inline-end:6px;vertical-align:middle}
.l1::before{background:var(--lat)}.l2::before{background:var(--dl)}
ul.ev{list-style:none;margin:0;padding:0;position:relative}
ul.ev li{display:flex;gap:10px;padding:8px 0;align-items:flex-start;font-size:.86rem;position:relative}
ul.ev li::before{content:"";position:absolute;inset-inline-start:4px;top:22px;bottom:-8px;width:1px;background:var(--bd)}
ul.ev li:last-child::before{display:none}
.ev-dot{width:9px;height:9px;border-radius:50%;margin-top:7px;flex:none;background:var(--mut);position:relative;z-index:1}
.ev-dot.ok{background:var(--ok)}.ev-dot.warn{background:var(--warn)}.ev-dot.bad{background:var(--bad)}.ev-dot.sb{background:var(--warn);box-shadow:0 0 0 3px var(--warnbg)}
.ev-t{min-width:0;overflow-wrap:anywhere}.ev-h{display:flex;align-items:center;gap:6px;flex-wrap:wrap;font-weight:600}.ev-h .nm1{display:inline-flex;align-items:center;gap:6px;direction:ltr;unicode-bidi:isolate;font-weight:700;font-size:.84rem}.ev-s{color:var(--mut);font-size:.8rem}.ev-tm{unicode-bidi:isolate;color:var(--mut);font:11.5px ui-monospace,Consolas,monospace;display:block}
/* tables & config */
.toolbar{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:12px}
.search{flex:1;min-width:180px;display:flex;align-items:center;gap:8px;padding:0 12px;border:1px solid var(--bd);border-radius:12px;background:var(--row)}
.search input{flex:1;border:0;background:transparent;color:var(--fg);font:inherit;padding:8px 0;outline:0;min-width:0}
.seg{display:inline-flex;border:1px solid var(--bd);border-radius:12px;overflow:hidden}
.seg button{border:0;border-radius:0;padding:6px 14px;font-size:.85rem;background:transparent}
.seg button.on{background:var(--pri);color:var(--prifg)}
.badge{font-size:.75rem;font-weight:700;padding:1px 10px;border-radius:99px;background:var(--row);color:var(--mut)}
.scroll{overflow-x:auto}
td,th,.hint,.ln-m,.muted{overflow-wrap:anywhere}
table{width:100%;border-collapse:collapse;font-size:.9rem}
.tscroll{overflow-x:auto;-webkit-overflow-scrolling:touch;max-width:100%}
th,td{padding:9px 10px;text-align:start;border-bottom:1px solid var(--bd);white-space:nowrap;vertical-align:middle}
th{font-size:.76rem;color:var(--mut);font-weight:700}
tr:last-child td{border-bottom:0}
tr.r-active td{background:color-mix(in srgb,var(--ok) 8%,transparent)}
.pill{font-size:.74rem;font-weight:700;padding:1px 10px;border-radius:99px;display:inline-block}
.pill.active{background:var(--okbg);color:var(--ok)}.pill.standby{background:var(--warnbg);color:var(--warn)}.pill.mine{background:color-mix(in srgb,var(--pri) 14%,transparent);color:var(--pri)}
.nm{display:inline-flex;align-items:center;gap:8px;direction:ltr;unicode-bidi:isolate}
td.slow{color:var(--warn)}
.bar{display:inline-flex;align-items:center;gap:8px;direction:ltr;unicode-bidi:isolate}.bar i{display:block;height:6px;border-radius:3px;background:var(--dl);min-width:2px}.bar span{min-width:2.6em;text-align:end}
.empty{color:var(--mut);font-size:.9rem;padding:14px 4px;text-align:center}
textarea{width:100%;min-height:90px;background:var(--row);color:var(--fg);border:1px solid var(--bd);border-radius:6px;padding:10px;font:13px/1.5 ui-monospace,Consolas,monospace;direction:ltr;resize:vertical}
.row{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-top:10px}
ul.ml{list-style:none;padding:0;margin:10px 0 0}
ul.ml li{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:7px 0;border-bottom:1px solid var(--bd);direction:ltr;font:13px ui-monospace,Consolas,monospace}
/* settings */
.sgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(380px,100%),1fr));gap:14px;align-items:start}
.sgrid .card{margin:0}
.set{display:flex;justify-content:space-between;align-items:center;gap:14px;padding:12px 10px;border-radius:10px;transition:background .15s}
.set:hover{background:color-mix(in srgb,var(--pri) 5%,transparent)}
.set+.set{border-top:1px solid color-mix(in srgb,var(--bd) 60%,transparent)}
.set:last-child{border-bottom:0}
.lbl{display:flex;flex-direction:column;min-width:0;flex:1}
.set input[type=number],.set select{width:130px;padding:6px 10px;background:var(--row);color:var(--fg);border:1px solid var(--bd);border-radius:10px;font:inherit}
.sw{position:relative;flex:none;width:44px;height:25px;display:inline-block}
.sw input{position:absolute;inset:0;opacity:0;margin:0;cursor:pointer;z-index:1}
.sw i{position:absolute;inset:0;border-radius:99px;background:var(--bd);transition:background .15s}
.sw i::after{content:"";position:absolute;top:3px;inset-inline-start:3px;width:19px;height:19px;border-radius:50%;background:#fff;box-shadow:0 1px 3px rgba(0,0,0,.35);transition:inset-inline-start .15s}
.sw input:checked+i{background:var(--pri)}.sw input:checked+i::after{inset-inline-start:22px}
.sw input:focus-visible+i{outline:2px solid var(--pri);outline-offset:2px}
.savebar{position:sticky;bottom:14px;margin-top:16px;display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;padding:12px 16px;background:var(--card);border:1px solid color-mix(in srgb,var(--warn) 50%,var(--bd));border-radius:16px;box-shadow:0 10px 36px rgba(0,0,0,.28)}
.savebar b{color:var(--warn)}
/* log + tools */
#log{user-select:text;-webkit-user-select:text;cursor:text;height:calc(100vh - 210px);min-height:260px;overflow:auto;background:var(--row);border-radius:14px;padding:8px 4px;font-size:.85rem}
.ln{display:flex;gap:10px;padding:2px 12px;border-radius:6px}
.ln:hover{background:color-mix(in srgb,var(--mut) 12%,transparent)}
.ln .tm{direction:ltr;unicode-bidi:isolate;color:var(--mut);font:12px ui-monospace,Consolas,monospace;flex:none;padding-top:2px;user-select:text}
.ln .tx{min-width:0;overflow-wrap:anywhere;user-select:text;flex:1}
.ln[dir=rtl]{text-align:right}.ln[dir=ltr]{text-align:left}
.ln.ok .tx{color:var(--ok)}.ln.warn .tx{color:var(--warn)}.ln.bad .tx{color:var(--bad)}.ln.sb .tx{color:var(--warn)}.ln.dim .tx{color:var(--mut)}
#log.key .ln.dim{display:none}
.dgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:8px}.dgrid>div{background:var(--row);border-radius:12px;padding:8px 12px}.dgrid .k{color:var(--mut);font-size:.78rem}.dgrid .v{font-weight:600;word-break:break-word}.dgrid .v.num{display:block}
.seg{display:inline-flex;gap:2px;background:var(--row);border-radius:99px;padding:3px}.seg button{border:0;background:transparent;color:var(--mut);padding:3px 12px;border-radius:99px;cursor:pointer;font:inherit;font-size:.82rem}.seg button.on{background:var(--pri);color:#fff}
.hsum{display:flex;flex-wrap:wrap;gap:6px 18px;margin-top:10px;color:var(--mut);font-size:.84rem}.hsum b{color:var(--fg);font-weight:600}
.tgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:14px}
.tgrid .card{margin:0;display:flex;flex-direction:column;gap:10px}
.tgrid .card p{margin:0;color:var(--mut);font-size:.88rem;flex:1}
.tic{width:40px;height:40px;border-radius:12px;background:color-mix(in srgb,var(--pri) 14%,transparent);color:var(--pri);display:grid;place-items:center}
pre#toolOut{direction:ltr;text-align:left;font-size:12px;max-height:300px;overflow:auto;margin:14px 0 0;white-space:pre-wrap;background:var(--row);border-radius:12px;padding:12px}
#toast{position:fixed;inset-inline:0;bottom:22px;display:flex;justify-content:center;pointer-events:none;z-index:9}
#toast div{background:var(--fg);color:var(--bg);padding:9px 20px;border-radius:99px;font-size:.9rem;box-shadow:0 6px 24px rgba(0,0,0,.3);opacity:0;transform:translateY(8px);transition:opacity .2s,transform .2s;max-width:92vw}
#toast div.show{opacity:1;transform:none}
[hidden]{display:none!important}
/* موبایل: نوار پایین */
@media(max-width:860px){
 #shell{grid-template-columns:1fr}
 #side{position:fixed;inset:auto 0 0 0;height:auto;flex-direction:row;padding:6px 6px calc(6px + env(safe-area-inset-bottom));border-inline-end:0;border-top:1px solid var(--bd);z-index:5;gap:2px;justify-content:space-around}
 .brand,.side-foot{display:none}
 .nav-i{flex-direction:column;gap:2px;padding:6px 4px;font-size:.7rem;justify-content:center;align-items:center;flex:1;border-radius:10px;min-width:0;overflow:hidden}
 .nav-i>span{max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
 .nav-i .cnt{display:none}.nav-i .dotd{inset-inline-end:26%;top:8px;margin:0}#toast{bottom:86px}
 #main{padding:14px 12px 92px}
 .mtop{display:flex!important}#quitCard:not([hidden]){display:block}
 .hero{grid-template-columns:auto 1fr;gap:14px;padding:16px}.hero-act{grid-column:1/-1;flex-direction:row}.hero-act button{flex:1}
 .power{width:80px;height:80px}.power .i{width:32px;height:32px}.state{font-size:1.35rem}
 .kpis{grid-template-columns:1fr 1fr}.two{grid-template-columns:1fr}
 .path{flex-wrap:nowrap}.pnode{min-width:0;flex:1;padding:10px 8px}.pnode:not(.act){flex:none;min-width:48px;padding:10px}.pnode:not(.act) b,.pnode:not(.act) small{display:none}.plink{min-width:14px}
 .sgrid{grid-template-columns:1fr}.c-proto,.c-okfail{display:none}th,td{padding:8px 6px}.bar i{display:none}
 .nm>span:last-child{max-width:104px;overflow:hidden;text-overflow:ellipsis}.pill{padding:1px 7px;font-size:.7rem}
 .lane .ln-m{white-space:normal;overflow-wrap:anywhere}.kpi .v{white-space:normal}
 #main{overflow-x:clip}
 html,body{overflow-x:clip}
 #log{height:calc(100vh - 260px)}.savebar{bottom:76px}.savebar .row{width:100%}.savebar .row button{flex:1}
}
.quitcard-x{display:none}#quitCard{display:none}
.mtop{display:none;align-items:center;justify-content:space-between;margin-bottom:12px}
.mtop .brand{display:flex;padding:0}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
</style>
<body>
<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
<symbol id="i-power" viewBox="0 0 24 24"><path d="M12 3v9"/><path d="M6.4 6.6a8 8 0 1 0 11.2 0"/></symbol>
<symbol id="i-dash" viewBox="0 0 24 24"><rect x="3" y="3" width="7" height="9" rx="1.5"/><rect x="14" y="3" width="7" height="5" rx="1.5"/><rect x="14" y="12" width="7" height="9" rx="1.5"/><rect x="3" y="16" width="7" height="5" rx="1.5"/></symbol>
<symbol id="i-cfg" viewBox="0 0 24 24"><path d="m12 3 9 5-9 5-9-5z"/><path d="m3 12.500 9 5 9-5"/><path d="m3 17 9 5 9-5"/></symbol>
<symbol id="i-set" viewBox="0 0 24 24"><path d="M4 6h9M17 6h3M4 12h3M11 12h9M4 18h11M19 18h1"/><circle cx="15" cy="6" r="2"/><circle cx="9" cy="12" r="2"/><circle cx="17" cy="18" r="2"/></symbol>
<symbol id="i-log" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="16" rx="2.500"/><path d="m7 9 3 3-3 3M13 15h4"/></symbol>
<symbol id="i-tool" viewBox="0 0 24 24"><rect x="3" y="8" width="18" height="12" rx="2"/><path d="M9 8V6a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v2M3 14h18"/></symbol>
<symbol id="i-swap" viewBox="0 0 24 24"><path d="M7 7h12l-3-3M17 17H5l3 3"/></symbol>
<symbol id="i-refresh" viewBox="0 0 24 24"><path d="M20 11a8 8 0 1 0-2.300 5.700"/><path d="M20 4v7h-7"/></symbol>
<symbol id="i-monitor" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/></symbol>
<symbol id="i-globe" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/></symbol>
<symbol id="i-sun" viewBox="0 0 24 24"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.500 1.500M17.500 17.500 19 19M5 19l1.500-1.500M17.500 6.500 19 5"/></symbol>
<symbol id="i-moon" viewBox="0 0 24 24"><path d="M20 14.500A8 8 0 1 1 9.500 4a6.500 6.500 0 0 0 10.500 10.500z"/></symbol>
<symbol id="i-auto" viewBox="0 0 24 24"><circle cx="12" cy="12" r="8"/><path d="M12 4a8 8 0 0 1 0 16z" fill="currentColor"/></symbol>
<symbol id="i-lang" viewBox="0 0 24 24"><path d="M4 5h9M8.500 3v2M6 5c.5 4 3 7 6 8M12 5c-.5 4-3 7-6.500 8.500"/><path d="m13 20 4-9 4 9M14.500 17h5"/></symbol>
<symbol id="i-copy" viewBox="0 0 24 24"><rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/></symbol>
<symbol id="i-exit" viewBox="0 0 24 24"><path d="M9 4H5a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h4M16 8l4 4-4 4M20 12H9"/></symbol>
<symbol id="i-search" viewBox="0 0 24 24"><circle cx="11" cy="11" r="6.500"/><path d="m16 16 4 4"/></symbol>
<symbol id="i-stethoscope" viewBox="0 0 24 24"><path d="M5 3v6a4 4 0 0 0 8 0V3M9 13v2a5 5 0 0 0 10 0v-2"/><circle cx="19" cy="11" r="2"/></symbol>
<symbol id="i-down" viewBox="0 0 24 24"><path d="M12 4v13M6 12l6 6 6-6M5 21h14"/></symbol>
<symbol id="i-tor" viewBox="0 0 24 24"><path d="M12 2.5 4.5 6v6.2c0 5.2 3.2 8.3 7.5 9.8 4.3-1.5 7.5-4.6 7.5-9.8V6z"/><path d="M12 8v6M9.5 10.5c.9.8 1.6 1.8 2.5 3.5.9-1.7 1.6-2.7 2.5-3.5"/></symbol>
<symbol id="i-wifi" viewBox="0 0 24 24"><path d="M3 9.5a13.5 13.5 0 0 1 18 0M6 13a9 9 0 0 1 12 0M9 16.5a4.5 4.5 0 0 1 6 0"/><circle cx="12" cy="19.5" r="1" fill="currentColor"/></symbol>
<symbol id="i-shield" viewBox="0 0 24 24"><path d="M12 2.5 4.5 6v6.2c0 5.2 3.2 8.3 7.5 9.8 4.3-1.5 7.5-4.6 7.5-9.8V6z"/><path d="m8.5 11.5 2.5 2.5 4.5-5"/></symbol>
<symbol id="i-speed" viewBox="0 0 24 24"><path d="M4 16a8 8 0 1 1 16 0"/><path d="m12 15 4-5"/><circle cx="12" cy="16" r="1.3" fill="currentColor"/><path d="M5 20h14"/></symbol>
<symbol id="i-qr" viewBox="0 0 24 24"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><path d="M14 14h3v3h-3zM20.5 14v.01M14 20.5v.01M17.5 17.5v.01M20.5 17.5v.01M20.5 20.5v.01M17.5 20.5v.01"/></symbol>
<symbol id="i-clock" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 2"/></symbol>
<symbol id="i-tag" viewBox="0 0 24 24"><path d="M3 10.5V4a1 1 0 0 1 1-1h6.5L21 13.5 13.5 21z"/><circle cx="8" cy="8" r="1.3" fill="currentColor"/></symbol>
<symbol id="i-heart" viewBox="0 0 24 24"><path d="M12 20.5S3.5 15 3.5 8.8A4.6 4.6 0 0 1 12 6.4a4.6 4.6 0 0 1 8.5 2.4c0 6.2-8.5 11.7-8.5 11.7z"/></symbol>
<symbol id="i-pin" viewBox="0 0 24 24"><path d="M12 21s-6.5-5.4-6.5-10.5a6.5 6.5 0 0 1 13 0C18.5 15.6 12 21 12 21z"/><circle cx="12" cy="10.5" r="2"/></symbol>
<symbol id="i-help" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.6M12 17h.01"/></symbol>
<symbol id="i-check" viewBox="0 0 24 24"><path d="m5 12.5 4.5 4.5L19 7.5"/></symbol>
<symbol id="i-plug" viewBox="0 0 24 24"><path d="M9 3v5M15 3v5M6 8h12v3a6 6 0 0 1-12 0zM12 17v4"/></symbol>
<symbol id="i-play" viewBox="0 0 24 24"><path d="M7 5.5v13l11-6.5z"/></symbol>
<symbol id="i-stop" viewBox="0 0 24 24"><rect x="6" y="6" width="12" height="12" rx="2"/></symbol>
<symbol id="i-star" viewBox="0 0 24 24"><path d="m12 3 2.7 5.8 6.3.8-4.6 4.3 1.2 6.1L12 17l-5.6 3 1.2-6.1L3 9.6l6.3-.8z"/></symbol>
<symbol id="i-paste" viewBox="0 0 24 24"><path d="M9 4h6v3H9zM15 5h3a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2h3"/></symbol>
<symbol id="i-plus" viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></symbol>
<symbol id="i-trash" viewBox="0 0 24 24"><path d="M4 7h16M9 7V5a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2M6.5 7l1 13h9l1-13"/></symbol>
<symbol id="i-eye" viewBox="0 0 24 24"><path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="3"/></symbol>
<symbol id="i-share" viewBox="0 0 24 24"><circle cx="6" cy="12" r="2.5"/><circle cx="17.5" cy="5.5" r="2.5"/><circle cx="17.5" cy="18.5" r="2.5"/><path d="m8.3 10.8 7-4M8.3 13.2l7 4"/></symbol>
<symbol id="i-cloud" viewBox="0 0 24 24"><path d="M7 18a4.5 4.5 0 0 1-.4-9A6 6 0 0 1 18.2 10 4 4 0 0 1 17.5 18z"/></symbol>
<symbol id="i-download" viewBox="0 0 24 24"><path d="M12 3v11M7.5 9.5 12 14l4.5-4.5"/><path d="M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2"/></symbol>
<symbol id="i-alert" viewBox="0 0 24 24"><path d="M12 3 2 20h20z"/><path d="M12 10v4M12 17h.01"/></symbol>
<symbol id="i-box" viewBox="0 0 24 24"><path d="M21 8 12 3 3 8v8l9 5 9-5z"/><path d="M3 8l9 5 9-5M12 13v8"/></symbol>
</defs></svg>

<div id="shell">
<aside id="side" role="navigation" aria-label="SmartBypass">
  <div class="brand">
    <img class="logo" src="@@LOGO@@" alt="" aria-hidden="true" style="width:34px;height:34px;object-fit:contain;border-radius:8px">
    <div><b>SmartBypass</b><small id="ver" class="num"></small></div>
  </div>
  <button class="nav-i on" data-page="dash"><svg class="i"><use href="#i-dash"/></svg><span data-i18n="nav_dash"></span></button>
  <button class="nav-i" data-page="cfg"><svg class="i"><use href="#i-cfg"/></svg><span data-i18n="nav_cfg"></span><span id="navCnt" class="cnt"></span></button>
  <button class="nav-i gui-only" data-page="set" hidden><svg class="i"><use href="#i-set"/></svg><span data-i18n="nav_set"></span><i id="navDot" class="dotd" hidden></i></button>
  <button class="nav-i gui-only" data-page="stats" hidden><svg class="i"><use href="#i-speed"/></svg><span data-i18n="nav_stats"></span></button>
  <button class="nav-i" data-page="log"><svg class="i"><use href="#i-log"/></svg><span data-i18n="nav_log"></span></button>
  <button class="nav-i gui-only" data-page="tools" hidden><svg class="i"><use href="#i-tool"/></svg><span data-i18n="nav_tools"></span></button>
  <div class="side-foot">
    <div class="foot-row"><button id="themeBtn" class="ghost sm"><svg class="i"><use id="themeUse" href="#i-auto"/></svg></button><button id="langBtn" class="ghost sm"><svg class="i"><use href="#i-lang"/></svg><span id="langTxt"></span></button></div>
    <button id="quitBtn" class="danger sm gui-only" hidden><svg class="i"><use href="#i-exit"/></svg><span data-i18n="quit_short"></span></button>
  </div>
</aside>

<main id="main">
<div class="mtop"><div class="brand"><img class="logo" src="@@LOGO@@" alt="" aria-hidden="true" width="30" height="30" style="object-fit:contain"><b>SmartBypass</b></div>
  <div class="foot-row"><button id="themeBtn2" class="ghost sm"><svg class="i"><use id="themeUse2" href="#i-auto"/></svg></button><button id="langBtn2" class="ghost sm"><svg class="i"><use href="#i-lang"/></svg></button></div></div>

<!-- ============ داشبورد ============ -->
<section class="page on" id="p_dash">
  <div id="netBanner" class="banner" role="status" hidden><svg class="i"><use href="#i-alert"/></svg><div class="banner-t"><b data-i18n="net_title"></b><div class="small"><span id="netBody"></span> <span data-i18n="net_body"></span></div></div><button id="netCheck" class="sm" data-i18n="net_check"></button></div>
  <div class="card hero" id="hero">
    <div class="power-wrap"><button id="powerBtn" class="power" aria-label="connect"><svg class="i"><use href="#i-power"/></svg></button><div id="powerLbl" class="power-lbl"></div></div>
    <div>
      <div class="eyebrow">SMARTBYPASS <b id="ebVer">@@VER@@</b> — <span data-i18n="eb_live"></span></div>
      <div class="state-row"><span id="stateText" class="state" aria-live="polite"></span><span id="degChip" class="chip-s warn" hidden></span></div>
      <div id="msg" class="msg"></div><div id="msgAct" class="msg-act"></div>
      <div id="activeBox" class="active-line"></div>
    </div>
    <div class="hero-act">
      <button id="switchBtn"><svg class="i"><use href="#i-swap"/></svg><span data-i18n="switch"></span></button>
      <button id="rescanBtn"><svg class="i"><use href="#i-refresh"/></svg><span data-i18n="rescan"></span></button>
    </div>
  </div>

  <div class="card" id="obCard" style="margin-bottom:14px" hidden>
    <div class="card-h"><svg class="i h-ic" aria-hidden="true"><use href="#i-help"/></svg><h2 data-i18n="ob_t"></h2></div>
    <p class="small" style="margin:0 0 6px" data-i18n="ob_1"></p>
    <p class="small" style="margin:0 0 6px" data-i18n="ob_2"></p>
    <p class="small" style="margin:0 0 10px" data-i18n="ob_3"></p>
    <button id="obOk" class="primary"><svg class="i"><use href="#i-check"/></svg><span data-i18n="ob_got"></span></button>
  </div>

  <div class="card" id="doctorWeb" style="margin-bottom:14px">
    <div class="card-h"><svg class="i h-ic" aria-hidden="true"><use href="#i-stethoscope"/></svg><h2 data-i18n="dw_t"></h2><span class="hint" data-i18n="dw_hint"></span></div>
    <p class="muted small" style="margin:0 0 10px" data-i18n="dw_p"></p>
    <button id="dwBtn" class="primary"><svg class="i"><use href="#i-refresh"/></svg><span data-i18n="dw_btn"></span></button>
    <button id="dwCopy" class="ghost"><svg class="i"><use href="#i-copy"/></svg><span data-i18n="dw_copy"></span></button>
    <div id="dwOut" class="small" dir="auto" style="margin-top:10px;white-space:pre-wrap;font-family:var(--mono);line-height:1.7" hidden></div>
  </div>

  <div class="card" id="profilesCard" style="margin-bottom:14px">
    <div class="card-h"><svg class="i h-ic" aria-hidden="true"><use href="#i-cfg"/></svg><h2 data-i18n="prof_t"></h2><span class="hint" data-i18n="prof_hint"></span></div>
    <div class="prof-row">
      <button class="sm prof" data-prof="speed">⚡ <span data-i18n="prof_speed"></span></button>
      <button class="sm prof" data-prof="secure">🛡 <span data-i18n="prof_secure"></span></button>
      <button class="sm prof" data-prof="censored">🧅 <span data-i18n="prof_censored"></span></button>
      <button class="sm prof" data-prof="paranoid">🔒 <span data-i18n="prof_paranoid"></span></button>
    </div>
  </div>

  <div class="kpis">
    <div class="kpi"><div class="k" data-i18n="k_lat"></div><div id="k_lat" class="v num"><b>—</b><small></small></div><div id="k_lat_s" class="sub"></div><svg id="sp_lat" class="sp" viewBox="0 0 100 34" preserveAspectRatio="none"></svg></div>
    <div class="kpi"><div class="k" data-i18n="k_spd"></div><div id="k_spd" class="v num"><b>—</b><small></small></div><div id="k_spd_s" class="sub"></div><svg id="sp_spd" class="sp" viewBox="0 0 100 34" preserveAspectRatio="none"></svg></div>
    <div class="kpi"><div class="k" data-i18n="k_rate"></div><div id="k_rate" class="v num"><b>—</b><small></small></div><div id="k_rate_s" class="sub"></div><svg id="sp_rate" class="sp" viewBox="0 0 100 34" preserveAspectRatio="none"></svg></div>
    <div class="kpi"><div class="k" data-i18n="k_vol"></div><div id="k_vol" class="v num"><b>—</b><small></small></div><div id="k_vol_s" class="sub"></div><svg id="sp_vol" class="sp" viewBox="0 0 100 34" preserveAspectRatio="none"></svg></div>
  </div>

  <div class="card" id="routeCard">
    <div class="card-h"><svg class="i h-ic" aria-hidden="true"><use href="#i-share"/></svg><h2 data-i18n="route_title"></h2><span class="hint" data-i18n="route_hint"></span></div>
    <div class="path" id="path">
      <div class="pnode"><svg class="i"><use href="#i-monitor"/></svg><b data-i18n="you"></b><small id="pLocal"></small></div>
      <div class="plink" id="pl1"></div>
      <div class="pnode act" id="pAct"></div>
      <div class="plink" id="pl2"></div>
      <div class="pnode" id="pNet"><svg class="i"><use href="#i-globe"/></svg><b data-i18n="internet"></b><small id="pExit"></small></div>
    </div>
    <div class="lanes" id="lanes"></div>
    <div class="lane gui-only" id="torLane" hidden style="margin-top:10px;border-color:color-mix(in srgb,var(--pri) 40%,var(--bd));background:color-mix(in srgb,var(--pri) 6%,transparent)">
      <svg id="torRing" class="tring" viewBox="0 0 36 36" aria-hidden="true"><circle class="tring-bg" cx="18" cy="18" r="15.5"/><circle id="torRingFg" class="tring-fg" cx="18" cy="18" r="15.5" style="stroke-dashoffset:97.39"/><text id="torRingTx" x="18" y="21.2" text-anchor="middle">0%</text></svg>
      <div class="ln-body"><div class="ln-n"><span data-i18n="tor_t"></span> <span id="torLaneT" class="pill" hidden></span></div><div class="ln-m" id="torLaneM"></div><div id="torExtra" class="hint" hidden dir="ltr" style="text-align:right;font-family:var(--mono)"></div></div>
      <button id="torPower" class="ghost sm" style="margin-inline-start:auto" aria-label="tor">⏻</button>
      <div class="rdy" id="torDot" style="background:var(--mut)"></div>
    </div>
  </div>

  <div class="two">
    <div class="card">
      <div class="card-h"><svg class="i h-ic" aria-hidden="true"><use href="#i-speed"/></svg><h2 data-i18n="chart"></h2></div>
      <div class="chartwrap">
        <svg id="chart" viewBox="0 0 600 150" preserveAspectRatio="none" role="img"><g stroke="var(--bd)" stroke-width="1" vector-effect="non-scaling-stroke"><line x1="0" y1="37.500" x2="600" y2="37.500"/><line x1="0" y1="75" x2="600" y2="75"/><line x1="0" y1="112.500" x2="600" y2="112.500"/></g><g id="gData"></g></svg>
        <div id="chartEmpty" class="chartempty"></div><div id="cline" class="cline" hidden></div><div id="ctip" class="ctip" hidden></div>
      </div>
      <div class="legend"><span class="l1" id="lgLat"></span><span class="l2" id="lgDl"></span></div>
    </div>
    <div class="card">
      <div class="card-h"><svg class="i h-ic" aria-hidden="true"><use href="#i-clock"/></svg><h2 data-i18n="events"></h2><button class="ghost sm" data-page-go="log" data-i18n="all_log"></button></div>
      <ul class="ev" id="events"></ul>
      <div id="evEmpty" class="empty" hidden data-i18n="events_none"></div>
    </div>
  </div>
  <div class="card" id="detCard">
    <div class="card-h"><svg class="i h-ic" aria-hidden="true"><use href="#i-eye"/></svg><h2 data-i18n="details"></h2></div>
    <div id="dgrid" class="dgrid"></div>
  </div>
  <div class="card" id="histCard">
    <div class="card-h"><svg class="i h-ic" aria-hidden="true"><use href="#i-clock"/></svg><h2 data-i18n="hist_t"></h2><div class="seg" id="histSeg"><button data-r="1h">1h</button><button data-r="6h">6h</button><button data-r="24h" class="on">24h</button></div></div>
    <div class="chartwrap">
      <svg id="hchart" viewBox="0 0 600 150" preserveAspectRatio="none" role="img"><g stroke="var(--bd)" stroke-width="1" vector-effect="non-scaling-stroke"><line x1="0" y1="37.500" x2="600" y2="37.500"/><line x1="0" y1="75" x2="600" y2="75"/><line x1="0" y1="112.500" x2="600" y2="112.500"/></g><g id="hData"></g></svg>
      <div id="hEmpty" class="chartempty"></div>
    </div>
    <div class="legend"><span class="l1" id="hLgLat"></span><span class="l2" id="hLgSp"></span></div>
    <div id="hSum" class="hsum"></div>
  </div>
</section>

<!-- ============ کانفیگ‌ها ============ -->
<section class="page" id="p_cfg">
  <div class="ph"><h1 data-i18n="nav_cfg"></h1></div>
  <div class="card gui-only" hidden>
    <div class="card-h"><svg class="i h-ic" aria-hidden="true"><use href="#i-star"/></svg><h2 data-i18n="mine"></h2><span id="mineCount" class="badge" hidden></span></div>
    <p class="muted small" style="margin:0 0 10px" data-i18n="mine_help"></p>
    <textarea id="mineText" placeholder="vless://… / hysteria2://… / https://sub…"></textarea>
    <div class="row">
      <button id="mineAdd" class="primary" data-i18n="mine_add"></button>
      <button id="mineClear" class="danger" data-i18n="mine_clear"></button>
      <span id="mineMsg" class="muted small"></span>
    </div>
    <ul id="mineList" class="ml"></ul>
    <div id="subBox" hidden>
      <div class="card-h" style="margin-top:12px"><h2 data-i18n="sub_t"></h2><button id="subRefresh" class="ghost sm" data-i18n="sub_refresh"></button></div>
      <ul id="subList" class="ml"></ul>
    </div>
  </div>
  <div class="card">
    <div class="card-h"><svg class="i h-ic" aria-hidden="true"><use href="#i-cloud"/></svg><h2 data-i18n="nodes"></h2><span id="nodesCount" class="badge"></span></div>
    <div class="toolbar">
      <label class="search"><svg class="i"><use href="#i-search"/></svg><input id="q" type="search" autocomplete="off"></label>
      <div class="seg" id="cfSeg"><button data-f="all" data-i18n="cf_all"></button><button data-f="sb" data-i18n="cf_sb"></button><button data-f="mine" data-i18n="cf_mine"></button></div>
    </div>
    <div class="scroll"><table><thead id="nodesHead"></thead><tbody id="nodesBody"></tbody></table></div>
    <div id="nodesEmpty" class="empty" hidden data-i18n="nodes_empty"></div>
  </div>
</section>

<!-- ============ تنظیمات ============ -->
<section class="page" id="p_set">
  <div class="ph"><h1 data-i18n="nav_set"></h1></div>
  <div class="sgrid" id="setForm">
    <div class="card">
      <div class="card-h"><svg class="i h-ic" aria-hidden="true"><use href="#i-plug"/></svg><h2 data-i18n="g_conn"></h2></div>
      <label class="set"><span class="lbl"><span data-i18n="set_system_proxy"></span></span><span class="sw"><input type="checkbox" id="s_system_proxy"><i></i></span></label>
      <label class="set"><span class="lbl"><span data-i18n="set_autoconnect"></span></span><span class="sw"><input type="checkbox" id="s_autoconnect"><i></i></span></label>
      <label class="set"><span class="lbl"><span data-i18n="set_standby"></span></span><span class="sw"><input type="checkbox" id="s_standby"><i></i></span></label>
      <label class="set"><span class="lbl"><span data-i18n="set_autostart"></span><small class="hint" data-i18n="h_autostart"></small></span><span class="sw"><input type="checkbox" id="s_autostart"><i></i></span></label>
      <label class="set"><span class="lbl"><span data-i18n="set_notify"></span></span><span class="sw"><input type="checkbox" id="s_notify"><i></i></span></label>
      <label class="set"><span class="lbl"><span data-i18n="set_profile"></span><small class="hint" data-i18n="h_profile"></small></span>
        <select id="s_profile"><option value="balanced" data-i18n="pf_balanced"></option><option value="gaming" data-i18n="pf_gaming"></option><option value="download" data-i18n="pf_download"></option><option value="stable" data-i18n="pf_stable"></option></select></label>
      <label class="set"><span class="lbl"><span data-i18n="set_theme"></span><small class="hint" data-i18n="h_theme"></small></span>
        <select id="s_theme"><option value="auto" data-i18n="th_auto"></option><option value="light" data-i18n="th_light"></option><option value="dark" data-i18n="th_dark"></option></select></label>
      <label class="set"><span class="lbl"><span data-i18n="set_standby_count"></span><small class="hint" data-i18n="h_standby_count"></small></span><input type="number" min="1" max="4" id="s_standby_count"></label>
      <label class="set"><span class="lbl"><span data-i18n="set_http_port"></span></span><input type="number" min="1024" max="65535" id="s_http_port"></label>
      <label class="set"><span class="lbl"><span data-i18n="set_socks_port"></span></span><input type="number" min="1024" max="65535" id="s_socks_port"></label>
    </div>
    <div class="card">
      <div class="card-h"><svg class="i h-ic" aria-hidden="true"><use href="#i-share"/></svg><h2 data-i18n="g_route"></h2></div>
      <label class="set"><span class="lbl"><span data-i18n="set_direct_ir"></span></span><span class="sw"><input type="checkbox" id="s_direct_ir"><i></i></span></label>
      <label class="set"><span class="lbl"><span data-i18n="set_ks"></span><small class="hint" data-i18n="h_ks"></small></span><span class="sw"><input type="checkbox" id="s_kill_switch"><i></i></span></label>
      <label class="set"><span class="lbl"><span data-i18n="set_tun"></span><small class="hint" data-i18n="h_tun"></small></span><span class="sw"><input type="checkbox" id="s_tun"><i></i></span></label>
      <label class="set"><span class="lbl"><span data-i18n="set_block_ads"></span><small class="hint" data-i18n="h_block_ads"></small></span><span class="sw"><input type="checkbox" id="s_block_ads"><i></i></span></label>
      <label class="set"><span class="lbl"><span data-i18n="set_only_mine"></span><small class="hint" data-i18n="h_only_mine"></small></span><span class="sw"><input type="checkbox" id="s_only_mine"><i></i></span></label>
      <label class="set"><span class="lbl"><span data-i18n="set_min_speed"></span><small class="hint" data-i18n="h_min_speed"></small></span><input type="number" step="0.1" min="0.1" id="s_min_speed"></label>
      <label class="set"><span class="lbl"><span data-i18n="set_max_latency"></span></span><input type="number" step="100" min="200" id="s_max_latency"></label>
    </div>
    <div class="card">
      <div class="card-h"><svg class="i h-ic" aria-hidden="true"><use href="#i-tool"/></svg><h2 data-i18n="g_adv"></h2></div>
      <label class="set"><span class="lbl"><span data-i18n="set_singbox"></span></span><span class="sw"><input type="checkbox" id="s_singbox"><i></i></span></label>
      <label class="set"><span class="lbl"><span data-i18n="set_insecure_ok"></span><small class="hint" data-i18n="h_insecure_ok"></small></span><span class="sw"><input type="checkbox" id="s_insecure_ok"><i></i></span></label>
      <label class="set"><span class="lbl"><span data-i18n="set_fragment"></span><small class="hint" data-i18n="h_fragment"></small></span>
        <select id="s_fragment"><option value="auto">auto</option><option value="on">on</option><option value="off">off</option></select></label>
      <label class="set"><span class="lbl"><span data-i18n="set_fp"></span></span>
        <select id="s_fp"><option>chrome</option><option>firefox</option><option>safari</option><option>ios</option><option>android</option><option>edge</option><option>randomized</option><option>random</option><option>none</option></select></label>
    </div>
    <div class="card gui-only" hidden>
      <div class="card-h"><svg class="i h-ic" aria-hidden="true"><use href="#i-tor"/></svg><h2 data-i18n="tor_t"></h2></div>
      <label class="set"><span class="lbl"><span data-i18n="set_tor"></span><small class="hint" data-i18n="h_tor"></small></span><span class="sw"><input type="checkbox" id="s_tor"><i></i></span></label>
      <label class="set"><span class="lbl"><span data-i18n="set_tor_transport"></span><small class="hint" data-i18n="h_tor_transport"></small></span>
        <select id="s_tor_transport"><option value="auto">auto</option><option value="obfs4">obfs4</option><option value="snowflake">snowflake</option><option value="webtunnel">webtunnel</option></select></label>
      <div class="row"><span id="torState" class="muted small" style="flex:1"></span><button id="torRefresh" class="ghost sm" data-i18n="tor_refresh"></button></div>
      <div id="torExtra" class="hint" hidden dir="ltr" style="text-align:right;font-family:var(--mono);margin-top:6px"></div>
    </div>
    <div class="card">
      <div class="card-h"><svg class="i h-ic" aria-hidden="true"><use href="#i-download"/></svg><h2 data-i18n="upd_t"></h2></div>
      <p class="muted small" style="margin:0 0 8px" data-i18n="h_upd"></p>
      <div class="row"><span id="updState" class="muted small" style="flex:1"></span><button id="updBtn" class="ghost sm" data-i18n="upd_btn"></button></div>
    </div>
    <div class="card">
      <div class="card-h"><svg class="i h-ic" aria-hidden="true"><use href="#i-cloud"/></svg><h2 data-i18n="set_sources_t"></h2></div>
      <p class="muted small" style="margin:0 0 8px" data-i18n="set_sources"></p>
      <textarea id="s_extra_sources" placeholder="https://…"></textarea>
    </div>
    <div class="card wide">
      <div class="card-h"><svg class="i h-ic" aria-hidden="true"><use href="#i-shield"/></svg><h2 data-i18n="rules_t"></h2></div>
      <p class="muted small" style="margin:0 0 8px" data-i18n="rules_help"></p>
      <label class="rl"><span data-i18n="r_direct"></span><textarea id="s_r_direct" dir="ltr" placeholder="example.com"></textarea></label>
      <label class="rl"><span data-i18n="r_proxy"></span><textarea id="s_r_proxy" dir="ltr" placeholder="example.com"></textarea></label>
      <label class="rl"><span data-i18n="r_block"></span><textarea id="s_r_block" dir="ltr" placeholder="ads.example.com"></textarea></label>
      <label class="rl"><span data-i18n="r_app_proxy"></span><textarea id="s_r_app_proxy" dir="ltr" placeholder="telegram.exe"></textarea></label>
      <label class="rl"><span data-i18n="r_app_direct"></span><textarea id="s_r_app_direct" dir="ltr" placeholder="steam.exe"></textarea></label>
    </div>
  </div>
  <div class="sgrid">
    <div class="card">
      <div class="card-h"><svg class="i h-ic" aria-hidden="true"><use href="#i-wifi"/></svg><h2 data-i18n="lan_t"></h2></div>
      <p class="muted small" style="margin:0 0 8px" data-i18n="lan_help"></p>
      <label class="set"><span class="lbl"><span data-i18n="set_lan_share"></span></span><span class="sw"><input type="checkbox" id="s_lan_share"><i></i></span></label>
      <label class="set"><span class="lbl"><span data-i18n="set_lan_port"></span><small class="hint" data-i18n="h_lan_port"></small></span><input type="number" min="1024" max="65533" id="s_lan_port"></label>
      <label class="set"><span class="lbl"><span data-i18n="set_lan_pw"></span><small class="hint" data-i18n="h_lan_pw"></small></span><span class="row"><input type="text" id="s_lan_password" dir="ltr" autocomplete="off" spellcheck="false" maxlength="64"><button type="button" id="lanGen" class="ghost sm" data-i18n="lan_gen"></button></span></label>
      <div id="lanInfo" class="muted small" dir="ltr" style="margin-top:8px;white-space:pre-line" hidden></div>
      <div id="lanQRBox" class="card acc" hidden style="margin-top:10px;flex-direction:row;align-items:center;gap:12px;flex-wrap:wrap">
        <span style="font-size:26px" aria-hidden="true">📷</span>
        <span style="flex:1;min-width:150px"><b data-i18n="lan_qr_t"></b><br><small class="hint" data-i18n="lan_qr_h"></small></span>
        <button type="button" id="lanQR" class="pri sm" data-i18n="lan_qr"></button>
      </div>
    </div>
    <div class="card gui-only" hidden>
      <div class="card-h"><svg class="i h-ic" aria-hidden="true"><use href="#i-cloud"/></svg><h2 data-i18n="bk_t"></h2></div>
      <p class="muted small" style="margin:0 0 8px" data-i18n="bk_help"></p>
      <div class="row"><button id="bkExport" data-i18n="bk_export"></button><button id="bkImport" data-i18n="bk_import"></button><input type="file" id="bkFile" accept="application/json,.json" hidden><span id="bkMsg" class="muted small"></span></div>
    </div>
    <div class="card">
      <div class="card-h"><svg class="i h-ic" aria-hidden="true"><use href="#i-tag"/></svg><h2 data-i18n="sh_t"></h2></div>
      <p class="muted small" style="margin:0 0 8px" data-i18n="sh_help"></p>
      <div class="scroll"><table><thead><tr><th data-i18n="sh_src"></th><th data-i18n="sh_state"></th><th data-i18n="sh_n"></th><th data-i18n="sh_good"></th></tr></thead><tbody id="srcBody"></tbody></table></div>
      <div id="srcEmpty" class="empty" hidden data-i18n="sh_empty"></div>
    </div>
  </div>
  <div id="saveBar" class="savebar" hidden>
    <span><b data-i18n="dirty"></b> <span id="setMsg" class="muted small"></span></span>
    <span class="row" style="margin:0"><button id="revertBtn" class="ghost" data-i18n="revert"></button><button id="saveBtn" data-i18n="save"></button><button id="applyBtn" class="primary" data-i18n="apply"></button></span>
  </div>
</section>

<!-- ============ لاگ ============ -->
<section class="page" id="p_log">
  <div class="ph"><h1 data-i18n="nav_log"></h1>
    <div class="row" style="margin:0"><div class="seg" id="logSeg"><button data-f="all" data-i18n="f_all"></button><button data-f="key" data-i18n="f_key"></button></div><button id="copyLog" class="ghost"><svg class="i"><use href="#i-copy"/></svg><span data-i18n="copy_log"></span></button></div>
  </div>
  <div class="card" style="padding:10px"><div id="log" role="log"></div></div>
</section>

<!-- ============ آمار تفصیلی ============ -->
<section class="page" id="p_stats">
  <div class="ph"><h1 data-i18n="nav_stats"></h1></div>
  <div class="kpis" id="statCards"></div>
  <div class="card"><h2 data-i18n="stats_days"></h2><div id="statDays" class="stat-days"></div></div>
</section>

<!-- ============ ابزارها ============ -->
<section class="page" id="p_tools">
  <div class="ph"><h1 data-i18n="nav_tools"></h1></div>
  <div class="tgrid">
    <div class="card"><div class="tic"><svg class="i"><use href="#i-stethoscope"/></svg></div><h2 data-i18n="t_doctor"></h2><p data-i18n="td_doctor"></p><button data-tool="doctor" class="primary" data-i18n="run"></button></div>
    <div class="card"><div class="tic"><svg class="i"><use href="#i-stethoscope"/></svg></div><h2 data-i18n="t_leaktest"></h2><p data-i18n="td_leaktest"></p><button data-tool="leaktest" class="primary" data-i18n="run"></button></div>
    <div class="card"><div class="tic"><svg class="i"><use href="#i-down"/></svg></div><h2 data-i18n="t_update_xray"></h2><p data-i18n="td_update_xray"></p><button data-tool="update_xray" data-i18n="run"></button></div>
    <div class="card"><div class="tic"><svg class="i"><use href="#i-box"/></svg></div><h2 data-i18n="t_install_singbox"></h2><p data-i18n="td_install_singbox"></p><button data-tool="install_singbox" data-i18n="run"></button></div>
    <div class="card"><div class="tic"><svg class="i"><use href="#i-box"/></svg></div><h2 data-i18n="t_install_tor"></h2><p data-i18n="td_install_tor"></p><button data-tool="install_tor" data-i18n="run"></button></div>
  </div>
  <pre id="toolOut" hidden></pre>
  <div class="card" id="crashCard" style="margin-top:14px">
    <div class="card-h"><svg class="i h-ic" aria-hidden="true"><use href="#i-alert"/></svg><h2 data-i18n="errt"></h2></div>
    <pre id="crashOut" class="small" dir="ltr" style="white-space:pre-wrap;max-height:220px;overflow:auto" hidden></pre>
    <button id="crashCopy" class="ghost"><svg class="i"><use href="#i-copy"/></svg><span data-i18n="crash_copy"></span></button>
  </div>
  <div class="card gui-only" style="margin-top:14px" id="quitCard" hidden><button id="quitBtn2" class="danger"><svg class="i"><use href="#i-exit"/></svg><span data-i18n="quit"></span></button></div>
</section>
</main>
</div>
<div id="toast" aria-live="polite"><div></div></div>

<script>
const TR={
fa:{st_running:'متصل',st_starting:'در حال اتصال…',st_stopping:'در حال قطع…',st_stopped:'قطع',st_error:'خطا',degraded:'کیفیت کاهش‌یافته',
nav_dash:'داشبورد',nav_cfg:'کانفیگ‌ها',nav_set:'تنظیمات',nav_log:'لاگ',nav_tools:'ابزارها',nav_stats:'آمار',
stats_down:'کل دریافت',stats_lat:'میانگین تأخیر',stats_sp:'میانگین سرعت',stats_leak:'آخرین آزمون نشت',stats_days:'۷ روز گذشته',stats_empty:'هنوز داده‌ای نیست',
dw_copy:'کپی گزارش دکتر وب',dw_copied:'گزارش دکتر وب کپی شد',dw_none:'هنوز گزارشی نیست؛ اول «دکتر وب» را بزنید',
ob_t:'شروع سریع',ob_1:'۱) برنامه را با دسترسی ادمین اجرا کنید تا TUN و kill switch هم کار کنند.',ob_2:'۲) یک پروفایل انتخاب کنید (متعادل/بازی/دانلود/پایدار).',ob_3:'۳) دکمه‌ی بزرگ بالا را بزنید تا به یک کانفیگ وصل شوید. اگر اینترنت قطع شد، «دکتر وب» را بزنید.',ob_got:'فهمیدم',ob_show:'راهنمای شروع سریع',errt:'خطاهای اخیر',crash_none:'خطای ثبت‌شده‌ای نیست.',crash_copy:'کپی گزارش خطا',
dw_t:'دکتر وب',dw_hint:'تعمیر خودکار شبکه با یک کلیک',dw_p:'اگر اینترنت ویندوز قطع شده یا فایروال/DNS/پروکسی خراب شده، این دکمه همه‌چیز را به حالت اولیه برمی‌گرداند و اینترنت را دوباره وصل می‌کند.',dw_btn:'دکتر وب — تعمیر و اتصال مجدد',dw_running:'در حال تعمیر…',dw_done:'دکتر وب تمام شد',dw_err:'خطا در دکتر وب',
prof_t:'پروفایل‌های آماده',prof_hint:'یک کلیک: تنظیمات ترافیک، Tor و امنیت را هم‌زمان می‌گذارد',prof_speed:'حداکثر سرعت',prof_secure:'حداکثر امنیت',prof_censored:'شبکه‌ی فیلترشده',prof_paranoid:'پارانویا (بدون نشت)',prof_applied:'پروفایل اعمال شد',
net_title:'ارتباط شبکه مختل است (قطعی یا لیست‌سفید؟)',net_kept:'کانفیگ سالم حفظ شد و دور ریخته نمی‌شود.',net_next:'بررسی بعدی تا',net_body:'به‌جای اسکنِ بی‌فایده، برنامه هر چند دقیقه شبکه را می‌سنجد و خودش دوباره وصل می‌شود.',net_check:'بررسی الان',power_on:'اتصال فوری',power_off:'قطع اتصال',power_cancel:'لغو اتصال',finding:'در حال یافتن کانفیگ سالم…',open_tools:'باز کردن ابزارها',apply_now:'اعمال و اتصال دوباره',standby_none:'هنوز آماده‌باشی پیدا نشد؛ «اسکن مجدد» را بزنید.',ago:'پیش',now:'اکنون',switch:'سوئیچ دستی',rescan:'اسکن مجدد',
t_switch:'درخواست سوئیچ ارسال شد',use_btn:'فعال کن',test_btn:'تست',copy_btn:'کپی',copy_tip:'کپی لینک کانفیگ',t_testing:'در حال تست…',t_test_ok:'سالم:',t_copied:'لینک کانفیگ کپی شد',t_copy_fail:'کپی نشد؛ دوباره امتحان کنید',c_act:'عملیات',t_using:'در حال فعال‌سازی…',t_used:'کانفیگ فعال شد (سنجاق شد)',pin_tip:'سنجاق‌شده: تا وقتی سالم است ارتقای خودکار جایش را نمی‌گیرد',e_not_running:'ابتدا وصل شوید',e_not_found:'این کانفیگ دیگر در انبار نیست',e_busy:'یک انتخاب دیگر در حال انجام است',e_failed:'این کانفیگ جواب نداد؛ روی کانفیگ قبلی ماندم',e_not_found_page:'چیزی پیدا نشد',e_bad_json:'درخواست نامعتبر بود',e_bad_profile:'پروفایل نامعتبر',e_lan_off:'اشتراک LAN خاموش است',t_rescan:'اسکن مجدد شروع شد',t_conn:'در حال اتصال…',t_disc:'در حال قطع…',
k_lat:'تأخیر',k_spd:'سرعت',k_rate:'ترافیک لحظه‌ای',k_vol:'حجم این اجرا',real:'واقعی',conns_n:'اتصال فعال',sw_n:'سوئیچ',
route_title:'مسیر ترافیک',route_hint:'اگر کانفیگ فعال قطع شود، به این ترتیب جایگزین می‌شود',you:'شما',internet:'اینترنت',
standby_wait:'در حال آماده‌سازی آماده‌باش‌ها…',standby_off:'آماده‌باش خاموش است (در تنظیمات روشن کنید)',ready:'آماده',
chart:'روند تأخیر و سرعت',chart_wait:'در حال جمع‌آوری داده…',chart_off:'برای دیدن روند، متصل شوید.',lg_lat:'تأخیر',lg_down:'دانلود',max:'حداکثر',
events:'رویدادهای اخیر',events_none:'هنوز رویدادی نیست.',ev_active:'سوئیچ به',ev_conn:'متصل شد به',ev_standby:'آماده‌باش جدید',all_log:'همه‌ی لاگ',
details:'جزئیات',m_exit:'خروجی',m_sw:'سوئیچ‌ها / آخرین دلیل',m_pool:'انبار (تأییدشده) / دورریخته',m_ports:'پورت‌ها (HTTP / SOCKS)',m_conns:'اتصال‌ها / توقف / تکرارشده',m_ir:'سایت‌های ایرانی',m_wins:'راهبردهای موفق این شبکه',
ir_geo:'مستقیم (geosite + geoip)',ir_list:'مستقیم (.ir + فهرست)',ir_off:'از فیلترشکن',
nodes:'رکوردهای انبار',nodes_empty:'رکوردی با این فیلتر پیدا نشد.',cf_all:'همه',cf_sb:'فعال و آماده‌باش',cf_mine:'شخصی',search_ph:'جستجوی نام، کشور یا پروتکل…',
role_active:'فعال',role_standby:'آماده‌باش',role_mine:'شخصی',c_role:'نقش',c_name:'نام',c_proto:'پروتکل',c_ms:'ms',c_mbps:'Mbps',c_okfail:'موفق/ناموفق',
dirty:'تغییر ذخیره‌نشده',revert:'انصراف',save:'ذخیره',apply:'ذخیره و اعمال (اتصال دوباره)',saved:'ذخیره شد',restart_needed:'برای اعمال تنظیمات، دوباره وصل شوید.',
g_conn:'اتصال',g_route:'مسیریابی و کیفیت',g_adv:'پیشرفته',
set_system_proxy:'پروکسی سیستم',set_ks:'Kill switch (قطع اینترنت هنگام افتادن فیلترشکن)',h_ks:'فقط ویندوز و با دسترسی ادمین. اگر برنامه ناگهانی بسته شود اینترنت تا اجرای دوباره‌ی برنامه (یا فرمان اضطراری --killswitch-off) قطع می‌ماند.',set_tun:'حالت TUN (کل سیستم)',h_tun:'نیاز به اجرا با دسترسی ادمین و sing-box نسخه‌ی ۱٫۱۱+؛ با اتصال مجدد اعمال می‌شود',set_block_ads:'مسدودسازی تبلیغات و ردیاب‌ها',h_block_ads:'نیاز به فایل geosite؛ با اتصال مجدد اعمال می‌شود',set_direct_ir:'سایت‌های ایرانی مستقیم',set_standby:'کانفیگ آماده‌باش',set_autoconnect:'اتصال خودکار هنگام باز شدن',
set_only_mine:'فقط کانفیگ‌های شخصی',set_singbox:'Hysteria2/TUIC (sing-box)',set_insecure_ok:'پذیرش گواهی بدون اعتبارسنجی',set_fragment:'فرگمنت',set_fp:'اثر انگشت TLS',
set_standby_count:'تعداد آماده‌باش (۱ تا ۴)',set_min_speed:'حداقل سرعت (Mbps)',set_max_latency:'حداکثر تأخیر (ms)',set_http_port:'پورت HTTP',set_socks_port:'پورت SOCKS',
h_standby_count:'هر کدام یک Xray جداگانه است؛ بیشتر = آماده‌تر، ولی حافظه‌ی بیشتر.',h_only_mine:'اگر کانفیگ شخصی ندارید روشن نکنید.',h_min_speed:'کانفیگ‌های کندتر از این پذیرفته نمی‌شوند.',h_insecure_ok:'ناامن‌تر است؛ فقط اگر می‌دانید لازم است.',h_fragment:'auto: فقط برای کانفیگ‌هایی که بدونش کار نمی‌کنند.',
lan_t:'اشتراک در شبکه‌ی محلی (LAN)',lan_help:'گوشی یا کامپیوتر دیگر در همین Wi-Fi می‌تواند از این فیلترشکن استفاده کند. فقط با رمز و فقط از آدرس‌های شبکه‌ی خصوصی. روی گوشی: پروکسی دستی با آدرس و پورت زیر، نام کاربری و رمز. با اتصال مجدد اعمال می‌شود.',
set_lan_share:'روشن کردن اشتراک LAN',set_lan_port:'پورت HTTP اشتراک',h_lan_port:'پورت SOCKS برابر پورت بعدی است',set_lan_pw:'رمز',h_lan_pw:'۸ تا ۶۴ نویسه؛ خالی = ساخت خودکار',lan_gen:'ساخت رمز',
lan_failed:'اشتراک LAN روشن نشد (پورت مشغول است؟ لاگ را ببینید)',lan_ip:'آی‌پی این کامپیوتر',lan_user:'نام کاربری',lan_clients:'دستگاه‌های فعال (۵ دقیقه‌ی اخیر)',lan_qr:'نمایش QR',lan_qr_t:'اتصال دستگاه دیگر با QR',lan_qr_h:'گوشی دیگر را روی همین WiFi بگذارید و این کد را اسکن کنید',
set_autostart:'اجرا با روشن شدن ویندوز',h_autostart:'با دسترسی ادمین (Task Scheduler) تا TUN و kill switch هم کار کنند؛ بدون ادمین فقط پروکسی معمولی.',set_notify:'اعلان‌های سیستم (قطع/وصل/تعویض)',
set_profile:'پروفایل کاربرد',h_profile:'روی انتخاب خودکارِ بهترین کانفیگ اثر می‌گذارد',pf_balanced:'متعادل',pf_gaming:'بازی (تأخیر کم)',pf_download:'دانلود (سرعت بالا)',pf_stable:'پایدار (کمترین قطعی)',
rules_t:'قوانین دلخواه',rules_help:'هر خط یک مورد. دامنه‌ها زیردامنه‌ها را هم شامل می‌شوند. قوانین «برنامه» فقط در حالت TUN کار می‌کنند و نام فایل برنامه را می‌خواهند (مثل chrome.exe). با اتصال مجدد اعمال می‌شود.',
r_direct:'دامنه‌ها: همیشه مستقیم',r_proxy:'دامنه‌ها: همیشه از فیلترشکن',r_block:'دامنه‌ها: مسدود',r_app_proxy:'برنامه‌ها: همیشه از فیلترشکن (TUN)',r_app_direct:'برنامه‌ها: همیشه مستقیم (TUN)',
bk_t:'پشتیبان‌گیری',bk_help:'تنظیمات و کانفیگ‌های شخصی را در یک فایل ذخیره یا از فایل بازیابی کن (برای نصب روی سیستم دیگر).',bk_export:'ذخیره‌ی پشتیبان',bk_import:'بازیابی از فایل',bk_done:'فایل ذخیره شد',bk_bad:'فایل خوانده نشد',bk_ok:'بازیابی شد',bk_mine:'کانفیگ شخصی اضافه شد',
sh_t:'سلامت سورس‌ها',sh_help:'سورس‌های خراب یا کم‌بازده خودکار موقتاً کنار گذاشته و بعداً دوباره امتحان می‌شوند.',sh_src:'سورس',sh_state:'وضعیت',sh_n:'کانفیگ',sh_good:'سالم/تست‌شده',sh_empty:'هنوز اسکنی انجام نشده',
ss_ok:'سالم',ss_new:'—',ss_fail:'دریافت نشد',ss_skip:'کنار (خراب)',ss_weak:'کنار (کم‌بازده)',
sub_t:'ساب‌های شخصی (هر ۳۰ دقیقه تازه می‌شوند)',sub_refresh:'تازه‌سازی الان',sub_cfgs:'کانفیگ',sub_fail:'دریافت نشد',sub_min:'دقیقه پیش',sub_started:'تازه‌سازی شروع شد',
set_sources_t:'سورس‌های اضافه',set_sources:'هر خط یک آدرس http/https:',
mine:'کانفیگ‌های شخصی',mine_help:'سرور یا ساب خودتان را اینجا اضافه کنید؛ اولویت دارند، هرگز دورریخته نمی‌شوند و فقط روی همین سیستم ذخیره می‌شوند. لینک‌ها پس از افزودن نمایش داده نمی‌شوند (فقط نسخه‌ی پوشانده).',
mine_add:'افزودن',mine_clear:'حذف همه',mine_added:'اضافه شد',mine_invalid:'نامعتبر',remove:'حذف',
t_doctor:'بررسی سلامت (doctor)',t_leaktest:'تست نشت IP و DNS',td_leaktest:'بررسی می‌کند IP واقعی، IPv6 و DNS شما از مسیر فیلترشکن نشت نمی‌کند (برای نتیجه‌ی کامل به یک کانفیگ وصل باشید).',hist_t:'تاریخچه‌ی تأخیر و سرعت',hist_empty:'هنوز داده‌ی کافی نیست؛ برنامه هر ۳۰ ثانیه یک نمونه ثبت می‌کند و تا ۲۴ ساعت نگه می‌دارد.',hs_up:'اتصال',hs_spd:'سرعت',hs_lat:'تأخیر میانگین',hs_sp:'سرعت میانگین',hs_best:'بهترین ساعت',hs_worst:'ضعیف‌ترین ساعت',t_update_xray:'به‌روزرسانی Xray',t_install_singbox:'نصب sing-box',run:'اجرا',tool_running:'در حال اجرا…',
td_doctor:'وضعیت شبکه، پورت‌ها، سورس‌ها و فایل‌ها را بررسی می‌کند و گزارشی بدون اطلاعات محرمانه می‌سازد.',tor_t:'شبکه‌ی Tor',tor_method:'نحوه‌ی اتصال',set_tor:'اتصال به شبکه‌ی Tor',h_tor:'مستقل از v2ray؛ با پل‌های خودکار obfs4 / snowflake / webtunnel وصل می‌شود و هر ۶ ساعت پل‌ها را تازه می‌کند',set_tor_transport:'ترنسپورت پل',h_tor_transport:'auto بهترین گزینه را خودش برمی‌گزیند',upd_t:'بروزرسانی برنامه',h_upd:'اگر نشانی مانیفست ذخیره شده باشد، نسخه‌ی جدید با بررسی SHA-256 دانلود و جایگزین می‌شود؛ یک بار اجرای مجدد لازم است.',upd_btn:'بررسی و بروزرسانی',upd_checking:'در حال بررسی…',upd_updated:'به نسخه‌ی {v} بروزرسانی شد؛ یک بار دیگر اجرا کنید',upd_uptodate:'همین حالا جدیدترین نسخه است',upd_fail:'بروزرسانی انجام نشد ({s})',tor_refresh:'دریافت پل تازه',tor_refreshing:'درخواست پل تازه ثبت شد',tor_state:'وضعیت',tor_off:'خاموش',tor_starting:'در حال اتصال',tor_running:'وصل',tor_failed:'خطا',tor_boot:'بوت‌استرپ',tor_via:'ترنسپورت',tor_refresh_in:'تازه‌سازی پل تا',tor_bridges:'پل فعال',tor_relay:'گزارش رله',tor_age:'عمر اتصال',tor_disc:'کنارگذاشته',tor_retry:'تلاش مجدد',tor_src:'منبع پل',eb_live:'وضعیت زنده',tor_not_installed:'Tor نصب نیست (بخش ابزارها)',td_update_xray:'آخرین نسخه‌ی Xray را دانلود و با checksum بررسی می‌کند.',td_install_singbox:'برای کانفیگ‌های Hysteria2 و TUIC لازم است.',t_install_tor:'نصب Tor و ترنسپورت‌ها',td_install_tor:'Tor Expert Bundle رسمی + ترنسپورت‌های obfs4 و snowflake و webtunnel را در ~/.smartbypass/tor نصب می‌کند؛ برای استفاده با --tor یا --tor-only.',
log:'لاگ',f_all:'همه',f_key:'مهم',copy_log:'کپی لاگ',copied:'لاگ کپی شد (لینک‌ها پوشانده شد)',copy_fail:'کپی نشد',
quit:'خروج کامل از برنامه',quit_short:'خروج',quit_confirm:'برنامه کاملاً بسته شود؟ (اتصال قطع می‌شود)',closed:'برنامه بسته شد. می‌توانید این پنجره را ببندید.',offline:'ارتباط با برنامه قطع شده است',err_generic:'خطای داخلی برنامه؛ لاگ را ببینید.',
th_auto:'تم: خودکار',th_light:'تم: روشن',th_dark:'تم: تیره',set_theme:'تم ظاهری',h_theme:'خودکار = هماهنگ با ویندوز; همان تم در اجرای بعدی هم می‌ماند.'},
en:{st_running:'Connected',st_starting:'Connecting…',st_stopping:'Disconnecting…',st_stopped:'Disconnected',st_error:'Error',degraded:'degraded quality',
nav_dash:'Dashboard',nav_cfg:'Configs',nav_set:'Settings',nav_log:'Log',nav_tools:'Tools',nav_stats:'Stats',
stats_down:'Total download',stats_lat:'Avg latency',stats_sp:'Avg speed',stats_leak:'Last leak test',stats_days:'Last 7 days',stats_empty:'No data yet',
dw_copy:'Copy Web Doctor report',dw_copied:'Web Doctor report copied',dw_none:'No report yet; press Web Doctor first',
ob_t:'Quick start',ob_1:'1) Run the app as administrator so TUN and the kill switch work.',ob_2:'2) Pick a profile (balanced/gaming/download/stable).',ob_3:'3) Press the big button to connect. If your internet dies, press Web Doctor.',ob_got:'Got it',ob_show:'Quick start guide',errt:'Recent errors',crash_none:'No errors recorded.',crash_copy:'Copy error report',
dw_t:'Web Doctor',dw_hint:'One-click network repair',dw_p:'If Windows lost its internet or the firewall/DNS/proxy got messed up, this button resets everything to a clean state and restores normal internet.',dw_btn:'Web Doctor — repair & reconnect',dw_running:'Repairing…',dw_done:'Web Doctor finished',dw_err:'Web Doctor error',
prof_t:'Quick profiles',prof_hint:'One click: sets traffic, Tor and security settings together',prof_speed:'Max speed',prof_secure:'Max security',prof_censored:'Censored network',prof_paranoid:'Paranoid (no leaks)',prof_applied:'Profile applied',
net_title:'Network is down (outage or whitelist mode?)',net_kept:'working configs kept (not discarded).',net_next:'Next check in',net_body:'Instead of useless scans, the app probes the network every few minutes and reconnects by itself.',net_check:'Check now',power_on:'Connect',power_off:'Disconnect',power_cancel:'Cancel',finding:'Looking for a working config…',open_tools:'Open tools',apply_now:'Apply & reconnect',standby_none:'No standby found yet; press Rescan.',ago:'ago',now:'now',switch:'Switch now',rescan:'Rescan',
t_switch:'Switch requested',use_btn:'Use',test_btn:'Test',copy_btn:'Copy',copy_tip:'Copy config link',t_testing:'Testing…',t_test_ok:'Healthy:',t_copied:'Config link copied',t_copy_fail:'Copy failed; try again',c_act:'Action',t_using:'Activating…',t_used:'Config activated (pinned)',pin_tip:'Pinned: auto-upgrade will not replace it while it stays healthy',e_not_running:'Connect first',e_not_found:'This config is no longer in the pool',e_busy:'Another selection is in progress',e_failed:'This config did not respond; kept the previous one',e_not_found_page:'Not found',e_bad_json:'Bad request',e_bad_profile:'Invalid profile',e_lan_off:'LAN sharing is off',t_rescan:'Rescan started',t_conn:'Connecting…',t_disc:'Disconnecting…',
k_lat:'Latency',k_spd:'Speed',k_rate:'Live traffic',k_vol:'This run',real:'real',conns_n:'active conns',sw_n:'switches',
route_title:'Traffic route',route_hint:'If the active config drops, these take over in this order',you:'You',internet:'Internet',
standby_wait:'Preparing standbys…',standby_off:'Standby is off (enable in Settings)',ready:'ready',
chart:'Latency & speed',chart_wait:'Collecting data…',chart_off:'Connect to see the trend.',lg_lat:'Latency',lg_down:'Download',max:'max',
events:'Recent events',events_none:'No events yet.',ev_active:'Switched to',ev_conn:'Connected to',ev_standby:'New standby',all_log:'Full log',
details:'Details',m_exit:'Exit',m_sw:'Switches / last reason',m_pool:'Stored (verified) / discarded',m_ports:'Ports (HTTP / SOCKS)',m_conns:'Conns / stalls / hedged',m_ir:'Iranian sites',m_wins:'Winning strategies here',
ir_geo:'direct (geosite + geoip)',ir_list:'direct (.ir + list)',ir_off:'via the bypass',
nodes:'Stored records',nodes_empty:'No records match this filter.',cf_all:'All',cf_sb:'Active & standby',cf_mine:'Personal',search_ph:'Search name, country or protocol…',
role_active:'active',role_standby:'standby',role_mine:'personal',c_role:'Role',c_name:'Name',c_proto:'Protocol',c_ms:'ms',c_mbps:'Mbps',c_okfail:'ok/fail',
dirty:'Unsaved changes',revert:'Discard',save:'Save',apply:'Save & apply (reconnect)',saved:'Saved',restart_needed:'Reconnect to apply the new settings.',
g_conn:'Connection',g_route:'Routing & quality',g_adv:'Advanced',
set_system_proxy:'System proxy',set_ks:'Kill switch (cut internet if the tunnel drops)',h_ks:'Windows + administrator only. If the app crashes the internet stays blocked until you start it again (or run --killswitch-off).',set_tun:'TUN mode (whole system)',h_tun:'Needs administrator/root and sing-box 1.11+; applies on reconnect',set_block_ads:'Block ads & trackers',h_block_ads:'Needs the geosite file; applies on reconnect',set_direct_ir:'Iranian sites direct',set_standby:'Standby configs',set_autoconnect:'Auto-connect on start',
set_only_mine:'Personal configs only',set_singbox:'Hysteria2/TUIC (sing-box)',set_insecure_ok:'Accept unverified certificates',set_fragment:'Fragment',set_fp:'TLS fingerprint',
set_standby_count:'Standby count (1-4)',set_min_speed:'Min speed (Mbps)',set_max_latency:'Max latency (ms)',set_http_port:'HTTP port',set_socks_port:'SOCKS port',
h_standby_count:'Each one is a separate Xray; more = readier, but more memory.',h_only_mine:'Do not enable if you have no personal config.',h_min_speed:'Slower configs are not accepted.',h_insecure_ok:'Less safe; only if you know you need it.',h_fragment:'auto: only for configs that fail without it.',
lan_t:'LAN sharing',lan_help:'Let a phone or another computer on this Wi-Fi use this tunnel. Password-protected and limited to private-network addresses. On the phone: manual proxy with the address, port, username and password below. Applies on reconnect.',
set_lan_share:'Enable LAN sharing',set_lan_port:'Sharing HTTP port',h_lan_port:'SOCKS port is the next one',set_lan_pw:'Password',h_lan_pw:'8-64 characters; empty = auto-generate',lan_gen:'Generate',
lan_failed:'LAN sharing failed to start (port busy? see the log)',lan_ip:'this PC\'s IP',lan_user:'Username',lan_clients:'Active devices (last 5 min)',lan_qr:'Show QR',lan_qr_t:'Connect another device with QR',lan_qr_h:'Put the other phone on the same WiFi and scan this code',
set_autostart:'Start with Windows',h_autostart:'Runs elevated via Task Scheduler so TUN and kill switch work; without admin it falls back to the plain proxy.',set_notify:'System notifications (connect/drop/switch)',
set_profile:'Usage profile',h_profile:'Changes how the best config is chosen',pf_balanced:'Balanced',pf_gaming:'Gaming (low latency)',pf_download:'Download (high speed)',pf_stable:'Stable (fewest drops)',
rules_t:'Custom rules',rules_help:'One entry per line. Domains include subdomains. App rules work only in TUN mode and need the executable name (e.g. chrome.exe). Applies on reconnect.',
r_direct:'Domains: always direct',r_proxy:'Domains: always via the tunnel',r_block:'Domains: block',r_app_proxy:'Apps: always via the tunnel (TUN)',r_app_direct:'Apps: always direct (TUN)',
bk_t:'Backup',bk_help:'Save settings and personal configs to a file, or restore them from one (to move to another PC).',bk_export:'Export backup',bk_import:'Restore from file',bk_done:'File saved',bk_bad:'Could not read file',bk_ok:'Restored',bk_mine:'personal configs added',
sh_t:'Source health',sh_help:'Broken or low-yield sources are skipped for a while and retried later.',sh_src:'Source',sh_state:'State',sh_n:'Configs',sh_good:'Good/tested',sh_empty:'No scan yet',
ss_ok:'OK',ss_new:'—',ss_fail:'Fetch failed',ss_skip:'Skipped (broken)',ss_weak:'Skipped (low yield)',
sub_t:'Personal subscriptions (refreshed every 30 min)',sub_refresh:'Refresh now',sub_cfgs:'configs',sub_fail:'fetch failed',sub_min:'min ago',sub_started:'Refresh started',
set_sources_t:'Extra sources',set_sources:'One http/https URL per line:',
mine:'Personal configs',mine_help:'Add your own server or subscription; they get priority, are never discarded, and are stored only on this machine. Links are not shown after adding (masked view only).',
mine_add:'Add',mine_clear:'Remove all',mine_added:'added',mine_invalid:'invalid',remove:'Remove',
t_doctor:'Health check (doctor)',t_leaktest:'IP & DNS leak test',td_leaktest:'Checks that your real IP, IPv6 and DNS do not leak around the tunnel (connect to a config for the full result).',hist_t:'Latency & speed history',hist_empty:'Not enough data yet; a sample is stored every 30 s and kept for 24 h.',hs_up:'Uptime',hs_spd:'Speed',hs_lat:'Avg latency',hs_sp:'Avg speed',hs_best:'Best hour',hs_worst:'Weakest hour',t_update_xray:'Update Xray',t_install_singbox:'Install sing-box',run:'Run',tool_running:'running…',
td_doctor:'Checks network, ports, sources and files, and writes a report with no secrets.',tor_t:'Tor network',tor_method:'Connection method',set_tor:'Connect to the Tor network',h_tor:'Independent of v2ray; connects via automatic obfs4 / snowflake / webtunnel bridges and refreshes them every 6 hours',set_tor_transport:'Bridge transport',h_tor_transport:'auto picks the best option itself',upd_t:'App update',h_upd:'If a manifest URL is saved, a new version is downloaded with SHA-256 verification and swapped in; one restart applies it.',upd_btn:'Check & update',upd_checking:'Checking…',upd_updated:'Updated to {v}; restart to apply',upd_uptodate:'Already the latest version',upd_fail:'Update failed ({s})',tor_refresh:'Fetch fresh bridges',tor_refreshing:'Fresh-bridge request queued',tor_state:'State',tor_off:'Off',tor_starting:'Connecting',tor_running:'Connected',tor_failed:'Failed',tor_boot:'Bootstrap',tor_via:'Transport',tor_refresh_in:'Bridge refresh in',tor_bridges:'Active bridges',tor_relay:'Relay report',tor_age:'Uptime',tor_disc:'discarded',tor_retry:'retries',tor_src:'Bridge source',eb_live:'LIVE',tor_not_installed:'Tor not installed (see Tools)',td_update_xray:'Downloads the latest Xray and verifies its checksum.',td_install_singbox:'Needed for Hysteria2 and TUIC configs.',t_install_tor:'Install Tor & transports',td_install_tor:'Installs the official Tor Expert Bundle plus the obfs4, snowflake and webtunnel transports into ~/.smartbypass/tor; use with --tor or --tor-only.',
log:'Log',f_all:'All',f_key:'Key',copy_log:'Copy log',copied:'Log copied (links masked)',copy_fail:'Copy failed',
quit:'Quit completely',quit_short:'Quit',quit_confirm:'Quit the program completely? (the connection will be closed)',closed:'The program has quit. You can close this window.',offline:'Lost connection to the program',err_generic:'Internal error; see the log.',
th_auto:'Theme: auto',th_light:'Theme: light',th_dark:'Theme: dark',set_theme:'Appearance',h_theme:'Auto follows Windows; the choice is remembered next time.'}
};
let lang='fa',S=null,SETLOADED=false,SETSRV=null,MINEL=false,POLL=true,SET0='',LOGKEY='',NODEKEY='',EVKEY='',LOGF='all',CF='all',QS='',PAGE='dash';const PAGE_VER='@@VER@@';
const HN=120,hist={lat:[],down:[],spd:[],vol:[]};
const $=id=>document.getElementById(id);
const el=(tag,cls,txt)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(txt!=null)e.textContent=txt;return e;};
const f=(v,d)=>(v==null||isNaN(v))?'—':Number(v).toFixed(d==null?1:d);
const dur=s=>{s=Math.floor(s||0);const h=Math.floor(s/3600),m=Math.floor(s%3600/60);return h?h+'h '+m+'m':m+'m '+(s%60)+'s';};
function t(k){return (TR[lang]&&TR[lang][k])!=null?TR[lang][k]:(TR.en[k]!=null?TR.en[k]:k);}
try{LOGF=localStorage.getItem('sb_logf')||'all';}catch(e){}

/* ---------- نام و نشان کشور ---------- */
const RI=/[\u{1F1E6}-\u{1F1FF}]/gu;
function flagCode(s){const m=[...String(s).matchAll(RI)].slice(0,2).map(x=>String.fromCharCode(x[0].codePointAt(0)-0x1F1E6+65));return m.length===2?m.join(''):'';}
function cleanName(s){return String(s||'').replace(RI,'').replace(/^[^\p{L}\p{N}]+/u,'').trim();}
function codeOf(o){if(!o)return '';const n=cleanName(o.name);return o.loc||flagCode(o.name||'')||((/^([A-Z]{2})-/.exec(n)||[])[1])||'';}
function hue(c){let h=0;for(const ch of c)h=(h*31+ch.charCodeAt(0))%360;return h;}
function badge(code){const b=el('span','cc',code||'··');b.style.setProperty('--h',hue(code||'x'));return b;}
/* در متن فارسی، توکن‌های لاتین/دستور/مسیر (مثل --update-xray یا C:\x\y) ایزوله می‌شوند تا نشانه‌گذاری‌شان جابه‌جا نشود */
const LTR_SPLIT=/([A-Za-z0-9_.:\/\\~=+-]*[A-Za-z0-9][A-Za-z0-9_.:\/\\~=+-]*)/;
function ltrize(p,text){p.textContent='';String(text==null?'':text).split(LTR_SPLIT).forEach((x,i)=>{if(!x)return;
 if(i%2===0){p.appendChild(document.createTextNode(x));return;}
 const m=/^(.*?)([.,:;]*)$/.exec(x);p.appendChild(el('span','num',m[1]));if(m[2])p.appendChild(document.createTextNode(m[2]));});}
function mix(p,parts){p.textContent='';parts.forEach(x=>{if(typeof x==='string')p.appendChild(document.createTextNode(x));else p.appendChild(el('span','num',x.n));});}

/* ---------- تم / اعلان / صفحه‌ها ---------- */
function themePref(){try{return localStorage.getItem('sb_theme')||'auto';}catch(e){return 'auto';}}
function setThemePref(n,save){try{localStorage.setItem('sb_theme',n);}catch(e){}applyTheme();
 if(save&&S&&S.gui)api('/api/settings',{settings:{theme:n}}).catch(()=>{});}
function applyTheme(){const p=themePref();const dark=p==='dark'||(p==='auto'&&matchMedia('(prefers-color-scheme: dark)').matches);
 document.documentElement.setAttribute('data-theme',dark?'dark':'light');
 const h='#i-'+({auto:'auto',light:'sun',dark:'moon'}[p]);['themeUse','themeUse2'].forEach(i=>$(i).setAttribute('href',h));
 ['themeBtn','themeBtn2'].forEach(i=>{$(i).title=t('th_'+p);$(i).setAttribute('aria-label',t('th_'+p));});}
function cycleTheme(){const n={auto:'light',light:'dark',dark:'auto'}[themePref()];setThemePref(n,true);}
let toastT=0;
function toast(msg){const d=$('toast').firstElementChild;d.textContent=msg;d.classList.add('show');clearTimeout(toastT);toastT=setTimeout(()=>d.classList.remove('show'),2300);}
function showPage(n){PAGE=n;document.querySelectorAll('.page').forEach(p=>p.classList.toggle('on',p.id==='p_'+n));if(n==='stats')loadStats();
 document.querySelectorAll('.nav-i').forEach(b=>{const on=b.getAttribute('data-page')===n;b.classList.toggle('on',on);if(on)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current');});
 try{history.replaceState(null,'','#'+n);}catch(e){}window.scrollTo(0,0);
 if(n==='tools'&&typeof loadCrash==='function')loadCrash();}

function applyLang(){
 document.documentElement.lang=lang;document.documentElement.dir=lang==='fa'?'rtl':'ltr';
 document.querySelectorAll('[data-i18n]').forEach(e=>{e.textContent=t(e.getAttribute('data-i18n'));});
 const hd=$('nodesHead');hd.textContent='';const tr=document.createElement('tr');
 ['role','name','proto','ms','mbps','okfail','act'].forEach(k=>{tr.appendChild(el('th','c-'+k,t('c_'+k)));});hd.appendChild(tr);
 $('q').placeholder=t('search_ph');$('langTxt').textContent=lang==='fa'?'English':'فارسی';applyTheme();NODEKEY='';LOGKEY='';EVKEY='';renderDetails.k='';}

/* ---------- نمودار و میکرو‌نمودار ---------- */
const NS='http://www.w3.org/2000/svg';
function runs(a,max,H,P,W){const out=[];let cur=[];
 a.forEach((v,i)=>{if(v==null){if(cur.length)out.push(cur);cur=[];return;}cur.push([(i/(HN-1))*W,H-P-(Math.min(v,max)/max)*(H-2*P)]);});
 if(cur.length)out.push(cur);return out;}
function draw(g,a,max,color,fill,H,P,W,sw){
 runs(a,max,H,P,W).forEach(r=>{
  const pts=r.map(p=>p[0].toFixed(1)+','+p[1].toFixed(1)).join(' ');
  if(fill&&r.length>1){const pg=document.createElementNS(NS,'polygon');pg.setAttribute('points',pts+' '+r[r.length-1][0].toFixed(1)+','+(H-P)+' '+r[0][0].toFixed(1)+','+(H-P));pg.setAttribute('fill',color);pg.setAttribute('opacity','.16');g.appendChild(pg);}
  const pl=document.createElementNS(NS,r.length>1?'polyline':'circle');
  if(r.length>1){pl.setAttribute('points',pts);pl.setAttribute('fill','none');pl.setAttribute('stroke',color);pl.setAttribute('stroke-width',sw||2);pl.setAttribute('stroke-linejoin','round');pl.setAttribute('vector-effect','non-scaling-stroke');}
  else{pl.setAttribute('cx',r[0][0]);pl.setAttribute('cy',r[0][1]);pl.setAttribute('r','2.5');pl.setAttribute('fill',color);}
  g.appendChild(pl);});}
function spark(id,arr,color){const s=$(id);s.textContent='';const v=arr.filter(x=>x!=null);if(v.length<2)return;draw(s,arr,Math.max(...v,1e-6)*1.1,color,true,34,3,600/6,1.6);}
function pushHist(s){
 const on=!!s.connected;hist.lat.push(on&&s.latency!=null?s.latency:null);hist.down.push(on?(s.down_mbps||0):null);hist.spd.push(on&&s.speed!=null?s.speed:null);hist.vol.push(on?(s.bytes_down||0)/1048576:null);
 for(const k in hist)if(hist[k].length>HN)hist[k].shift();
 const lv=hist.lat.filter(v=>v!=null),dv=hist.down.filter(v=>v!=null);
 const m1=Math.max(100,...lv),m2=Math.max(1,...dv);
 const g=$('gData');g.textContent='';draw(g,hist.down,m2,'var(--dl)',true,150,8,600);draw(g,hist.lat,m1,'var(--lat)',false,150,8,600);
 const ce=$('chartEmpty');ce.hidden=lv.length>1||dv.length>1;ce.textContent=t(on?'chart_wait':'chart_off');
 const lat0=on&&s.latency!=null?f(s.latency,0)+' ms':'—';
 mix($('lgLat'),[t('lg_lat')+' ',{n:lat0},' · '+t('max')+' ',{n:f(lv.length?Math.max(...lv):null,0)}]);
 mix($('lgDl'),[t('lg_down')+' ',{n:on?f(s.down_mbps,2)+' Mbps':'—'},' · '+t('max')+' ',{n:f(dv.length?Math.max(...dv):null,2)}]);
 spark('sp_lat',hist.lat,'var(--lat)');spark('sp_spd',hist.spd,'var(--dl)');spark('sp_rate',hist.down,'var(--rate)');spark('sp_vol',hist.vol,'var(--rate)');}

/* ---------- داشبورد ---------- */
function setKpi(id,val,unit,sub,cls){const v=$(id);v.className='v num'+(cls?' '+cls:'');v.firstElementChild.textContent=val;v.lastElementChild.textContent=unit||'';
 const s=$(id+'_s');if(Array.isArray(sub))mix(s,sub);else s.textContent=sub||'';}
function fmtLeft(sec){const m=Math.floor(sec/60),r=sec%60;return m+':'+String(r).padStart(2,'0');}
function renderNet(s){const n=s.net,b=$('netBanner'),on=!!(n&&n.blackout);b.hidden=!on;if(!on)return;
 const left=Math.max(0,Math.round((n.next||0)-Date.now()/1000));
 mix($('netBody'),[{n:String(n.kept||0)},' '+t('net_kept')+' '+t('net_next')+' ',{n:fmtLeft(left)},'.']);}
function renderHero(s,st){
 document.documentElement.setAttribute('data-st',st);
 const run=st==='running',busy=st==='starting'||st==='stopping';
 const pb=$('powerBtn');pb.className='power'+(run?' on':'')+(busy?' busy':'')+(st==='error'?' err':'');pb.disabled=(st==='stopping');
 $('powerLbl').textContent=t(run?'power_off':(st==='starting'?'power_cancel':'power_on'));
 $('stateText').textContent=t('st_'+st);const dg=$('degChip');dg.hidden=!(run&&s.degraded);dg.textContent=t('degraded');
 const m=$('msg');ltrize(m,s.message||(s.restart_needed?t('restart_needed'):''));m.className='msg'+(s.restart_needed&&!s.message?' warn':'');
 const ma=$('msgAct');ma.textContent='';
 if(s.gui&&st==='error'){const b=el('button','sm',t('open_tools'));b.addEventListener('click',()=>showPage('tools'));ma.appendChild(b);}
 if(s.gui&&run&&s.restart_needed){const b=el('button','sm primary',t('apply_now'));b.addEventListener('click',()=>saveSettings(true));ma.appendChild(b);}
 $('switchBtn').disabled=!run||$('switchBtn').dataset.lock==='1';$('rescanBtn').disabled=!(run||st==='starting')||$('rescanBtn').dataset.lock==='1';
 const a=s.active||(s.node?{name:s.node,loc:s.exit_loc,proto:s.proto,frag:s.frag?1:0,engine:'xray'}:null);
 const box=$('activeBox');box.textContent='';
 if(run&&a){box.appendChild(badge(codeOf(a)));const an=el('span','aname',cleanName(a.name)||'—');an.title=cleanName(a.name);box.appendChild(an);
  if(a.proto)box.appendChild(el('span','chip-s',a.proto+(a.engine==='singbox'?' · sing-box':'')));
  if(a.frag)box.appendChild(el('span','chip-s','frag'));if(a.mine)box.appendChild(el('span','chip-s',t('role_mine')));
  box.appendChild(el('span','chip-s num',dur(s.uptime)));
  const sw=el('span','chip-s');mix(sw,[{n:String(s.switches||0)},' '+t('sw_n')]);box.appendChild(sw);}
 // شاخص‌ها
 const ms=(s.settings&&s.settings.min_speed)||1;
 if(run){const lat=s.latency;setKpi('k_lat',f(lat,0),'ms',s.ttfb!=null?[t('real')+' ',{n:f(s.ttfb,0)+' ms'}]:'',lat==null?'':(lat<250?'ok':lat<600?'warn':'bad'));
  const sp=s.speed;setKpi('k_spd',f(sp),'Mbps',[{n:String(s.conns||0)},' '+t('conns_n')],sp==null?'':(sp<ms?'bad':sp<ms*2?'warn':'ok'));
  setKpi('k_rate','↓ '+f(s.down_mbps,2),'Mbps',[{n:'↑ '+f(s.up_mbps,2)+' Mbps'}]);
  setKpi('k_vol',f((s.bytes_down||0)/1048576,1),'MB ↓',[{n:'↑ '+f((s.bytes_up||0)/1048576,1)+' MB'}]);
 }else{['k_lat','k_spd','k_rate','k_vol'].forEach(k=>setKpi(k,'—','',''));}
 // مسیر ترافیک
 $('pLocal').textContent='127.0.0.1:'+((s.ports&&s.ports.http)||'—');
 const pa=$('pAct');pa.textContent='';pa.className='pnode act'+(run?'':' off');
 if(run&&a){const n1=el('div','nm1');n1.appendChild(badge(codeOf(a)));n1.appendChild(el('span',null,cleanName(a.name)));pa.appendChild(n1);
  const sm=el('small',null,f(s.latency,0)+' ms · '+f(s.speed)+' Mbps');pa.appendChild(sm);}
 else if(st==='starting'){pa.classList.remove('off');const fd=el('div','finding');fd.appendChild(el('span','spin'));fd.appendChild(document.createTextNode(t('finding')));pa.appendChild(fd);}
 else{pa.appendChild(el('b',null,'—'));}
 $('pl1').className='plink'+(run?' on':'');$('pl2').className='plink'+(run?' on':'');
 $('pNet').className='pnode'+(run?'':' off');$('pExit').textContent=run&&s.exit_ip?(s.exit_loc?s.exit_loc+' · ':'')+s.exit_ip:'—';
 const lanes=$('lanes');lanes.textContent='';
 if(run){let sbs=s.standbys;if(!sbs)sbs=(s.standby?s.standby.split(' · ').map(n=>({name:n})):[]);
  if(!sbs.length){const e=el('div','lane-empty');if(s.settings&&s.settings.standby===false)e.textContent=t('standby_off');
   else if((s.uptime||0)>90)e.textContent=t('standby_none');
   else{e.appendChild(el('span','spin'));e.appendChild(document.createTextNode(t('standby_wait')));}lanes.appendChild(e);}
  sbs.forEach((b,i)=>{const c=el('div','lane');c.appendChild(el('span','rk',String(i+1)));c.appendChild(badge(codeOf(b)));const bd=el('div','ln-body');const nn=el('span','ln-n',cleanName(b.name));nn.title=cleanName(b.name);bd.appendChild(nn);
   if(b.ms!=null||b.mbps!=null)bd.appendChild(el('span','ln-m',f(b.ms,0)+' ms · '+f(b.mbps)+' Mbps'));c.appendChild(bd);
   const d=el('span','rdy');d.title=t('ready');c.appendChild(d);lanes.appendChild(c);});}
 document.title='SmartBypass — '+t('st_'+st)+(run&&a?' · '+(codeOf(a)||''):'');
}
function renderDetails(s){
 const rows=[['m_exit',s.exit_ip?(s.exit_ip+' — '+s.exit_loc):'—'],
 ['m_sw',(s.switches||0)+(s.last_reason?' · '+s.last_reason:'')],
 ['m_pool',(s.pool||0)+' ('+(s.verified||0)+') / '+(s.dead||0)],
 ['m_ports','HTTP '+((s.ports&&s.ports.http)||'—')+' · SOCKS '+((s.ports&&s.ports.socks)||'—')],
 ['m_conns',(s.conns||0)+' / '+(s.stalls||0)+' / '+(s.hedges||0)],
 ['m_ir',t('ir_'+(s.routing||'off'))],
 ['m_wins',Object.entries(s.wins||{}).map(([k,v])=>k+':'+v).join('  ')||'—']];
 const key=lang+JSON.stringify(rows);if(key===renderDetails.k)return;renderDetails.k=key;
 const g=$('dgrid');g.textContent='';
 rows.forEach(([k,v])=>{const d=el('div');d.appendChild(el('div','k',t(k)));const x=el('div','v');if(k==='m_sw')ltrize(x,v);else{x.textContent=v;x.classList.add('num');}d.appendChild(x);g.appendChild(d);});}
/* رویدادها: از خطوط مهم لاگ (سوئیچ، آماده‌باش، هشدار) */
function lvl(m){const c=m.trimStart();
 if(/^(⚠)/.test(c))return 'warn';if(/^(❌|✗|✖)/u.test(c))return 'bad';if(/^(🟢|✓|✅)/u.test(c))return 'ok';if(/^🟡/u.test(c))return 'sb';
 if(/^(↪|📶|🧭|☁|🧹)/u.test(c))return 'dim';return '';}
function plain(s){return s.replace(RI,'').replace(/\u{1F3C1}/gu,'');}
function renderEvents(lines){
 const ev=[];for(let i=lines.length-1;i>=0&&ev.length<6;i--){const m=/^\[(\d\d:\d\d:\d\d)\]\s?(.*)$/.exec(lines[i]);if(!m)continue;const body=plain(m[2]).trim();
  if(/^✓/.test(body)||/^\s*✓/.test(m[2]))continue;const l=lvl(body);if(l===''||l==='dim')continue;const txt=body.replace(/^[^\p{L}\p{N}]+/u,'');ev.push({tm:m[1],l,body:txt,p:parseEvent(txt)});}
 const key=JSON.stringify(ev);if(key===EVKEY)return;EVKEY=key;
 const ul=$('events');ul.textContent='';$('evEmpty').hidden=ev.length>0;
 ev.forEach(e=>{const li=document.createElement('li');li.appendChild(el('span','ev-dot '+e.l));const d=el('div','ev-t');d.appendChild(el('span','ev-tm',e.tm));
  if(e.p){const h=el('div','ev-h');h.appendChild(el('span',null,t('ev_'+e.p.k)));const n1=el('span','nm1');const cc0=codeOf({name:e.p.name});if(cc0)n1.appendChild(badge(cc0));n1.appendChild(el('span',null,e.p.name));h.appendChild(n1);d.appendChild(h);
   const s=el('div','ev-s');mix(s,[{n:e.p.ms+' ms · '+e.p.mbps+' Mbps'},e.p.why?' — '+e.p.why:'']);d.appendChild(s);}
  else{const x=el('span');ltrize(x,e.body);x.dir=document.documentElement.dir;d.appendChild(x);}
  li.appendChild(d);ul.appendChild(li);});}
/* لاگ‌های «فعال/متصل/آماده‌باش: نام | ms | Mbps (دلیل)» را به عنوان + عدد تبدیل می‌کند؛ نشد، متن خام نشان داده می‌شود */
const EVT=/^(فعال|متصل|آماده‌باش):\s*(.+?)\s*\|\s*([\d.]+)ms\s*\|\s*([\d.]+)Mbps(?:\s*\((.*)\))?\s*$/;
function parseEvent(b){const m=EVT.exec(b);if(!m)return null;return{k:{'فعال':'active','متصل':'conn','آماده‌باش':'standby'}[m[1]],name:cleanName(m[2]),ms:m[3],mbps:m[4],why:m[5]||''};}

/* ---------- جدول ---------- */
function ntd(txt,cls){const td=el('td',cls||null);td.appendChild(el('span','num',txt));return td;}
function filtered(rows){const q=QS.trim().toLowerCase();
 return rows.filter(r=>{if(CF==='sb'&&!r.role)return false;if(CF==='mine'&&!r.mine)return false;
  if(q){const hay=(cleanName(r.name)+' '+codeOf(r)+' '+r.proto).toLowerCase();if(!hay.includes(q))return false;}return true;});}
function renderNodes(all){
 const rows=filtered(all);const key=lang+CF+'|'+QS+JSON.stringify(rows);if(key===NODEKEY)return;NODEKEY=key;
 const b=$('nodesBody');b.textContent='';$('nodesEmpty').hidden=rows.length>0;$('nodesCount').textContent=rows.length===all.length?String(all.length):rows.length+' / '+all.length;
 $('navCnt').textContent=all.length?String(all.length):'';
 const mx=Math.max(1,...rows.map(r=>r.mbps||0));let si=0;
 rows.forEach(r=>{const tr=document.createElement('tr');if(r.role)tr.className='r-'+r.role;
  const c1=el('td');
  if(r.role==='standby'){si++;c1.appendChild(el('span','pill standby',t('role_standby')+' '+si));}
  else if(r.role)c1.appendChild(el('span','pill '+r.role,t('role_'+r.role)));
  else if(r.mine)c1.appendChild(el('span','pill mine',t('role_mine')));
  tr.appendChild(c1);
  const c2=el('td'),nm=el('div','nm');nm.appendChild(badge(codeOf(r)));nm.appendChild(el('span',null,cleanName(r.name)));c2.appendChild(nm);tr.appendChild(c2);
  tr.appendChild(ntd(r.proto+(r.engine==='singbox'?' · sb':'')+(r.frag?' · f'+r.frag:''),'c-proto'));
  tr.appendChild(ntd(f(r.ms,0),r.ms>800?'slow':''));
  const c5=el('td','c-mbps'),bar=el('div','bar'),i=el('i');i.style.width=Math.max(2,Math.round(((r.mbps||0)/mx)*70))+'px';bar.appendChild(i);bar.appendChild(el('span',null,f(r.mbps)));c5.appendChild(bar);tr.appendChild(c5);
  tr.appendChild(ntd(r.ok+'/'+r.fails,'c-okfail'));
  const c7=el('td','c-act');
  if(r.role==='active'){c7.appendChild(el('span',r.pinned?'pill mine':'pill active',r.pinned?'📌':'✓'));if(r.pinned)c7.title=t('pin_tip');}
  else if(r.key&&S&&S.gui){const ub=el('button','sm',t('use_btn'));ub.addEventListener('click',()=>useNode(r.key,ub));c7.appendChild(ub);
   const tb=el('button','sm',t('test_btn'));tb.addEventListener('click',()=>testNode(r.key,tb));c7.appendChild(tb);}
  if(r.key&&S&&S.gui){const cb=el('button','sm',t('copy_btn'));cb.title=t('copy_tip');cb.addEventListener('click',()=>copyLink(r.key,cb));c7.appendChild(cb);}
  tr.appendChild(c7);b.appendChild(tr);});}
async function testNode(key,btn){btn.disabled=true;toast(t('t_testing'));
 try{const r=await api('/api/testnode',{key:key});toast(r&&r.error?(t('e_'+r.error)||r.error):t('t_test_ok')+' '+r.ms+' ms · '+r.mbps+' Mbps');}catch(e){toast(t('offline'));}
 btn.disabled=false;NODEKEY='';tick();}
async function copyLink(key,btn){
 try{const r=await api('/api/nodelink',{key:key,qr:1});if(!r||!r.link){toast((r&&t('e_'+r.error))||t('offline'));return;}
  if(r.qr&&r.qr.length){showQR(r.link,r.qr);return;}                                  /* موبایل: QR برای اسکن مستقیم */
  let ok=false;try{await navigator.clipboard.writeText(r.link);ok=true;}catch(e){}
  if(!ok){const ta=document.createElement('textarea');ta.value=r.link;ta.style.position='fixed';ta.style.opacity='0';document.body.appendChild(ta);ta.select();try{ok=document.execCommand('copy');}catch(e){}ta.remove();}
  toast(ok?t('t_copied'):t('t_copy_fail'));}catch(e){toast(t('offline'));}}

/* ---------- نمایش QR لینک کانفیگ ---------- */
function showQR(link,qr){
 const existing=document.getElementById('qr_ov');
 const ov=existing||document.createElement('div');
 if(!existing){ov.id='qr_ov';ov.style.cssText='position:fixed;inset:0;background:rgba(0,0,0,.6);display:flex;align-items:center;justify-content:center;z-index:999;padding:16px';
  ov.addEventListener('click',e=>{if(e.target===ov)ov.remove();});
  const card=document.createElement('div');card.style.cssText='background:var(--card,#fff);color:var(--fg,#111);border-radius:14px;padding:18px;max-width:92vw;max-height:88vh;overflow:auto;text-align:center';
  const box=document.createElement('div');box.id='qr_box';box.style.display='inline-block';card.appendChild(box);
  const lnk=document.createElement('div');lnk.id='qr_link';lnk.style.cssText='font-size:11px;word-break:break-all;max-width:70vw;margin:10px auto 0;opacity:.7';card.appendChild(lnk);
  const cb=document.createElement('button');cb.id='qr_copy';cb.className='sm';cb.style.marginTop='8px';card.appendChild(cb);
  ov.appendChild(card);document.body.appendChild(ov);}
 const box=document.getElementById('qr_box');
 box.replaceChildren();
 const n=qr.length,cell=Math.max(3,Math.floor(320/n)),sz=n*cell;
 const NS='http://www.w3.org/2000/svg';
 const svg=document.createElementNS(NS,'svg');
 svg.setAttribute('width',sz);svg.setAttribute('height',sz);
 svg.setAttribute('viewBox','0 0 '+n+' '+n);
 svg.setAttribute('shape-rendering','crispEdges');
 const bg=document.createElementNS(NS,'rect');
 bg.setAttribute('width',n);bg.setAttribute('height',n);bg.setAttribute('fill','#fff');svg.appendChild(bg);
 for(let r=0;r<n;r++){const row=qr[r];for(let c=0;c<n;c++){if(row[c]==='1'){const rc=document.createElementNS(NS,'rect');rc.setAttribute('x',c);rc.setAttribute('y',r);rc.setAttribute('width',1);rc.setAttribute('height',1);rc.setAttribute('fill','#111');svg.appendChild(rc);}}}
 box.appendChild(svg);
 document.getElementById('qr_link').textContent=link;
 const cb=document.getElementById('qr_copy');cb.textContent=t('copy_btn');
 cb.onclick=async()=>{let ok=false;try{await navigator.clipboard.writeText(link);ok=true;}catch(e){}cb.textContent=ok?t('t_copied'):t('t_copy_fail');};
}
async function useNode(key,btn){btn.disabled=true;toast(t('t_using'));
 try{const r=await api('/api/use',{key:key});toast(r&&r.error?(t('e_'+r.error)||r.error):t('t_used'));}catch(e){toast(t('offline'));}
 btn.disabled=false;NODEKEY='';tick();}

/* ---------- لاگ ---------- */
function redact(x){return x.replace(/\b[a-z][a-z0-9+.-]*:\/\/[^\s<>"'`]+/gi,u=>{if(/^https?:/i.test(u)){try{const p=new URL(u);return p.protocol+'//'+p.host+'/<redacted>';}catch(e){return 'url://<redacted>';}}return u.split('://')[0]+'://<redacted>';});}
function renderLog(lines){
 const sel=window.getSelection&&window.getSelection();if(sel&&!sel.isCollapsed&&$('log').contains(sel.anchorNode))return;   /* هنگام انتخاب/کپی، لیست دوباره ساخته نشود */
 const key=lines.length+'|'+(lines[lines.length-1]||'')+'|'+LOGF;if(key===LOGKEY)return;LOGKEY=key;
 const lg=$('log'),stick=lg.scrollTop+lg.clientHeight>=lg.scrollHeight-30;lg.textContent='';
 lg.classList.toggle('key',LOGF==='key');
 lines.forEach(l=>{const m=/^\[(\d\d:\d\d:\d\d)\]\s?(.*)$/.exec(l);const body=plain(m?m[2]:l);
  const d=el('div','ln '+lvl(body));d.appendChild(el('span','tm',m?m[1]:''));const x=el('span','tx');ltrize(x,body.trim());d.dir=/[\u0600-\u06FF]/.test(body)?'rtl':'ltr';d.appendChild(x);lg.appendChild(d);});
 if(stick)lg.scrollTop=lg.scrollHeight;}
function markSeg(){document.querySelectorAll('#logSeg button').forEach(b=>b.classList.toggle('on',b.getAttribute('data-f')===LOGF));document.querySelectorAll('#cfSeg button').forEach(b=>b.classList.toggle('on',b.getAttribute('data-f')===CF));}
async function copyLog(){const txt=redact(((S&&S.log)||[]).map(plain).join('\n'));
 try{await navigator.clipboard.writeText(txt);toast(t('copied'));}
 catch(e){try{const ta=document.createElement('textarea');ta.value=txt;document.body.appendChild(ta);ta.select();document.execCommand('copy');ta.remove();toast(t('copied'));}catch(e2){toast(t('copy_fail'));}}}

/* ---------- تنظیمات ---------- */
const BOOLS=['system_proxy','direct_ir','block_ads','tun','kill_switch','standby','only_mine','insecure_ok','singbox','autoconnect','autostart','notify','lan_share','tor'],SELS=['fragment','fp','profile','tor_transport','theme'],RK=['direct','proxy','block','app_proxy','app_direct'],NUMS=['standby_count','min_speed','max_latency','http_port','socks_port','lan_port'];
function fillSettings(o){SETSRV=o;
 BOOLS.forEach(k=>{$('s_'+k).checked=!!o[k];});SELS.forEach(k=>{$('s_'+k).value=o[k];});NUMS.forEach(k=>{$('s_'+k).value=o[k];});
 $('s_extra_sources').value=(o.extra_sources||[]).join('\n');$('s_lan_password').value=o.lan_password||'';
 RK.forEach(k=>{$('s_r_'+k).value=((o.rules||{})[k]||[]).join('\n');});SET0=sig();updateDirty();}
function readSettings(){
 const o={};BOOLS.forEach(k=>{o[k]=!!$('s_'+k).checked;});SELS.forEach(k=>{o[k]=$('s_'+k).value;});NUMS.forEach(k=>{o[k]=Number($('s_'+k).value);});
 o.extra_sources=$('s_extra_sources').value.split('\n').map(x=>x.trim()).filter(x=>x);o.lan_password=$('s_lan_password').value.trim();
 o.rules={};RK.forEach(k=>{o.rules[k]=$('s_r_'+k).value.split('\n').map(x=>x.trim()).filter(x=>x);});o.lang=lang;return o;}
function sig(){const o=readSettings();delete o.lang;return JSON.stringify(o);}
function updateDirty(){const d=SETLOADED&&sig()!==SET0;$('saveBar').hidden=!d;$('navDot').hidden=!d;}
function renderTor(ts){const lane=$('torLane');if(!lane)return;const ringF=$('torRingFg'),ringT=$('torRingTx');const setRing=(pct,col)=>{if(!ringF)return;ringF.style.strokeDashoffset=(97.39*(1-Math.max(0,Math.min(100,pct))/100)).toFixed(2);ringF.style.stroke=col||'var(--mut)';if(ringT)ringT.textContent=Math.round(pct)+'%';};
 const pw=$('torPower');if(pw)pw.textContent=on?'⏻':'⏻';
 if(!on){lane.hidden=false;setRing(0,'var(--mut)');const pill=$('torLaneT');pill.hidden=false;pill.textContent=t('tor_off');$('torLaneM').textContent=t('h_tor');$('torDot').style.background='var(--mut)';const sbox=$('torState');if(sbox)sbox.textContent=t('tor_state')+': '+t('tor_off');const xr=$('torExtra');if(xr)xr.hidden=true;return;}
 lane.hidden=false;
 const st=(ts||{});const stTxt=st.state==='running'?'100%':((st.bootstrap||0)+'%');
 setRing(st.state==='running'?100:(st.bootstrap||0),st.state==='running'?'var(--ok)':(st.state==='failed'?'var(--bad)':'var(--warn)'));
 $('torLaneM').textContent=(st.transport?t('tor_method')+': '+(st.transport==='direct'?'direct':st.transport)+' · ':'')+t('tor_boot')+': '+stTxt+(st.last_err?' · '+st.last_err:'');
 $('torDot').style.background=st.state==='running'?'var(--ok)':(st.state==='failed'?'var(--bad)':'var(--warn)');
 const pill=$('torLaneT');pill.hidden=false;pill.textContent=t('tor_'+(st.state||'off'));
 const sbox=$('torState');if(sbox)sbox.textContent=t('tor_state')+': '+t('tor_'+(st.state||'off'))+' · '+t('tor_boot')+': '+stTxt+(st.installed?'':' · '+t('tor_not_installed'));
 const xr=$('torExtra');if(xr){if(st.state==='running'){
   const mm=Math.floor((st.refresh_in||0)/60),ss=(st.refresh_in||0)%60;
   const up=(st.uptime||0),uh=Math.floor(up/3600),um=Math.floor((up%3600)/60);
   xr.textContent=t('tor_method')+': '+(st.transport||'auto')+' · '+t('tor_bridges')+': '+(st.bridges||0)+' · '+t('tor_age')+': '+(uh?uh+':'+String(um).padStart(2,'0'):um+':'+String(Math.floor(up%60)).padStart(2,'0'))+' · '+t('tor_refresh_in')+': '+mm+':'+String(ss).padStart(2,'0')
     +(st.discarded?' · '+t('tor_disc')+': '+st.discarded:'')+(st.retries?' · '+t('tor_retry')+': '+st.retries:'')
     +(st.bridge_src?' · '+t('tor_src')+': '+st.bridge_src:'');xr.hidden=false;}
  else xr.hidden=true;}}
function renderLan(l){const b=$('lanInfo');const qbox=$('lanQRBox');const qb=$('lanQR');if(!l||l.state==='off'){b.hidden=true;if(qbox)qbox.hidden=true;return;}b.hidden=false;if(qbox)qbox.hidden=(l.state!=='on'); if(l.state==='failed'){b.textContent=t('lan_failed');return;}
 const ip=l.ip||'<'+t('lan_ip')+'>';b.textContent='HTTP:  '+ip+':'+l.http+'\nSOCKS5: '+ip+':'+l.socks+'\n'+t('lan_user')+': '+l.user+'\n'+t('lan_clients')+': '+l.clients;}
function lanGen(){const c='abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789',a=new Uint32Array(14);crypto.getRandomValues(a);$('s_lan_password').value=Array.from(a,x=>c[x%c.length]).join('');$('s_lan_password').dispatchEvent(new Event('input',{bubbles:true}));}
function renderSubs(a){const b=$('subBox');b.hidden=!(a&&a.length);if(!a||!a.length)return;const ul=$('subList');ul.textContent='';
 a.forEach(x=>{const li=document.createElement('li');li.appendChild(el('span',x.ok?'st-ok':'st-bad',x.src+' — '+(x.ok?x.n+' '+t('sub_cfgs'):t('sub_fail'))+(x.age!=null?' · '+Math.round(x.age/60)+' '+t('sub_min'):'')));ul.appendChild(li);});}
function renderSrc(a){const tb=$('srcBody');tb.textContent='';$('srcEmpty').hidden=!!(a&&a.length);
 (a||[]).forEach(x=>{const tr=document.createElement('tr');const cls={ok:'st-ok',new:'',fail:'st-bad',skip:'st-warn',weak:'st-warn'}[x.state]||'';
  let lbl=t('ss_'+x.state);if(x.wait)lbl+=' ('+Math.round(x.wait/60)+' '+t('sub_min')+')';
  [x.src,lbl,x.n||'—',x.tested?(x.good+'/'+x.tested):'—'].forEach((v,i)=>{const td=document.createElement('td');td.textContent=String(v);if(i===1&&cls)td.className=cls;if(i===0)td.dir='ltr';tr.appendChild(td);});tb.appendChild(tr);});}
async function bkExport(){try{const r=await api('/api/backup',{});if(!r||!r.backup){toast(t('offline'));return;}
 const blob=new Blob([JSON.stringify(r.backup,null,2)],{type:'application/json'});const a=document.createElement('a');a.href=URL.createObjectURL(blob);
 a.download='smartbypass-backup-'+new Date().toISOString().slice(0,10)+'.json';document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),4000);$('bkMsg').textContent=t('bk_done');}catch(e){toast(t('offline'));}}
async function bkImport(file){let data;try{data=JSON.parse(await file.text());}catch(e){$('bkMsg').textContent=t('bk_bad');return;}
 try{const r=await api('/api/restore',{backup:data});if(r.error){$('bkMsg').textContent=r.error;toast(r.error);return;}
  $('bkMsg').textContent=t('bk_ok')+' ('+r.mine+' '+t('bk_mine')+(r.skipped?' · '+r.skipped+' '+t('mine_invalid'):'')+')';if(r.settings)fillSettings(r.settings);renderMine(r);toast(t('bk_ok'));}catch(e){toast(t('offline'));}}
function renderMine(m){
 const ul=$('mineList');ul.textContent='';const items=m.items||[];
 const c=$('mineCount');c.hidden=!items.length;c.textContent=String(items.length);
 items.forEach(it=>{const li=document.createElement('li');li.appendChild(el('span',null,it.label));
  const b=el('button','danger sm',t('remove'));b.addEventListener('click',async()=>{renderMine(await api('/api/mine',{remove:it.i}));});
  li.appendChild(b);ul.appendChild(li);});}

/* ---------- حلقه‌ی اصلی ---------- */
function render(s){
 S=s;const gui=!!s.gui;
 try{renderSubs(s.subs);renderSrc(s.sources);renderLan(s.lan);}catch(e){}
 document.querySelectorAll('.gui-only').forEach(e=>{e.hidden=!gui;});
 if(gui&&!MINEL){MINEL=true;api('/api/mine').then(renderMine).catch(()=>{});}
 const st=gui?s.state:(s.connected?'running':'stopped');
 $('powerBtn').hidden=!gui;$('powerLbl').hidden=!gui;
 renderHero(s,st);renderNet(s);pushHist(s);renderDetails(s);renderNodes(s.nodes||[]);renderLog(s.log||[]);renderEvents(s.log||[]);renderTor(s.tor);
 $('ver').textContent='v'+(s.version||'');
 if(typeof PAGE_VER!=='undefined'&&s.version&&('v'+s.version)!==PAGE_VER){document.body.classList.add('ver-mismatch');const eb=$('ebVer');if(eb){eb.classList.add('st-bad');eb.textContent=PAGE_VER+' ≠ v'+s.version;}}
 if(gui){
  const tl=Object.entries(s.tools||{}).map(([k,v])=>k+': '+(v.state==='running'?t('tool_running'):v.state)+(v.message?' — '+v.message:''));
  const out=(tl.length?tl.join('\n')+'\n\n':'')+(s.tool_out||'');$('toolOut').textContent=out;$('toolOut').hidden=!out;
  if(!SETLOADED&&s.settings){SETLOADED=true;fillSettings(s.settings);
  if(s.settings.lang&&s.settings.lang!==lang){lang=s.settings.lang;applyLang();render(s);}
  if(s.settings.theme&&s.settings.theme!==themePref()){setThemePref(s.settings.theme,false);}}
 }
}
/* تاریخچه‌ی ۲۴ ساعته */
let histRange='24h';
function drawArr(g,a,max,color,fill,H,P,W){
 const n=a.length,cur=[],runs2=[];let c=[];
 a.forEach((v,i)=>{if(v==null){if(c.length)runs2.push(c);c=[];return;}c.push([(i/Math.max(n-1,1))*W,H-P-(Math.min(v,max)/max)*(H-2*P)]);});if(c.length)runs2.push(c);
 runs2.forEach(r=>{const pts=r.map(p=>p[0].toFixed(1)+','+p[1].toFixed(1)).join(' ');
  if(fill&&r.length>1){const pg=document.createElementNS(NS,'polygon');pg.setAttribute('points',pts+' '+r[r.length-1][0].toFixed(1)+','+(H-P)+' '+r[0][0].toFixed(1)+','+(H-P));pg.setAttribute('fill',color);pg.setAttribute('opacity','.16');g.appendChild(pg);}
  const pl=document.createElementNS(NS,r.length>1?'polyline':'circle');
  if(r.length>1){pl.setAttribute('points',pts);pl.setAttribute('fill','none');pl.setAttribute('stroke',color);pl.setAttribute('stroke-width','2');pl.setAttribute('stroke-linejoin','round');pl.setAttribute('vector-effect','non-scaling-stroke');}
  else{pl.setAttribute('cx',r[0][0]);pl.setAttribute('cy',r[0][1]);pl.setAttribute('r','2.5');pl.setAttribute('fill',color);}
  g.appendChild(pl);});}
async function loadHist(){
 let d;try{d=await (await fetch('/api/history/'+histRange)).json();}catch(e){return;}
 const g=$('hData');g.textContent='';
 const lv=d.lat.filter(v=>v!=null),sv=d.speed.filter(v=>v!=null);
 $('hEmpty').hidden=lv.length>1||sv.length>1;$('hEmpty').textContent=t('hist_empty');
 if(sv.length)drawArr(g,d.speed,Math.max(1,...sv)*1.1,'var(--dl)',true,150,8,600);
 if(lv.length)drawArr(g,d.lat,Math.max(100,...lv)*1.1,'var(--lat)',false,150,8,600);
 const m=d.summary||{},fm=(v,n)=>v==null?'—':Number(v).toFixed(n);
 $('hLgLat').textContent=t('lg_lat')+' · '+t('max')+' '+fm(m.lat_max,0)+' ms';
 $('hLgSp').textContent=t('hs_spd')+' · '+t('max')+' '+fm(m.speed_max,1)+' Mbps';
 const hh=h=>h==null?'—':String(h).padStart(2,'0')+':00';
 const bits=[[t('hs_up'),m.uptime==null?'—':Math.round(m.uptime*100)+'%'],[t('hs_lat'),fm(m.lat_avg,0)+' ms'],[t('hs_sp'),fm(m.speed_avg,1)+' Mbps'],[t('hs_best'),hh(m.best_hour)],[t('hs_worst'),hh(m.worst_hour)]];
 const box=$('hSum');box.textContent='';
 bits.forEach(([k,v])=>{const sp=el('span');sp.appendChild(document.createTextNode(k+': '));const b=el('b');b.textContent=v;b.style.direction='ltr';b.style.unicodeBidi='isolate';sp.appendChild(b);box.appendChild(sp);});}
document.querySelectorAll('#histSeg button').forEach(b=>b.addEventListener('click',()=>{histRange=b.dataset.r;document.querySelectorAll('#histSeg button').forEach(x=>x.classList.toggle('on',x===b));loadHist();}));
setInterval(loadHist,60000);setTimeout(loadHist,1500);
async function api(path,body){
 const o={headers:{'X-SB':'1','Content-Type':'application/json'}};
 if(body!==undefined){o.method='POST';o.body=JSON.stringify(body);}
 const r=await fetch(path,o);return r.json();}
async function tick(){
 if(!POLL)return;
 try{render(await api('/api/status'));}catch(e){$('stateText').textContent=t('offline');}
 setTimeout(tick,1500);}
async function saveSettings(apply){
 try{const r=await api('/api/settings',{settings:readSettings(),apply:!!apply});
  if(r.error){$('setMsg').textContent=r.error;toast(r.error);return;}
  $('setMsg').textContent='';toast(r.msg?t('saved')+' — '+r.msg:t('saved'));if(r.settings)fillSettings(r.settings);else{SETSRV=readSettings();SET0=sig();updateDirty();}}
 catch(e){toast(t('offline'));}}
async function act(path,msgKey,btn){
 if(btn){btn.disabled=true;btn.dataset.lock='1';setTimeout(()=>{btn.dataset.lock='';btn.disabled=false;},2000);}
 try{const r=await api(path,{});toast(r&&r.error?(r.error==='internal error'?t('err_generic'):r.error):t(msgKey));}catch(e){toast(t('offline'));}}
async function quit(){if(!confirm(t('quit_confirm')))return;POLL=false;await api('/api/quit',{});$('stateText').textContent=t('closed');}
function wire(){
 document.querySelectorAll('.nav-i').forEach(b=>b.addEventListener('click',()=>showPage(b.getAttribute('data-page'))));
const ub=$('updBtn');if(ub)ub.addEventListener('click',async()=>{
 const url=localStorage.getItem('sb_upd_url')||'';
 let u=prompt(t('upd_t'),url||'https://example.com/SmartBypass.manifest.json');
 if(u===null)return;u=u.trim();localStorage.setItem('sb_upd_url',u);
 if(!u)return;ub.disabled=true;ub.textContent=t('upd_checking');
 try{const r=await api('/api/update',{url:u});const st=r&&r.status;
  if(st==='updated')toast(t('upd_updated').replace('{v}',r.version||''));
  else if(st==='up_to_date')toast(t('upd_uptodate'));
  else toast(t('upd_fail').replace('{s}',st||'fail'));}catch(e){toast(t('upd_fail').replace('{s}','fail'));}
 ub.disabled=false;ub.textContent=t('upd_btn');});
const trb=$('torRefresh');if(trb)trb.addEventListener('click',async()=>{trb.disabled=true;try{await api('/api/tor_refresh',{});}catch(e){}toast(t('tor_refreshing'));setTimeout(()=>{trb.disabled=false;},4000);});
 const tpw=$('torPower');if(tpw)tpw.addEventListener('click',async()=>{tpw.disabled=true;try{const r=await api('/api/tor_toggle',{});if(S&&r&&r.settings)S.settings=r.settings;render(S);}catch(e){}setTimeout(()=>{tpw.disabled=false;},800);});
 document.querySelectorAll('[data-page-go]').forEach(b=>b.addEventListener('click',()=>showPage(b.getAttribute('data-page-go'))));
 $('powerBtn').addEventListener('click',()=>{const on=S&&(S.state==='running'||S.state==='starting');act(on?'/api/disconnect':'/api/connect',on?'t_disc':'t_conn');});
 const dwb=$('dwBtn');
 if(dwb)dwb.addEventListener('click',async()=>{
   const out=$('dwOut');if(!out)return;
   dwb.disabled=true;out.hidden=false;out.textContent=t('dw_running');
   try{const r=await fetch('/api/doctorweb',{method:'POST',headers:{'x-sb':'1','content-type':'application/json'},body:'{}'});
     if(!r.ok)throw new Error('http '+r.status);
     toast(t('dw_done'));
   }catch(e){toast(t('dw_err'));}
   // نتیجه‌ی گام‌به‌گام در لاگ می‌آید؛ چند ثانیه بعد خروجی را از لاگ بردار
   setTimeout(()=>{try{const lg=(S&&S.log)||[];out.textContent=lg.filter(x=>/دکتر وب|Winsock|DNS|فایروال|پروکسی|TUN|اینترنت/.test(x)).slice(-14).join('\n')||t('dw_done');}catch(e){}dwb.disabled=false;},12000);
 });
 const dwc=$('dwCopy');
 if(dwc)dwc.addEventListener('click',async()=>{
   const out=$('dwOut');
   let txt=out&&out.textContent&&out.textContent.trim()&&out.textContent.trim()!==t('dw_running')?out.textContent.trim():'';
   if(!txt){try{const rr=await api('/api/doctorwebreport',{});if(rr&&rr.report)txt=rr.report.trim();}catch(e){}}
   const body=txt||((S&&S.log)||[]).filter(x=>/دکتر وب|Winsock|DNS|فایروال|پروکسی|TUN|اینترنت/.test(x)).slice(-14).join('\n');
   if(!body){toast(t('dw_none'));return;}
   const safe=redact(body);
   try{await navigator.clipboard.writeText(safe);toast(t('dw_copied'));}
   catch(e){try{const ta=document.createElement('textarea');ta.value=safe;document.body.appendChild(ta);ta.select();document.execCommand('copy');ta.remove();toast(t('dw_copied'));}catch(e2){toast(t('copy_fail'));}}
 });
 // ---- شروع سریع (فقط بار اول) ----
 const ob=$('obCard');
 try{
   if(ob&&!localStorage.getItem('sb_ob')){
     ob.hidden=false;
     const okb=$('obOk');
     if(okb)okb.addEventListener('click',()=>{try{localStorage.setItem('sb_ob','1');}catch(e){}ob.hidden=true;});
   }
 }catch(e){}
 // ---- خطاهای اخیر (crash.txt) ----
 const cc=$('crashCopy');
 async function loadCrash(){
   const out=$('crashOut');if(!out)return;
   try{const r=await api('/api/crashlog',{});const txt=(r&&r.report)||'';
     out.hidden=!txt;out.textContent=txt||t('crash_none');}catch(e){}
 }
 if(cc)cc.addEventListener('click',async()=>{
   const out=$('crashOut');
   const txt=(out&&out.textContent&&out.textContent.trim())||'';
   const body=txt&&txt!==t('crash_none')?txt:'';
   if(!body){toast(t('crash_none'));return;}
   try{await navigator.clipboard.writeText(redact(body));toast(t('dw_copied'));}
   catch(e){try{const ta=document.createElement('textarea');ta.value=redact(body);document.body.appendChild(ta);ta.select();document.execCommand('copy');ta.remove();toast(t('dw_copied'));}catch(e2){toast(t('copy_fail'));}}
 });
 const _sp=showPage;
 showPage=function(n){_sp(n);if(n==='tools')loadCrash();};
 $('switchBtn').addEventListener('click',e=>act('/api/switch','t_switch',e.currentTarget));
 $('rescanBtn').addEventListener('click',e=>act('/api/rescan','t_rescan',e.currentTarget));
 $('netCheck').addEventListener('click',e=>act('/api/rescan','t_rescan',e.currentTarget));
 $('saveBtn').addEventListener('click',()=>saveSettings(false));
 $('applyBtn').addEventListener('click',()=>saveSettings(true));
 $('revertBtn').addEventListener('click',()=>{if(SETSRV){fillSettings(SETSRV);}});
 const st_=$('s_theme');if(st_)st_.addEventListener('change',()=>{setThemePref(st_.value,true);});
 document.querySelectorAll('#setForm input,#setForm select,#setForm textarea').forEach(e=>{e.addEventListener('input',updateDirty);e.addEventListener('change',updateDirty);});
 const tg=()=>{lang=lang==='fa'?'en':'fa';applyLang();if(S&&S.gui)api('/api/settings',{settings:{lang:lang}}).catch(()=>{});if(S)render(S);};
 $('langBtn').addEventListener('click',tg);$('langBtn2').addEventListener('click',tg);
 $('themeBtn').addEventListener('click',cycleTheme);$('themeBtn2').addEventListener('click',cycleTheme);
 try{matchMedia('(prefers-color-scheme: dark)').addEventListener('change',applyTheme);}catch(e){}
 $('mineAdd').addEventListener('click',async()=>{const r=await api('/api/mine',{add:$('mineText').value});
  $('mineMsg').textContent=r.error?r.error:(r.added+' '+t('mine_added')+(r.invalid?' · '+r.invalid+' '+t('mine_invalid'):''));
  if(!r.error){$('mineText').value='';renderMine(r);}});
 $('mineClear').addEventListener('click',async()=>{renderMine(await api('/api/mine',{clear:true}));});
 document.querySelectorAll('[data-tool]').forEach(b=>{b.addEventListener('click',()=>{api('/api/tool',{name:b.getAttribute('data-tool')});});});
 document.querySelectorAll('#logSeg button').forEach(b=>{b.addEventListener('click',()=>{LOGF=b.getAttribute('data-f');try{localStorage.setItem('sb_logf',LOGF);}catch(e){}markSeg();LOGKEY='';if(S)renderLog(S.log||[]);});});
 document.querySelectorAll('#cfSeg button').forEach(b=>{b.addEventListener('click',()=>{CF=b.getAttribute('data-f');markSeg();NODEKEY='';if(S)renderNodes(S.nodes||[]);});});
 $('q').addEventListener('input',e=>{QS=e.target.value;NODEKEY='';if(S)renderNodes(S.nodes||[]);});
 $('copyLog').addEventListener('click',copyLog);
 $('lanGen').addEventListener('click',lanGen);
 $('lanQR').addEventListener('click',async()=>{const r=await api('/api/lanqr',{});if(!r||!r.link){toast((r&&r.error==='lan_off')?t('lan_failed'):t('offline'));return;}showQR(r.link,r.qr);const so=document.createElement('p');so.className='hint';so.textContent='SOCKS5: '+(r.socks||'');const box=document.querySelector('#qr_ov .card, #qr_ov .modal, #qr_ov');if(box)box.appendChild(so);});
 $('bkExport').addEventListener('click',bkExport);$('bkImport').addEventListener('click',()=>$('bkFile').click());
 $('bkFile').addEventListener('change',e=>{const f=e.target.files&&e.target.files[0];if(f)bkImport(f);e.target.value='';});
 $('subRefresh').addEventListener('click',async()=>{const r=await api('/api/subrefresh',{});toast(r&&r.error?(t('e_'+r.error)||r.error):t('sub_started'));});
 $('quitBtn').addEventListener('click',quit);$('quitBtn2').addEventListener('click',quit);
}
function wireChart(){const w=document.querySelector('.chartwrap'),tip=$('ctip'),ln=$('cline');
 const hide=()=>{tip.hidden=true;ln.hidden=true;};
 w.addEventListener('pointerleave',hide);
 w.addEventListener('pointermove',e=>{const r=w.getBoundingClientRect(),x=Math.min(Math.max(e.clientX-r.left,0),r.width);
  const i=Math.round(x/r.width*(HN-1)),l=hist.lat[i],d=hist.down[i];
  if(i>=hist.lat.length||(l==null&&d==null)){hide();return;}
  const ago=Math.round((hist.lat.length-1-i)*1.5);
  mix(tip,[{n:(l!=null?f(l,0)+' ms':'—')+' · '+(d!=null?f(d,2)+' Mbps':'—')},' · ',ago?{n:ago+' s'}:t('now'),ago?' '+t('ago'):'']);
  tip.hidden=false;ln.hidden=false;ln.style.left=x+'px';
  const hw=tip.offsetWidth/2;tip.style.left=Math.min(Math.max(x,hw+4),r.width-hw-4)+'px';});}
async function init(){applyLang();markSeg();wire();wireChart();const h=(location.hash||'').slice(1);showPage(['dash','cfg','set','log','tools','stats'].includes(h)?h:'dash');tick();}
document.querySelectorAll('.prof').forEach(b=>b.addEventListener('click',async()=>{
 try{const r=await api('/api/profile',{name:b.dataset.prof});if(r&&r.error){toast(r.error);return;}
 toast(t('prof_applied'));if(PAGE==='stats')loadStats();}catch(e){}}));

async function loadStats(){
 try{const r=await api('/api/stats');if(r.error)return;
 const num=(v,u)=>v==null?'—':v+(u?' '+u:'');
 const rows=[['stats_down',num(r.total_down_mb,'MB')],['stats_lat',num(r.lat_avg,'ms')],
  ['stats_sp',num(r.sp_avg,'Mbps')],['stats_leak',r.leak||'—'],['tor_t',r.tor||'off']];
 $('statCards').replaceChildren(...rows.map(([k,v])=>{const d=el('div','kpi');d.appendChild(el('div','k',t(k)));
  d.appendChild(el('div','v num',String(v)));return d;}));
 const mx=Math.max(1,...(r.per_day||[]).map(d=>d.down_mb));
 $('statDays').replaceChildren(...(r.per_day||[]).map(d=>{const row=el('div','sd');
  const bar=el('span','bar');bar.style.width=Math.round(100*d.down_mb/mx)+'%';
  row.append(el('b','num',d.day),bar,el('span','num',d.down_mb+' MB'),
   el('span','small num',d.lat_avg!=null?d.lat_avg+' ms':'—'));return row;}));
 if(!(r.per_day||[]).length)$('statDays').textContent=t('stats_empty');
 }catch(e){}
}
init();
</script></html>""".replace("@@VER@@", "v" + VERSION).replace("@@LOGO@@", _LOGO_URI)


LOCAL_HOSTS = ("127.0.0.1", "localhost", "::1")


def host_ok(host: str) -> bool:
    """هدر Host فقط وقتی معتبر است که نامِ میزبان «دقیقاً» یکی از آدرس‌های محلی باشد.
    (بررسی قبلی با startswith بود و «127.0.0.1.evil.com» را هم قبول می‌کرد = حمله‌ی DNS-rebinding از یک صفحه‌ی وب.)"""
    h = (host or "").strip().lower()
    if h.startswith("["):
        name = h[1:].split("]", 1)[0]
    elif h.count(":") == 1:
        name = h.rsplit(":", 1)[0]
    else:
        name = h
    return name in LOCAL_HOSTS


def origin_ok(origin: str) -> bool:
    """Origin (اگر مرورگر فرستاده باشد) باید خودِ پنل محلی باشد؛ درخواست از صفحه‌ی سایت دیگر رد می‌شود."""
    if not origin:
        return True
    try:
        u = urlparse(origin)
    except ValueError:
        return False
    return u.scheme == "http" and (u.hostname or "").lower() in LOCAL_HOSTS


class Dash:
    """سرور پنل محلی (فقط 127.0.0.1). m: یا Bypass (داشبورد فقط‌خواندنی) یا Supervisor (رابط گرافیکی کامل)."""

    def __init__(self, mgr):
        self.m = mgr
        self.server = None
        self.pin = str(load_config().get("panel_pin", "") or "")   # خالی = بدون قفل
        self.sessions: dict = {}               # token -> زمان انقضا
        self.failed: dict = {}                 # ip -> [زمان‌های پین اشتباه]

    def session_ok(self, h: dict) -> bool:
        if not self.pin:
            return True
        tok = (h.get("cookie", "").split("sb_pin=")[-1].split(";")[0]).strip()
        exp = self.sessions.get(tok, 0)
        if exp < time.time():
            return False
        self.sessions[tok] = time.time() + 86400
        return True

    def check_pin(self, h: dict, body: bytes) -> bool:
        """پین را می‌سنجد؛ اگر درست بود کوکی یک‌روزه می‌دهد. محدودیت تلاش: ۵ در ۵ دقیقه."""
        if self.session_ok(h):
            return True
        ip = h.get("x-real-ip", "") or "local"
        now = time.time()
        self.failed[ip] = [t for t in self.failed.get(ip, []) if now - t < 300]
        try:
            data = json.loads(body or b"{}")
        except ValueError:
            return False
        if hmac.compare_digest(str(data.get("pin", "")), self.pin):
            tok = secrets.token_urlsafe(24)
            self.sessions[tok] = now + 86400
            self.sessions = {k: v for k, v in self.sessions.items() if v > now}
            w_cookie = f"sb_pin={tok}; Path=/; Max-Age=86400; HttpOnly; SameSite=Strict"
            self._cookie = w_cookie
            self.failed.pop(ip, None)
            return True
        self.failed[ip] = self.failed.get(ip, []) + [now]
        if len(self.failed[ip]) >= 5:
            self.failed[ip] = [now + 300]     # ۵ دقیقه سکوت
        return False

    async def start(self, port: int) -> None:
        self.server = await asyncio.start_server(self.handle, "127.0.0.1", port)

    async def send(self, w, code: int, ctype: str, body: bytes, extra_cookie: Optional[str] = None) -> None:
        ck = f"\r\nSet-Cookie: {extra_cookie}" if extra_cookie else ""
        w.write((f"HTTP/1.1 {code} X\r\nContent-Type: {ctype}\r\nContent-Length: {len(body)}{ck}\r\n"
                 f"Cache-Control: no-store\r\nConnection: close\r\n\r\n").encode() + body)
        await w.drain()

    async def send_json(self, w, obj, code: int = 200) -> None:
        await self.send(w, code, "application/json", json.dumps(obj, ensure_ascii=False).encode())

    async def handle(self, r, w) -> None:
        parsed = False                                    # درخواست کامل خوانده شد؟ (برای تصمیم‌گیری درباره‌ی پاسخ خطا)
        try:
            head = await asyncio.wait_for(r.readuntil(b"\r\n\r\n"), 5)
            lines = head.decode("latin-1").split("\r\n")
            method, path, _ = lines[0].split(" ", 2)
            h = {k.strip().lower(): v.strip() for k, v in (ln.split(":", 1) for ln in lines[1:] if ":" in ln)}
            n = int(h.get("content-length", "0") or 0)
            if n > 262144:
                await self.send(w, 413, "text/plain", b"too large")
                return
            body = await asyncio.wait_for(r.readexactly(n), 5) if n else b""
            host = h.get("host", "")
            parsed = True
            gui = bool(getattr(self.m, "gui", False))
            if not host_ok(host) or not origin_ok(h.get("origin", "")):
                await self.send(w, 403, "text/plain", b"forbidden")
            elif self.pin and not self.session_ok(h):
                if method == "POST" and path == "/api/pin" and h.get("x-sb") == "1":
                    if self.check_pin(h, body):
                        await self.send(w, 200, "application/json",
                                        json.dumps({"ok": True}).encode(),
                                        extra_cookie=getattr(self, "_cookie", None))
                    else:
                        await self.send_json(w, {"error": "pin"}, 401)
                else:
                    await self.send_json(w, {"locked": True}, 401)
            elif method == "GET":
                if path == "/":
                    if self.pin and not self.session_ok(h):
                        lock = ("<!doctype html><meta charset='utf-8'><title>SmartBypass — قفل</title>"
                                "<body style='background:#0B1220;color:#cfe3ff;font-family:sans-serif;display:grid;"
                                "place-items:center;height:100vh;margin:0'><form method='POST' action='/api/pin' "
                                "onsubmit=\"fetch(this.action,{method:'POST',headers:{'x-sb':'1','content-type':'application/json'},"
                                "body:JSON.stringify({pin:this.p.value})}).then(r=>r.ok?location.reload():alert('رمز نادرست'));return false\">"
                                "<input name='p' type='password' placeholder='رمز پنل' style='padding:12px;border-radius:10px;"
                                "border:1px solid #2a3a55;background:#101a2e;color:#e8f1ff' autofocus>"
                                "<button style='padding:12px 18px;border-radius:10px;border:0;background:#5CC8FF;color:#06121f'>ورود</button></form>")
                        await self.send(w, 401, "text/html; charset=utf-8", lock.encode())
                    else:
                        await self.send(w, 200, "text/html; charset=utf-8", PAGE.encode())
                elif path == "/api/status":
                    await self.send_json(w, self.m.status())
                elif gui and path == "/api/lanqr":
                    # این یکی GET هم می‌دهد (اطلاعات اشتراک LAN) تا درخواست اشتباه ۴۰۴ نشود
                    try:
                        code, obj = await self.m.api("lanqr", {})
                    except Exception:
                        code, obj = 500, {"error": "internal"}
                    await self.send_json(w, obj, code)
                elif gui and path == "/api/crashlog":
                    try:
                        txt = (HOME / "crash.txt").read_text(encoding="utf-8", errors="ignore")
                    except OSError:
                        txt = ""
                    await self.send_json(w, {"report": txt[-20000:]})
                elif gui and path == "/api/nt":          # نام قدیمیِ /api/status در بعضی کلاینت‌ها
                    await self.send_json(w, self.m.status())
                elif gui and path == "/api/stats":
                    await self.send_json(w, self.m.stats_report())
                elif gui and path == "/api/settings":
                    await self.send_json(w, {"settings": self.m.get_settings()})
                elif gui and path == "/api/mine":
                    await self.send_json(w, self.m.mine_list())
                elif path.startswith("/api/history/"):
                    span = {"1h": 3600, "6h": 21600, "24h": 86400}.get(path.rsplit("/", 1)[1])
                    if span is None:
                        await self.send(w, 404, "text/plain", b"not found")
                    else:
                        await self.send_json(w, HIST.query(span))
                else:
                    await self.send_json(w, {"error": "not_found"}, 404)
            elif method == "POST":
                if h.get("x-sb") != "1":
                    await self.send(w, 403, "text/plain", b"forbidden")
                elif path == "/api/doctorweb":                 # «دکتر وب»: تعمیر کامل شبکه با یک کلیک
                    if not getattr(self, "_dw_busy", False):
                        self._dw_busy = True

                        async def _dw():
                            try:
                                await arun(doctor_web, lambda m: log(m))
                            except Exception as e:
                                log_exc("دکتر وب", e)
                            finally:
                                self._dw_busy = False
                        asyncio.ensure_future(_dw())
                    await self.send_json(w, {"ok": True, "busy": True})
                elif path in ("/api/switch", "/api/rescan"):
                    self.m.spawn(self.m.manual_switch() if path == "/api/switch" else getattr(self.m, "rescan", self.m.scan)(6))
                    await self.send_json(w, {"ok": True})
                elif gui and path == "/api/nt":          # نام قدیمیِ /api/status؛ پنل با POST صدا می‌زند
                    await self.send_json(w, self.m.status())
                elif gui and path.startswith("/api/"):
                    try:
                        data = json.loads(body or b"{}")
                        if not isinstance(data, dict):
                            raise ValueError
                    except ValueError:
                        await self.send_json(w, {"error": "bad_json"}, 400)
                    else:
                        code, obj = await self.m.api(path[5:], data)
                        await self.send_json(w, obj, code)
                else:
                    await self.send(w, 404, "text/plain", b"not found")
            else:
                await self.send(w, 404, "text/plain", b"not found")
        except Exception as e:
            # قطع اتصال/تایم‌اوت کلاینت عادی است؛ اما خطای واقعیِ برنامه نباید «بی‌جواب» بماند (مرورگر فقط ERR_EMPTY_RESPONSE می‌دید)
            if parsed and not isinstance(e, (ConnectionError, asyncio.TimeoutError, asyncio.IncompleteReadError)):
                log(f"⚠ خطای داخلی پنل: {type(e).__name__}")
                try:
                    await self.send_json(w, {"error": "internal error"}, 500)
                except Exception:
                    pass
        finally:
            try:
                w.close()
            except Exception:
                pass


# --------------------------------------------------------------------------- #
#  Tor مستقل از v2ray (پل‌های obfs4 / snowflake / webtunnel)
# --------------------------------------------------------------------------- #
TOR_TRANSPORTS = ("obfs4", "snowflake", "webtunnel")
TOR_HOME = HOME / "tor"
TOR_BRIDGE_TTL = 6 * 3600.0          # هر ۶ ساعت پل‌های تازه گرفته می‌شوند
TOR_BAD_TTL = 1800.0                 # پل خراب ۳۰ دقیقه کنار گذاشته می‌شود
TOR_BRIDGE_API = "https://bridges.torproject.org/bridges?transport={t}"
TOR_DIST = "https://dist.torproject.org/torbrowser/"
# خط پیش‌فرض رسمی snowflake (سند پروژه‌ی snowflake؛ از BridgeDB پل snowflake داده نمی‌شود
# و کلاینت snowflake تنظیمات پیش‌فرض broker خودش را دارد)
BUILTIN_SNOWFLAKE = ["snowflake 192.0.2.3:1"]
TOR_PT_BIN = {
    "obfs4": ("lyrebird", "obfs4proxy", "obfs4proxy.exe", "lyrebird.exe"),
    "snowflake": ("snowflake-client", "snowflake-client.exe"),
    "webtunnel": ("webtunnel-client", "webtunnel-client.exe"),
}


def sanitize_bridge_line(line: str) -> Optional[str]:
    """پاک‌سازی و اعتبارسنجی یک خط پل. ورودی نامعتبر None برمی‌گرداند.

    این تابع مانع تزریق دستور torrc از طریق خط پل (کاراکتر کنترلی، نقل‌قول،
    خط جدید و ...) می‌شود؛ خروجی فقط از الگوی «transport addr:port [fp] K=V...» پیروی می‌کند.
    """
    if not line:
        return None
    s = line.strip()
    if s.lower().startswith("bridge "):
        s = s[7:]
    s = " ".join(s.split())
    if not s or any(ord(c) < 0x20 or c in "\"'" for c in s):
        return None
    parts = s.split(" ")
    transport = parts[0].lower()
    if transport != "vanilla" and transport not in TOR_TRANSPORTS:
        return None
    if len(parts) < 2:
        return None
    addrport = parts[1]
    m = re.match(r"^(?:\[[0-9a-fA-F:.]+\]|\d{1,3}(?:\.\d{1,3}){3}|[A-Za-z0-9._-]+):(\d{1,5})$",
                 addrport)
    if not m or not (1 <= int(m.group(1)) <= 65535):
        return None
    out = [parts[0], addrport]
    if transport == "vanilla":
        # فینگ‌پرینت اختیاری (۴۰ رقم هگز)
        for p in parts[2:]:
            if re.fullmatch(r"[0-9a-fA-F]{40}", p):
                out.append(p.upper())
            else:
                return None
        return " ".join(out)
    for p in parts[2:]:
        if re.fullmatch(r"[0-9a-fA-F]{40}", p):
            out.append(p.upper())
            continue
        kv = re.fullmatch(r"([A-Za-z][A-Za-z0-9_-]{0,63})=([!-~]{0,512})", p)
        if not kv:
            return None
        out.append(p)
    return " ".join(out)


def parse_bridge_line(line: str) -> Optional[dict]:
    s = sanitize_bridge_line(line)
    if not s:
        return None
    parts = s.split(" ")
    addrport = parts[1]
    if addrport.startswith("["):
        addr, port = addrport[1:addrport.index("]")], addrport[addrport.index("]:") + 2:]
    else:
        addr, _, port = addrport.rpartition(":")
    params = {}
    fp = ""
    for p in parts[2:]:
        if re.fullmatch(r"[0-9a-fA-F]{40}", p):
            fp = p
            continue
        k, _, v = p.partition("=")
        params[k] = v
    return {"transport": parts[0].lower(), "addr": addr, "port": int(port),
            "params": params, "fingerprint": fp, "line": s}


def parse_bridgedb_html(body: str) -> list:
    """استخراج خطوط پل از پاسخ HTML سرویس bridges.torproject.org."""
    m = re.search(r'id="bridgelines"[^>]*>(.*?)</div>', body, re.S)
    if not m:
        return []
    inner = html.unescape(m.group(1))
    out = []
    for chunk in inner.split("<br"):
        chunk = re.sub(r"^/?>?\s*", "", chunk).strip()
        s = sanitize_bridge_line(chunk)
        if s:
            out.append(s)
    return out


def find_tor_bin(a=None) -> Optional[str]:
    exe = "tor.exe" if os.name == "nt" else "tor"
    cands = []
    if a is not None and getattr(a, "tor_path", None):
        cands.append(a.tor_path)
    cands += [str(TOR_HOME / "tor" / exe), str(TOR_HOME / exe), exe]
    if os.name == "nt":
        pf = os.environ.get("ProgramFiles", r"C:\Program Files")
        pf86 = os.environ.get("ProgramFiles(x86)", pf)
        cands += [rf"{pf}\Tor Browser\Tor\{exe}", rf"{pf86}\Tor Browser\Tor\{exe}"]
    else:
        cands += [str(HOME / ".local" / exe),
                  "/Applications/Tor Browser.app/Contents/MacOS/Tor/tor",
                  "/usr/bin/tor", "/usr/local/bin/tor"]
    for c in cands:
        p = c if os.path.isabs(c) else shutil.which(c)
        if p and os.path.isfile(p) and os.access(p, os.X_OK):
            return p
    return None


def find_transport_bin(transport: str, tor_path: Optional[str] = None) -> Optional[str]:
    """مسیر باینری پلاگین ترنسپورت (lyrebird/obfs4proxy، snowflake-client، webtunnel-client)."""
    names = TOR_PT_BIN.get(transport, ())
    roots = [str(TOR_HOME / "pt"), str(TOR_HOME / "tor" / "pluggable_transports"), str(TOR_HOME)]
    if tor_path:
        roots.append(str(Path(tor_path).parent / "pluggable_transports"))
    if os.name == "nt":
        pf = os.environ.get("ProgramFiles", r"C:\Program Files")
        roots += [rf"{pf}\Tor Browser\Tor\PluggableTransports"]
    else:
        roots += [str(HOME / ".local"), "/Applications/Tor Browser.app/Contents/MacOS/Tor/PluggableTransports"]
    for root in roots:
        for n in names:
            p = Path(root) / n
            if p.is_file() and os.access(p, os.X_OK):
                return str(p)
    for n in names:  # PATH
        p = shutil.which(n)
        if p:
            return p
    return None


def build_torrc(cfg: dict) -> str:
    """ساخت متن torrc. تابع خالص است و در تست‌ها بررسی می‌شود.

    cfg: {socks_port, control_port, data_dir, log_file, bridges (list),
          transports (dict transport->bin path), virtual_addr_network?}
    """
    lines = [
        f"SocksPort {cfg['socks_port']}",
        f"ControlPort {cfg['control_port']}",
        f"DataDirectory {cfg['data_dir']}",
        f"Log notice file {cfg['log_file']}",
        "SafeLogging 1",
        "ClientOnly 1",
        "NumEntryGuards 8",
        "EnforceDistinctSubnets 1",
        "ConnectionPadding 1",
        "CookieAuthentication 1",
    ]
    bridges = cfg.get("bridges") or []
    transports = cfg.get("transports") or {}
    for t in TOR_TRANSPORTS:
        if t in transports:
            lines.append(f"ClientTransportPlugin {t} exec {transports[t]}")
    if bridges:
        lines.append("UseBridges 1")
        lines += [f"Bridge {b}" for b in bridges]
    else:
        lines.append("UseBridges 0")
    return "\n".join(lines) + "\n"


def load_bridge_store() -> dict:
    try:
        d = json.loads((TOR_HOME / "bridges.json").read_text(encoding="utf-8"))
        if isinstance(d, dict) and d.get("v") == 2:
            return d
    except (OSError, ValueError):
        pass
    return {"v": 2, "bridges": {}}


def save_bridge_store(store: dict) -> None:
    try:
        TOR_HOME.mkdir(parents=True, exist_ok=True)
        atomic_write(TOR_HOME / "bridges.json",
                     json.dumps(store, ensure_ascii=False, sort_keys=True).encode("utf-8"))
    except OSError as e:
        log_exc("save_bridge_store", e)


def pick_bridges(store: dict, transport: str, k: int = 3, now: Optional[float] = None) -> list:
    """انتخاب k پل سالم برای یک ترنسپورت؛ پل خراب تا TOR_BAD_TTL کنار گذاشته می‌شود."""
    now = time.time() if now is None else now
    recs = store["bridges"].get(transport, {})
    good = [(r.get("fail", 0.0), ln) for ln, r in recs.items()
            if r.get("fail", 0.0) == 0.0 or now - r["fail"] > TOR_BAD_TTL]
    good.sort()  # قدیمی‌ترین خطای شکسته اول
    return [ln for _, ln in good[:max(1, k)]]


def mark_bridge(store: dict, line: str, ok: bool, now: Optional[float] = None) -> None:
    info = parse_bridge_line(line)
    if not info:
        return
    t = info["transport"]
    now = time.time() if now is None else now
    recs = store["bridges"].setdefault(t, {})
    r = recs.setdefault(line, {"ok": 0.0, "fail": 0.0, "fails": 0})
    if ok:
        r.update(ok=now, fails=0)
    else:
        r["fails"] = int(r.get("fails", 0)) + 1
        r["fail"] = now
    recs[line] = r


def bridge_store_age(store: dict) -> float:
    ts = [r.get("ok", 0.0) for recs in store["bridges"].values() for r in recs.values()]
    return time.time() - max(ts) if ts else float("inf")


class TorManager:
    """مدیر فرآیند tor کاملاً مستقل از v2ray/Xray: پل، torrc، بوت‌استرپ و پایداری.

    - پل‌های obfs4 و webtunnel را خودکار از BridgeDB می‌گیرد؛ snowflake خط پیش‌فرض
      رسمی خودش را دارد (کلاینت broker پیش‌فرض دارد).
    - اگر بوت‌استرپ نشد، پل‌های مصرف‌شده علامت خراب می‌خورند و پل تازه گرفته
      و دوباره تلاش می‌شود (حداکثر ۳ بار).
    - در حین کار هر TOR_BRIDGE_TTL فهرست پل‌ها تازه می‌شود.
    """

    def __init__(self, a=None, socks_port: int = 9150, control_port: int = 9151,
                 proxy_port: Optional[int] = None):
        self.a = a
        self.socks_port = socks_port
        self.control_port = control_port
        self.proxy_port = proxy_port  # برای گرفتن پل از پشت فیلتر (Xray/V2Ray)
        if a is not None:
            if getattr(a, "tor_socks_port", None):
                self.socks_port = a.tor_socks_port
            if getattr(a, "tor_control_port", None):
                self.control_port = a.tor_control_port
        self.tor_path = find_tor_bin(a)
        self.wanted = getattr(a, "tor_transport", "auto") if a is not None else "auto"
        self.proc: Optional[subprocess.Popen] = None
        self.torrc: Optional[str] = None
        self.logf: Optional[str] = None
        self.state = "off"          # off / starting / running / failed
        self.bootstrap = 0
        self.tor_retries = 0                   # تلاش‌های مجدد پس از خرابی پل
        self.tor_discarded = 0                 # پل‌های کنارگذاشته‌شده
        self.tor_bridges_used = 0
        self.tor_bridge_src = ""               # منبع آخرین پل‌های دریافتی
        self.last_err = ""
        self.started_at = 0.0
        self.refresh_at = 0.0
        self.fail_streak = 0

    # ---------- پل‌ها ----------
    def _transports(self) -> list:
        ts = []
        for t in TOR_TRANSPORTS:
            if find_transport_bin(t, self.tor_path):
                ts.append(t)
        if self.wanted in TOR_TRANSPORTS:
            return [self.wanted] if self.wanted in ts else []
        return ts  # auto

    async def fetch_bridges(self, store: dict, transports: list) -> int:
        """گرفتن پل تازه از BridgeDB (مستقیم، و اگر شد از پشت پروکسی خود برنامه)."""
        got = 0
        for t in transports:
            urls = [TOR_BRIDGE_API.format(t=t)] if t != "snowflake" else []
            for url in urls:
                for pp in (None, self.proxy_port):
                    if pp == 0:
                        continue
                    try:
                        r = await arun(http_get, url, pp, 12.0, True, 1 << 20)
                        lines = parse_bridgedb_html(r.body.decode("utf-8", "ignore") if r else "")
                        for ln in lines:
                            if ln not in store["bridges"].get(t, {}):
                                store["bridges"].setdefault(t, {})[ln] = {"ok": 0.0, "fail": 0.0, "fails": 0}
                                got += 1
                        if lines:
                            break
                    except Exception as e:
                        log_exc("fetch_bridges", e)
        if "snowflake" in transports:
            recs = store["bridges"].setdefault("snowflake", {})
            for ln in BUILTIN_SNOWFLAKE:
                if ln not in recs:
                    recs[ln] = {"ok": 0.0, "fail": 0.0, "fails": 0}
                    got += 1
        if got:
            save_bridge_store(store)
        return got

    def _load_user_bridges(self, store: dict) -> int:
        """پل‌های دستی کاربر (--tor-bridges-file) اضافه می‌شوند و هرگز حذف نمی‌شوند."""
        n = 0
        path = getattr(self.a, "tor_bridges_file", None) if self.a is not None else None
        if not path:
            return 0
        try:
            for raw in Path(path).read_text(encoding="utf-8", errors="ignore").splitlines():
                s = sanitize_bridge_line(raw)
                if not s:
                    continue
                t = s.split(" ", 1)[0].lower()
                if t not in store["bridges"]:
                    store["bridges"][t] = {}
                if s not in store["bridges"][t]:
                    store["bridges"][t][s] = {"ok": 0.0, "fail": 0.0, "fails": 0, "manual": True}
                    n += 1
        except OSError as e:
            log_exc("load_user_bridges", e)
        return n

    async def ensure_bridges(self, store: dict, transports: list) -> list:
        """فهرست پل قابل‌استفاده؛ در صورت خالی بودن یا کهنگی، تازه می‌گیرد."""
        self._load_user_bridges(store)
        usable = {t: pick_bridges(store, t, 4) for t in transports}
        stale = bridge_store_age(store) > TOR_BRIDGE_TTL
        if not any(usable.values()) or stale:
            got = await self.fetch_bridges(store, transports)
            if got:
                log(f"Tor: {got} پل تازه گرفته شد")
            usable = {t: pick_bridges(store, t, 4) for t in transports}
        if not any(usable.values()):
            # بن‌بست ممنوع: همه‌ی پل‌ها تازه خطا خورده‌اند؛ کم‌خطاترین‌ها دوباره امتحان
            # می‌شوند (وگرنه یک تلاش ناموفق، ترنسپورت را ۳۰ دقیقه از کار می‌انداخت).
            for t in transports:
                recs = store["bridges"].get(t, {})
                by_fail = sorted(recs.items(), key=lambda kv: (kv[1].get("fails", 0), kv[1].get("fail", 0.0)))
                usable[t] = [ln for ln, _ in by_fail[:2]]
        save_bridge_store(store)
        return usable

    # ---------- torrc ----------
    def _write_torrc(self, bridges: list) -> tuple:
        d = TOR_HOME / "run"
        d.mkdir(parents=True, exist_ok=True)
        dd = d / "data"
        dd.mkdir(exist_ok=True)
        lf = d / "tor.log"
        cfg = {"socks_port": self.socks_port, "control_port": self.control_port,
               "data_dir": str(dd), "log_file": str(lf), "bridges": bridges,
               "transports": {t: find_transport_bin(t, self.tor_path) for t in TOR_TRANSPORTS}}
        cfg["transports"] = {t: p for t, p in cfg["transports"].items() if p}
        txt = build_torrc(cfg)
        self.torrc = str(d / "torrc")
        self.logf = str(lf)
        atomic_write(self.torrc, txt.encode("utf-8"))
        return self.torrc, bridges

    # ---------- چرخه‌ی حیات ----------
    async def _bootstrap_wait(self, proc, deadline: float) -> bool:
        """انتظار برای Bootstrapped 100% از روی لاگ اعلان tor."""
        pos = 0
        while time.time() < deadline:
            if proc.poll() is not None:
                self.last_err = f"tor خروج غیرمنتظره (کد {proc.returncode})"
                return False
            try:
                with open(self.logf, "r", encoding="utf-8", errors="ignore") as f:
                    f.seek(pos)
                    for ln in f:
                        m = re.search(r"Bootstrapped (\d+)%", ln)
                        if m:
                            self.bootstrap = int(m.group(1))
                    pos = f.tell()
            except OSError:
                pass
            if self.bootstrap >= 100:
                return True
            await asyncio.sleep(0.5)
        self.last_err = f"بوت‌استرپ در {self.bootstrap}% متوقف شد"
        return False

    async def _one_attempt(self, store: dict, transports: list) -> bool:
        usable = await self.ensure_bridges(store, transports)
        used: list = []
        for t in transports:                       # راند-رابین بین ترنسپورت‌ها
            used += [b for b in usable.get(t, [])[:2]]
        if not used:
            self.last_err = "هیچ پل قابل‌استفاده‌ای نیست"
            return False
        rc, _ = self._write_torrc(used[:6])
        self.tor_bridges_used = len(used[:6])
        self.tor_bridge_src = ", ".join(sorted({ln.split(" ")[1] for ln in used[:6]}))[:60]
        kw = {"creationflags": 0x08000000} if os.name == "nt" else {}
        env = dict(os.environ)
        if self.tor_path and Path(self.tor_path).parent.name == "tor":
            env["LD_LIBRARY_PATH"] = str(Path(self.tor_path).parent)  # کتابخانه‌های باندل
        try:
            self.proc = subprocess.Popen([self.tor_path, "-f", rc], stdin=subprocess.DEVNULL,
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                         env=env, **kw)
        except OSError as e:
            self.last_err = f"اجرای tor ناموفق: {e}"
            return False
        _PIDS.add(self.proc.pid)
        ok = await self._bootstrap_wait(self.proc, time.time() + 120.0)
        if not ok:
            await self.stop()
            for ln in used:                        # همه‌ی پل‌های این تلاش خراب‌اند
                mark_bridge(store, ln, False)
            save_bridge_store(store)
            self.tor_discarded += len(used)
            return False
        save_bridge_store(store)
        return True

    async def start(self) -> bool:
        if not self.tor_path:
            self.last_err = "tor پیدا نشد؛ با --install-tor نصبش کنید یا --tor-path بدهید"
            return False
        store = load_bridge_store()
        transports = self._transports()
        if not transports:
            self.last_err = ("باینری ترنسپورت پیدا نشد (obfs4/snowflake/webtunnel)؛ "
                             "با --install-tor نصبش کنید")
            return False
        self.state = "starting"
        for attempt in range(3):
            if await self._one_attempt(store, transports):
                self.state = "running"
                self.started_at = time.time()
                self.refresh_at = time.time() + TOR_BRIDGE_TTL
                log(f"Tor: متصل شد (پل {self.transport_used()}) — SOCKS 127.0.0.1:{self.socks_port}")
                if attempt:
                    self.tor_retries += attempt
                self.fail_streak = 0
                return True
            log(f"Tor: تلاش {attempt + 1}/3 ناموفق — {self.last_err}")
        self.fail_streak = getattr(self, "fail_streak", 0) + 1
        if self.fail_streak >= 2 and self.wanted != "auto":
            log(f"Tor: ترنسپورت {self.wanted} پشت‌سره شکست خورد؛ برگشت به auto برای یافتن بهترین ترنسپورت")
            self.wanted = "auto"
            cfg = load_config()
            cfg["tor_transport"] = "auto"
            save_config(cfg)
            self.fail_streak = 0
        self.state = "failed"
        return False

    def transport_used(self) -> str:
        try:
            txt = Path(self.torrc).read_text(encoding="utf-8") if self.torrc else ""
        except OSError:
            return ""
        for ln in txt.splitlines():
            if ln.startswith("Bridge "):
                return ln.split(" ", 2)[1]
        return "vanilla"

    async def run_forever(self) -> None:
        """شروع، تازه‌سازی دوره‌ای پل‌ها و راه‌اندازی دوباره اگر tor افتاد."""
        while not STOP.is_set():
            try:
                if self.state not in ("running",) or (self.proc and self.proc.poll() is not None):
                    if self.state == "running":
                        log("Tor: فرآیند قطع شد؛ راه‌اندازی دوباره")
                    self.state = "off"
                    if not await self.start():
                        await asyncio.sleep(20.0)
                        continue
                if time.time() >= self.refresh_at:
                    store = load_bridge_store()
                    transports = self._transports()
                    got = await self.fetch_bridges(store, transports)
                    self.refresh_at = time.time() + TOR_BRIDGE_TTL
                    if got:
                        log(f"Tor: {got} پل تازه (نگه‌داری دوره‌ای)")
            except asyncio.CancelledError:
                break
            except Exception as e:
                log_exc("tor_run_forever", e)
                await asyncio.sleep(10.0)
            await asyncio.sleep(5.0)

    async def stop(self) -> None:
        p = self.proc
        try:
            if p is not None and p.poll() is None:
                try:
                    p.terminate()
                except OSError:
                    pass
                for _ in range(30):
                    if p.poll() is not None:
                        break
                    await asyncio.sleep(0.1)
        finally:
            if p is not None:
                if p.poll() is None:
                    _kill_pid(p.pid)
                _PIDS.discard(p.pid)
            self.proc = None
            if self.state != "failed":
                self.state = "off"
            self.bootstrap = 0

    def status(self) -> dict:
        return {
            "state": self.state,
            "bootstrap": self.bootstrap,
            "socks_port": self.socks_port,
            "control_port": self.control_port,
            "transport": self.transport_used() if self.state == "running" else "",
            "tor": self.tor_path or "",
            "uptime": int(time.time() - self.started_at) if self.state == "running" else 0,
            "last_err": self.last_err,
            "running": self.state == "running",
            "refresh_in": max(0, int(getattr(self, "refresh_at", 0) - time.time())) if self.state == "running" and getattr(self, "refresh_at", 0) else 0,
            "bridges": self.tor_bridges_used,
            "discarded": self.tor_discarded,
            "retries": self.tor_retries,
            "bridge_src": self.tor_bridge_src,
        }


# --------------------------------------------------------------------------- #
#  نصب Tor و ترنسپورت‌ها (--install-tor)
# --------------------------------------------------------------------------- #
def tor_platform_slug() -> str:
    m = platform.machine().lower()
    arm = m in ("arm64", "aarch64")
    if os.name == "nt":
        return "windows-i686" if "86" in m and not arm else "windows-x86_64"
    if sys.platform == "darwin":
        return "macos-aarch64" if arm else "macos-x86_64"
    return "linux-aarch64" if arm else "linux-x86_64"


def latest_tor_version() -> Optional[str]:
    r = http_get(TOR_DIST, None, 15.0, True, 1 << 20)
    if not r or not (200 <= r.status < 300):
        return None
    vers = re.findall(r'href="(\d+\.\d+(?:\.\d+)+)/"', r.body.decode("utf-8", "ignore"))
    if not vers:
        return None
    return max(vers, key=lambda v: tuple(map(int, v.split("."))))


def _go_build_pt(repo: str, sub: str, out: str) -> Optional[str]:
    """ساخت کلاینت ترنسپورت از سورس رسمی با Go. مسیر باینری یا None."""
    go = shutil.which("go")
    if not go:
        return None
    tmp = tempfile.mkdtemp(prefix="sb_pt_")
    try:
        if subprocess.run(["git", "clone", "-q", "--depth", "1", repo, tmp], timeout=180).returncode != 0:
            return None
        src = os.path.join(tmp, sub) if sub else tmp
        os.makedirs(out, exist_ok=True)
        binp = os.path.join(out, "snowflake-client" if "snowflake" in repo else "webtunnel-client")
        if subprocess.run([go, "build", "-o", binp, "."], cwd=src, timeout=600,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode != 0:
            return None
        return binp
    except (OSError, subprocess.SubprocessError):
        return None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def install_tor() -> Optional[str]:
    """دانلود Tor Expert Bundle رسمی + ترنسپورت‌های obfs4/snowflake/webtunnel.

    باندل: tor + lyrebird(obfs4). snowflake و webtunnel در باندل نیستند و اگر
    Go موجود باشد از سورس رسمی‌شان ساخته می‌شوند (اختیاری؛ نبودشان خطا نیست).
    """
    if os.name == "nt" and not shutil.which("tar"):
        log("Tor: برای استخراج در ویندوز به tar (ویندوز ۱۰+) یا 7-Zip نیاز است")
    ver = latest_tor_version()
    if not ver:
        log("Tor: دریافت فهرست نسخه‌های dist.torproject.org ناموفق بود")
        return None
    slug = tor_platform_slug()
    name = f"tor-expert-bundle-{slug}-{ver}.tar.gz"
    url = TOR_DIST + ver + "/" + name
    r = http_get(url, None, 120.0, True, 64 << 20)
    if not r or not (200 <= r.status < 300) or r.nbytes < 1 << 20:
        log(f"Tor: دانلود {url} ناموفق بود")
        return None
    TOR_HOME.mkdir(parents=True, exist_ok=True)
    tgz = TOR_HOME / name
    atomic_write(tgz, r.body)
    try:
        with tarfile.open(tgz, "r:gz") as tf:
            tf.extractall(TOR_HOME)                                   # noqa: S202 - آرشیو رسمی torproject
    except (tarfile.TarError, OSError) as e:
        log_exc("install_tor", e)
        return None
    finally:
        try:
            tgz.unlink()
        except OSError:
            pass
    # چیدمان: tor/tor(.exe)، tor/pluggable_transports/*، data/*
    exe = "tor.exe" if os.name == "nt" else "tor"
    torp = TOR_HOME / "tor" / exe
    if not torp.is_file():
        log(f"Tor: پس از استخراج، {torp} پیدا نشد")
        return None
    if os.name != "nt":
        for p in (TOR_HOME / "tor").rglob("*"):
            if p.is_file():
                try:
                    p.chmod(0o755)
                except OSError:
                    pass
    pt_dir = TOR_HOME / "pt"
    pt_dir.mkdir(exist_ok=True)
    if (TOR_HOME / "tor" / "pluggable_transports").is_dir():
        for p in (TOR_HOME / "tor" / "pluggable_transports").iterdir():
            if p.is_file():
                shutil.copy2(p, pt_dir / p.name)
                if os.name != "nt":
                    (pt_dir / p.name).chmod(0o755)
    built = []
    for repo, sub in (
        ("https://git.torproject.org/pluggable-transports/snowflake.git", "client"),
        ("https://gitlab.torproject.org/tpo/anti-censorship/pluggable-transports/webtunnel.git", "main/client"),
    ):
        bp = _go_build_pt(repo, sub, str(pt_dir))
        built.append(bp)
        log(f"Tor: ساخت {'snowflake-client' if 'snowflake' in repo else 'webtunnel-client'}: "
            + ("انجام شد" if bp else "ناموفق (اختیاری)"))
    atomic_write(TOR_HOME / "tor-version", f"{ver}\n".encode("utf-8"))
    log(f"Tor: نسخه‌ی {ver} نصب شد ({slug}) — obfs4: بله، "
        f"snowflake: {'بله' if built[0] else 'خیر'}، webtunnel: {'بله' if built[1] else 'خیر'}")
    return str(torp)


# --------------------------------------------------------------------------- #
#  مدیر اصلی
# --------------------------------------------------------------------------- #
class Bypass:
    def __init__(self, a, xray: str):
        self.a, self.xray = a, xray
        self.pool: dict = {}
        self.bad: dict = {}
        self.active: Optional[Backend] = None
        self.standbys: list = []             # آماده‌باش‌ها، بهترین اول
        self.exit: dict = {}
        self.switches = 0
        self.t0 = time.time()
        self.last_scan = 0.0
        self.dead: dict = {}                 # key -> (زمان، تعداد دفعات دورریخته‌شدن)
        self.closed = False                  # بعد از shutdown(): هیچ پروسه‌ی جدیدی شروع نمی‌شود
        self.know = Knowledge()
        self.health = NetHealth()
        self.empty_rounds = 0                # دورهای پیاپیِ بدون یافتن کانفیگ (برای عقب‌نشینی)
        self.plain_probes = 0                # سهمیه‌ی کاوشِ «بدون فرگمنت» حتی وقتی روی این شبکه بی‌امید به نظر می‌رسد
        self.caps: dict = {}
        self.singbox: Optional[str] = None
        self.singbox_tried = False
        self.scan_errors = 0                 # اسکن‌های پیاپی که با خطای غیرمنتظره تمام شدند
        self.tor: Optional[TorManager] = None  # شبکه‌ی Tor مستقل از v2ray
        self.src_stats: dict = {}             # سورس -> [تعداد تست‌شده، تعداد سالم]
        self.eff_min_speed: Optional[float] = None   # حالت کاهش‌یافته: آستانه‌ی سرعتِ موقتاً پایین‌تر
        self.scan_fail_streak = 0
        self.clean: list = []                # [(ip, rtt)] آی‌پی‌های کلودفلرِ پاسخ‌گو
        self.clean_ts = 0.0
        self.clean_hits: dict = {}           # ip -> تعداد کانفیگی که با آن زنده شد
        self.clean_fail: dict = {}
        self.clean_budget = 30
        self.clean_lock = asyncio.Lock()      # نمونه‌گیری آی‌پی تمیز هم‌زمان فقط یک‌بار (لاگ واقعی: ۵ بار در ۳ ثانیه)
        self.dns_warned: set = set()
        self.doh_count = 0
        self.last_recheck = time.time()
        self.recheck_busy = False
        self.last_leak = time.time()           # آزمون نشت دوره‌ای
        self.leak_summary = ""
        self.last_save = time.time()
        self.last_mine = time.time()
        self.last_switch = 0.0
        self.pinned: Optional[str] = None          # کلید کانفیگی که کاربر دستی انتخاب کرده؛ تا وقتی سالم است ارتقای خودکار جایش را نمی‌گیرد
        self.use_lock = asyncio.Lock()
        self.scan_lock = asyncio.Lock()
        self.canary_lock = asyncio.Lock()
        self.standby_lock = asyncio.Lock()
        self.sem = asyncio.Semaphore(a.workers)
        self.sem_prio = asyncio.Semaphore(PRIO_SLOTS)
        self.routing = "off"
        self.kick = asyncio.Event()      # بیدار کردن فوری مانیتور
        self.frag_budget = 40            # سقف تلاش مجدد با فرگمنت در هر اسکن
        dd = [] if a.no_direct_ir else ["domain:ir"] + ["domain:" + d for d in BUILTIN_IR_DOMAINS]
        for d in a.direct_domain or []:
            d = d.strip()
            if d:
                dd.append(d if ":" in d else "domain:" + d)
        def _doms(lst):
            out = []
            for d in lst or []:
                d = str(d).strip()
                if d:
                    out.append(d if ":" in d else "domain:" + d)
            return out
        self.tun: Optional[TunProc] = None
        self.tun_state, self.tun_last = "off", 0.0
        self.ks_state = "off"
        global PROFILE
        PROFILE = getattr(a, "profile", "balanced") if getattr(a, "profile", "balanced") in PROFILES else "balanced"
        _NOTIFY["on"] = bool(getattr(a, "notify", True))
        self.src_fetch: dict = {}              # سورس -> {ok, fail, streak, n, t, skip}
        self.sub_info: dict = {}               # آدرس ساب -> {ok, n, t}
        self.sub_keys: dict = {}               # آدرس ساب -> مجموعه‌ی کلیدهای آخرین دریافت
        self.opts = {"routing": True, "direct_domains": dd, "doh": a.doh,
                     "app_proxy": [str(x) for x in (getattr(a, "app_proxy", None) or [])],
                     "app_direct": [str(x) for x in (getattr(a, "app_direct", None) or [])],
                     "block_domains": _doms(getattr(a, "block_domain", None)),
                     "proxy_domains": _doms(getattr(a, "proxy_domain", None)),
                     "block_ads": bool(getattr(a, "block_ads", False)),
                     "paranoid": PROFILE == "paranoid"}
        self.switch_times: collections.deque = collections.deque(maxlen=50)
        self.hedge_events: collections.deque = collections.deque(maxlen=200)
        self.last_reason, self.last_switch_wall, self._last_hedge_log = "", 0.0, 0.0
        self.http_relay = Relay("http", self.route, self.kick.set, self.alt, self.on_hedge)
        self.socks_relay = Relay("socks", self.route, self.kick.set, self.alt, self.on_hedge)
        self.lan_relays: list = []
        self.lan_state, self.lan_ports = "off", (0, 0)
        if getattr(self.a, "lan_share", False) and lan_password_ok(getattr(self.a, "lan_password", "")):
            for kind in ("http", "socks"):
                r = Relay(kind, self.route, self.kick.set, self.alt, self.on_hedge)
                r.host, r.auth = "0.0.0.0", (LAN_USER, self.a.lan_password)
                self.lan_relays.append(r)
        self.dash = Dash(self)
        self.rate_down = self.rate_up = 0.0
        self.tasks: set = set()

    # ---------- کمکی ----------
    def spawn(self, coro) -> None:
        """زمان‌بندی یک coroutine؛ حتی از بسترِ همگامِ بدون event loop (تست، callback) خطا نمی‌دهد:
        روی loop اصلی زمان‌بندی می‌شود و اگر loop وجود نداشت، coroutine بسته می‌شود."""
        try:
            t = asyncio.ensure_future(coro)
        except RuntimeError:
            loop = getattr(self, "loop", None)
            if loop is not None and loop.is_running():
                t = asyncio.run_coroutine_threadsafe(coro, loop)
            else:
                coro.close()
                return
        self.tasks.add(t)
        t.add_done_callback(self.tasks.discard)

    @property
    def standby(self) -> Optional[Backend]:
        """بهترین آماده‌باشِ زنده (برای مسیریابی اضطراری، نمایش و مقایسه)."""
        for b in self.standbys:
            if b.alive():
                return b
        return None

    def backends(self) -> list:
        """فعال + همه‌ی آماده‌باش‌ها (هر پروسه‌ای که باید نگه داشته/بسته شود)."""
        return [b for b in (self.active, *self.standbys) if b is not None]

    def standby_target(self) -> int:
        if getattr(self.a, "no_standby", False):
            return 0
        return max(1, min(4, int(getattr(self.a, "standby_count", 2) or 1)))

    @staticmethod
    def quality(lat, sp) -> float:
        """کیفیت = سرعت، با جریمه‌ی تأخیر (همان فرمول امتیاز رکورد)."""
        return (sp or 0.0) / (1.0 + (lat or 1000.0) / 500.0)

    def rank_of(self, node: Node, lat, sp) -> tuple:
        """کلید مرتب‌سازی (بزرگ‌تر = بهتر): کانفیگ شخصیِ سالم همیشه جلوتر، بعد کیفیت."""
        mine_ok = bool(node.mine and (sp or 0.0) >= self.min_speed())
        return (1 if mine_ok else 0, self.quality(lat, sp))

    def sort_standbys(self) -> None:
        self.standbys.sort(key=lambda b: self.rank_of(b.node, b.lat, b.speed), reverse=True)

    def drop_standby(self, be: Backend) -> None:
        if be in self.standbys:
            self.standbys.remove(be)

    def add_standby(self, be: Backend) -> None:
        """کانفیگ سالمی را (مثلاً فعالِ قبلی بعد از ارتقا) به‌عنوان آماده‌باش نگه می‌دارد؛ ظرفیت پر بود، بدترین بسته می‌شود."""
        if be is self.active or be in self.standbys:
            return
        cap = self.standby_target()
        if cap <= 0 or self.closed:
            self.spawn(self.retire(be, 90))
            return
        self.standbys.append(be)
        self.sort_standbys()
        while len(self.standbys) > cap:
            self.spawn(self.retire(self.standbys.pop(), 90))

    def should_upgrade(self, act: Backend, lat, sp, node: Node) -> bool:
        """آیا آماده‌باشی با این اندازه‌گیری باید جای فعال را بگیرد؟"""
        if not lat or not sp:
            return False
        ms = self.min_speed()
        if node.mine and not act.node.mine and sp >= ms:
            return True                                   # سرور شخصی بر کانفیگ عمومی ترجیح دارد
        if act.node.mine and not node.mine and (act.speed or 0.0) >= ms:
            return False                                  # فعالِ شخصیِ سالم را با عمومی عوض نکن
        return self.quality(lat, sp) > self.quality(act.lat, act.speed or 0.5) * UPGRADE_GAIN

    def route(self) -> Optional[Backend]:
        """اتصال جدید به Xray فعال می‌رود؛ اگر مرده بود موقتاً به آماده‌باش."""
        a = self.active
        if a is not None and a.alive():
            return a
        self.kick.set()   # فعال مرده است: مانیتور همین الان بیدار شود
        s = self.standby
        if s is not None and s.alive():
            return s
        return None

    def recent_stalls(self) -> int:
        return self.http_relay.recent_stalls() + self.socks_relay.recent_stalls()

    def alt(self, be) -> Optional[Backend]:
        """کانفیگ زنده‌ی دیگری که اتصال گیرکرده روی آن تکرار شود."""
        for b in self.backends():
            if b is not be and b.alive():
                return b
        return None

    def on_hedge(self, be, target: str) -> None:
        now = time.time()
        self.hedge_events.append((now, be, target))
        if now - self._last_hedge_log > 5:
            self._last_hedge_log = now
            log(f"↪ اتصال به {target[:40]} روی کانفیگ دیگر تکرار شد (کانفیگ فعلی جواب نداد)")
        if be is self.active and self.hedge_hosts(be) >= 3:
            self.kick.set()

    def hedge_hosts(self, be, window: float = 60.0) -> int:
        now = time.time()
        return len({t for ts, b, t in self.hedge_events if b is be and now - ts < window})

    def passive_ttfb(self, be, window: float = 60.0):
        """میانه‌ی تأخیر واقعی (ثانیه) اتصال‌های کاربر روی این بک‌اند + تعداد نمونه."""
        now = time.time()
        xs = sorted(v for r in (self.http_relay, self.socks_relay) for ts, b, v in r.ttfbs
                    if b is be and now - ts < window)
        return (xs[len(xs) // 2] if xs else None), len(xs)

    def passive_slow(self, be) -> bool:
        med, n = self.passive_ttfb(be)
        return n >= 5 and med is not None and med * 1000 > self.a.max_latency

    def lat_reason(self, lat, act) -> str:
        if lat is not None and lat > self.a.max_latency:
            return f"تأخیر بالا ({lat:.0f}ms)"
        med, _ = self.passive_ttfb(act)
        return f"تأخیر واقعی اتصال‌ها بالاست ({(med or 0) * 1000:.0f}ms)"

    def recent_switches(self, window: float = 300.0) -> int:
        now = time.time()
        return sum(1 for t in self.switch_times if now - t < window)

    def make_proc(self, n: Node, http_port: int, socks_port: Optional[int] = None, opts: Optional[dict] = None):
        if n.engine == "singbox":
            return SingboxProc(self.singbox or "sing-box", n, http_port, socks_port, opts)
        return XrayProc(self.xray, n, http_port, socks_port, opts)

    def live_http_port(self) -> Optional[int]:
        """پورت HTTP رله‌ی خودمان، اگر یک کانفیگ فعالِ زنده داریم (برای دانلود از سایت‌های فیلترشده)."""
        act = self.active
        return self.a.http_port if (act is not None and act.alive() and self.http_relay.server is not None) else None

    async def try_install_singbox(self) -> None:
        if self.singbox or self.singbox_tried or getattr(self.a, "singbox", "auto") == "off":
            return
        self.singbox_tried = True
        try:
            self.singbox = await ensure_singbox(self.a, proxy_port=self.live_http_port())
            log(f"sing-box آماده است: {self.singbox}")
        except EngineError as e:
            log(f"⚠ Hysteria2/TUIC غیرفعال ماند: {e}")

    def supported(self, n: Node) -> bool:
        """آیا موتورِ نصب‌شده ترنسپورت/امنیتِ این رکورد را می‌فهمد؟ (Xray: از تشخیص قابلیت‌ها؛ sing-box: وجود هسته)"""
        if n.engine == "singbox":
            if not self.singbox:
                return False
            return not n.insecure or bool(getattr(self.a, "insecure_ok", False))
        ss = n.outbound.get("streamSettings") or {}
        net, sec = ss.get("network", "tcp"), ss.get("security", "none")
        return self.caps.get(net, True) and self.caps.get(sec, True)

    async def apply_caps(self, xray: str) -> None:
        global DEFAULT_FP
        self.caps = await arun(get_caps, xray)
        bad = sorted(k for k, v in self.caps.items() if not v)
        if bad:
            log(f"⚠ این نسخه‌ی Xray این قابلیت‌ها را نمی‌فهمد: {', '.join(bad)} "
                f"(رکوردهای وابسته کنار گذاشته می‌شوند؛ برای به‌روزرسانی: --update-xray)")
        if not self.caps.get("utls", True):
            DEFAULT_FP = "none"
        if not self.caps.get("fragment", True) and self.a.fragment != "off":
            self.a.fragment = "off"

    def min_speed(self) -> float:
        return self.eff_min_speed if self.eff_min_speed is not None else self.a.min_speed

    def src_bonus(self, src: str) -> float:
        """سورسی که بازدهی‌اش خوب بوده جلوتر، سورسِ بی‌بازده عقب‌تر (لگاریتمِ نسبت به ۵٪؛ حداکثر ±۲)."""
        t, g = _pair(self.src_stats.get(src), (0.0, 0.0))     # هر طولِ ذخیره‌شده‌ای (۲، ۳، …) بی‌خطر خوانده می‌شود
        if t < 60:
            return 0.0
        return max(-2.0, min(2.0, math.log(((g + 1) / (t + 2)) / 0.05)))

    def prior_score(self, n: Node) -> float:
        """رتبه‌ی پیش از تست: دانش ثابت + آنچه روی همین شبکه یاد گرفته‌ایم + بازدهی سورس."""
        try:
            return prior(n) + 0.5 * self.know.learned(n) + self.src_bonus(n.src)
        except Exception as e:                  # آمارِ یادگیری‌شده‌ی خراب نباید رتبه‌بندی (و کل اسکن) را از کار بیندازد
            if not getattr(self, "_prior_warned", False):
                self._prior_warned = True
                log_exc("رتبه‌بندی کاندیدها (از آمار صرف‌نظر شد)", e)
            return prior(n)

    def scan_gap(self) -> float:
        """فاصله‌ی حداقلِ اسکن؛ با هر اسکنِ بی‌نتیجه دو برابر می‌شود (۶۰ث … ۳۰دقیقه)."""
        return 60.0 * min(2 ** self.scan_fail_streak, 30)

    def diversify(self, cands: list) -> list:
        """ترجیح: میزبانِ متفاوت، بعد ترنسپورتِ (network, security) متفاوت از کانفیگ فعال؛ در هر گروه به ترتیب امتیاز."""
        act = self.active
        if act is None:
            return list(cands)
        ss = act.node.outbound.get("streamSettings") or {}
        atk = (ss.get("network"), ss.get("security"))

        def tkey(n):
            s2 = n.outbound.get("streamSettings") or {}
            return (s2.get("network"), s2.get("security"))
        return sorted(cands, key=lambda c: (c.host == act.node.host, tkey(c) == atk))

    def on_network_change(self, nid: str) -> None:
        log(f"🔀 شبکه عوض شد ({self.know.cur} → {nid})؛ آمار یادگیری‌شده‌ی این شبکه فعال شد و رکوردها بازبینی می‌شوند")
        self.know.switch(nid)
        self.health.reset()
        self.empty_rounds = 0
        self.bad.clear()
        self.eff_min_speed = None
        self.scan_fail_streak = 0
        self.last_scan = 0.0
        DNS_CACHE.clear()
        self.spawn(self.recheck(force=True))

    def better(self, lat: float, sp: float, node: Optional[Node] = None) -> bool:
        """آیا جایگزین (با این تأخیر/سرعت) واقعاً از کانفیگ فعلی بهتر است؟"""
        act = self.active
        if act is None or not act.alive():
            return True
        ms = self.min_speed()
        if node is not None and node.mine and not act.node.mine and sp >= ms:
            return True                 # سرور شخصی همیشه بر کانفیگ عمومی ترجیح دارد
        cur_sp = act.speed or 0.0
        if sp >= ms and cur_sp < ms:
            return True
        if sp >= max(ms, cur_sp * 1.25):
            return True
        return bool(lat and act.lat and lat < act.lat * 0.7 and sp >= ms * 0.5)

    def node_table(self, limit: int = 60) -> list:
        """جدول رکوردهای انبار برای پنل (بدون اطلاعات محرمانه؛ میزبان رکوردهای شخصی پنهان است)."""
        now = time.time()
        act, sbk = self.active, {b.node.key for b in self.standbys if b.alive()}
        rows = []
        for n in self.pool.values():
            role = "active" if act and act.node.key == n.key else ("standby" if n.key in sbk else "")
            proto = n.outbound["protocol"]
            rows.append({"name": f"🔒 {proto}" if n.mine else n.name[:40], "proto": proto, "engine": n.engine,
                         "host": "" if n.mine else n.host[:40], "port": n.port, "ms": n.latency or None,
                         "mbps": n.speed or None, "ok": n.ok, "fails": n.fails, "mine": n.mine, "frag": int(n.frag or 0),
                         "loc": "" if n.mine else (n.loc or ""),
                         "role": role, "age": (now - n.tested_at) if n.tested_at else None, "score": round(n.score(), 2),
                         "key": n.key, "pinned": self.pinned == n.key})
        rows.sort(key=lambda r: ({"active": 0, "standby": 1}.get(r["role"], 2), -r["score"]))
        return rows[:limit]

    @staticmethod
    def backend_info(b: "Backend") -> dict:
        """خلاصه‌ی یک بک‌اند برای پنل (نام/کشورِ کانفیگ شخصی پنهان می‌ماند)."""
        n = b.node
        proto = n.outbound["protocol"]
        return {"name": f"🔒 {proto}" if n.mine else n.name[:50], "loc": "" if n.mine else (n.loc or ""),
                "proto": proto, "engine": n.engine, "frag": int(n.frag or 0), "mine": n.mine,
                "ms": b.lat or None, "mbps": b.speed or None}

    def status(self) -> dict:
        be = self.active
        return {
            "active": self.backend_info(be) if be is not None and be.alive() else None,
            "standbys": [self.backend_info(b) for b in self.standbys if b.alive()],
            "connected": bool(be and be.alive()),
            "node": be.node.name[:50] if be else "", "bytes_down": self.http_relay.down + self.socks_relay.down + sum(r.down for r in self.lan_relays),
            "bytes_up": self.http_relay.up + self.socks_relay.up + sum(r.up for r in self.lan_relays), "lan": self.lan_info(),
            "version": VERSION, "routing": self.routing, "degraded": self.eff_min_speed is not None, "wins": {k: int(round(v)) for k, v in self.know.wins().items() if v >= 0.5},
            "net": self.health.info(sum(1 for n in self.pool.values() if n.ok >= 2)), "hedges": self.http_relay.hedges + self.socks_relay.hedges,
            "ports": {"http": self.a.http_port, "socks": self.a.socks_port},
            "ttfb": (lambda m: m[0] * 1000 if m[0] is not None and m[1] >= 3 else None)(self.passive_ttfb(be)) if be else None, "last_reason": self.last_reason,
            "last_ago": (time.time() - self.last_switch_wall) if self.last_switch_wall else None, "proto": be.node.outbound["protocol"] if be else "", "frag": bool(be and be.node.frag),
            "latency": be.lat if be else None, "speed": be.speed if be else None,
            "exit_ip": self.exit.get("ip", ""), "exit_loc": self.exit.get("loc", ""),
            "down_mbps": self.rate_down, "up_mbps": self.rate_up,
            "conns": sum(b.conns for b in self.backends()),
            "stalls": self.recent_stalls(),
            "standby": " · ".join(b.node.name[:28] for b in self.standbys if b.alive()),
            "tun": self.tun_state,
            "killswitch": self.ks_state,
            "tor": self.tor.status() if self.tor is not None else None,
            "switches": self.switches, "uptime": time.time() - self.t0,
            "pool": len(self.pool), "dead": len(self.dead), "nodes": self.node_table(),
            "sources": self.sources_health(), "subs": self.subs_info(),
            "verified": sum(1 for n in self.pool.values() if time.time() - n.tested_at < 1800), "pinned": self.pinned or "",
            "log": list(LOGS)[-40:],
        }

    async def add_mine(self) -> None:
        """کانفیگ‌های شخصی (--mine / --mine-sub) را به انبار اضافه می‌کند؛ ذخیره‌ی دائمی نمی‌شوند و هرگز دورریخته نمی‌شوند.
        ساب‌ها هر ~۳۰ دقیقه تازه می‌شوند (اول با فیلترشکن فعال، بعد مستقیم)؛ کانفیگی که از ساب حذف شده، دیگر «شخصی» نیست."""
        uris = list(getattr(self.a, "mine", None) or [])
        manual = {n.key for n in (parse_any(u) for u in uris) if n}
        px = self.active.http_port if self.active and self.active.alive() else None
        for src in getattr(self.a, "mine_sub", None) or []:
            got, ok = [], False
            for rt in ([px] if px else []) + [None]:
                r = await arun(http_get, src, rt, 20.0, True, 5 << 20)
                if 200 <= r.status < 300 and r.body:
                    got = extract_uris(r.body.decode("utf-8", "ignore"))
                    ok = bool(got)
                    if ok:
                        break
            info = self.sub_info.setdefault(src, {"ok": False, "n": 0, "t": 0.0, "fails": 0})
            if ok:
                keys = {n.key for n in (parse_any(u) for u in got) if n}
                for k in self.sub_keys.get(src, set()) - keys - manual:
                    n_ = self.pool.get(k)
                    if n_ is not None and n_.mine:
                        n_.mine = False
                self.sub_keys[src] = keys
                info.update(ok=True, n=len(got), t=time.time(), fails=0)
                uris += got
            else:
                info.update(ok=False, t=time.time(), fails=info.get("fails", 0) + 1)
                log(f"⚠ ساب شخصی دریافت نشد ({mask_uri(src)[:50]})؛ همان کانفیگ‌های قبلی می‌مانند")
        added = 0
        for u in uris:
            n = parse_any(u)
            if n is None:
                continue
            old = self.pool.get(n.key)
            if old is not None:
                n.speed, n.latency = old.speed, old.latency
            n.mine = True
            n.ok = max(n.ok, 3)
            self.pool[n.key] = n
            self.dead.pop(n.key, None)
            self.bad.pop(n.key, None)
            added += 1
        if uris:
            log(f"🔒 {added} از {len(uris)} کانفیگ شخصی بارگذاری شد (اولویت بالا، هرگز دورریخته نمی‌شوند)")

    async def setup_routing(self) -> None:
        if self.a.no_direct_ir:
            self.routing = "off"
            log("مسیریابی: سایت‌های ایرانی هم از فیلترشکن می‌روند (--no-direct-ir)")
            return
        d = await ensure_geo(self.xray)
        if d:
            want_ads = self.opts.get("block_ads")
            probe = dict(self.opts, geo=True, asset_dir=d, block_ads=False)
            if await arun(validate_geo, self.xray, probe):
                self.opts.update(geo=True, asset_dir=d, block_ads=False)
                if want_ads:                      # برچسب تبلیغات ممکن است در این geosite نباشد: جدا اعتبارسنجی می‌شود
                    if await arun(validate_geo, self.xray, dict(probe, block_ads=True)):
                        self.opts["block_ads"] = True
                        log("🚫 مسدودسازی تبلیغات و ردیاب‌ها فعال شد")
                    else:
                        log("⚠ فایل geosite برچسب تبلیغات را ندارد؛ مسدودسازی تبلیغات فعال نشد")
        self.routing = "geo" if self.opts.get("geo") else "list"
        log("مسیریابی: سایت‌ها و IPهای ایرانی مستقیم (geosite + geoip + .ir + فهرست داخلی)"
            if self.routing == "geo" else
            "مسیریابی: فقط .ir و فهرست داخلی مستقیم (فایل geo معتبر پیدا نشد)")

    # ---------- کش ----------
    def load_cache(self) -> None:
        """هر بخش از کش جداگانه و با اعتبارسنجیِ ساختار خوانده می‌شود: یک رکوردِ خراب/قدیمی فقط خودش کنار گذاشته می‌شود
        (قبلاً یک ورودیِ نامنتظره بقیه‌ی کش را بی‌صدا رها می‌کرد یا بعداً موتور را با ValueError می‌انداخت)."""
        try:
            d = json.loads(CACHE.read_text())
        except Exception:
            return
        if not isinstance(d, dict):
            return
        now = time.time()

        def section(name: str, fn) -> None:
            try:
                fn()
            except Exception as e:
                log(f"⚠ بخش «{name}» کش خوانده نشد و کنار گذاشته شد: {type(e).__name__}: {e}")

        def load_pool() -> None:
            for it in d.get("pool", []):
                try:
                    last_ok = it.get("last_ok", it.get("ts", 0))
                    if now - last_ok > 14 * 86400 or it.get("streak", 0) >= 2:
                        continue                       # قدیمی یا در حال خراب شدن: نگه نمی‌داریم
                    n = parse_any(it["uri"])
                    if n and not n.mine and unsafe_host(n.host):
                        n = None                               # کشِ نسخه‌های قبلی هم پاکسازی شود
                    if n:
                        n.speed, n.latency = it.get("speed", 0), it.get("latency", 0)
                        n.strikes, n.frag = it.get("strikes", 0), int(it.get("frag", 0) or 0)
                        if now - it.get("ip_ts", 0) < IP_TTL and it.get("ip"):
                            n.ip, n.ip_ts = it["ip"], it["ip_ts"]
                        n.ok = it.get("ok", 1 if n.speed > 0 else 0)
                        n.fails, n.streak, n.last_ok = it.get("fails", 0), it.get("streak", 0), last_ok
                        self.pool[n.key] = n
                except Exception:
                    continue                           # فقط همین رکورد

        def load_dead() -> None:
            for k, v in d.get("dead", {}).items():
                t_, c_ = _pair(v)
                if now - t_ < self.dead_ttl(int(c_)):
                    self.dead[k] = (t_, int(c_))

        def load_bad() -> None:
            for k, ts in d.get("bad", {}).items():
                if isinstance(ts, (int, float)) and now - ts < BAD_TTL:
                    self.bad[k] = float(ts)

        def load_src() -> None:
            out = {}
            for k, v in d.get("src", {}).items():
                t_, g_ = _pair(v, (-1.0, -1.0))        # طولِ ۲ یا بیشتر پذیرفته؛ فقط دو عددِ اول
                if t_ >= 0:
                    out[k] = [int(t_), int(g_)]
            self.src_stats = out

        def load_know() -> None:
            out: dict = {}
            for net, tab in d.get("know", {}).items():
                if not isinstance(tab, dict):
                    continue
                clean_tab = {}
                for bucket, v in tab.items():
                    a_, b_ = _pair(v, (-1.0, -1.0))
                    if a_ < 0:
                        continue
                    try:
                        ts = float(v[2]) if len(v) > 2 else 0.0
                    except Exception:
                        ts = 0.0
                    clean_tab[bucket] = [a_, b_, ts]
                out[net] = clean_tab
            self.know.nets = out
            self.know.switch(self.know.cur)

        def load_clean() -> None:
            self.clean = []
            for e in d.get("clean", []):
                if isinstance(e, (list, tuple)) and len(e) >= 2 and isinstance(e[0], str) and isinstance(e[1], (int, float)):
                    self.clean.append((e[0], float(e[1])))
            self.clean_ts = os.path.getmtime(CACHE) if self.clean else 0.0
            self.clean_hits = {k: int(v) for k, v in d.get("clean_hits", {}).items()}

        section("انبار", load_pool)
        section("دورریخته‌ها", load_dead)
        section("موقت", load_bad)
        section("آمار سورس‌ها", load_src)
        section("آمار یادگیری", load_know)
        section("آی‌پی تمیز", load_clean)
        for k in [k for k in self.pool if self.is_dead(k)]:
            self.pool.pop(k, None)
        if self.pool or self.dead:
            log(f"انبار: {len(self.pool)} رکورد خوب نگهداری‌شده، {len(self.dead)} رکورد بی‌فایده‌ی شناخته‌شده")

    def save_cache(self) -> None:
        try:
            HOME.mkdir(parents=True, exist_ok=True)
            now = time.time()
            self.dead = {k: v for k, v in self.dead.items() if now - v[0] < self.dead_ttl(v[1])}   # حافظه در اجرای طولانی رشد نکند
            self.bad = {k: t for k, t in self.bad.items() if now - t < BAD_TTL * 6}
            for be in self.backends():
                if be.alive():
                    be.node.latency = be.lat or be.node.latency
                    be.node.speed = be.speed or be.node.speed
                    be.node.last_ok = now
            keep = [n for n in self.pool.values() if n.streak < 2 and n.ok > 0 and not n.mine and now - n.last_ok < 14 * 86400]
            best = sorted(keep, key=lambda n: -n.score())[: self.a.store_max]
            dead = sorted(((k, v) for k, v in self.dead.items() if now - v[0] < self.dead_ttl(v[1])),
                          key=lambda kv: -kv[1][0])[:5000]
            atomic_write(CACHE, json.dumps({
                "pool": [{"uri": n.uri, "speed": n.speed, "latency": n.latency, "ts": n.last_ok,
                          "strikes": n.strikes, "frag": n.frag, "ok": n.ok, "fails": n.fails,
                          "streak": n.streak, "last_ok": n.last_ok, "ip": n.ip, "ip_ts": n.ip_ts} for n in best],
                "know": dict(list(self.know.nets.items())[-5:]),
                "src": self.src_stats,
                "clean": [[ip, r] for ip, r in self.clean],
                "clean_hits": self.clean_hits,
                "dead": {k: [v[0], v[1]] for k, v in dead},
                "bad": {k: t for k, t in self.bad.items() if now - t < BAD_TTL},
            }), 0o600)
        except Exception:
            pass

    # ---------- دریافت و اسکن ----------
    def subs_info(self) -> list:
        return [{"src": mask_uri(u)[:70], "ok": bool(v.get("ok")), "n": v.get("n", 0),
                 "age": int(time.time() - v["t"]) if v.get("t") else None} for u, v in self.sub_info.items()]

    def src_weak(self, src: str) -> bool:
        """سورسی که بعد از تست کافی (≥۳۰) کمتر از ۲٪ کانفیگ سالم داده."""
        t, g = _pair(self.src_stats.get(src), (0.0, 0.0))
        return t >= 30 and g / t < 0.02

    def src_skip(self, src: str, now: Optional[float] = None) -> bool:
        """ارزیابی خودکار سورس: سورسِ خراب (چند بار پیاپی دریافت‌نشده) یا ضعیف تا زمانِ عقب‌نشینی کنار می‌ماند و بعد دوباره امتحان می‌شود."""
        now = now or time.time()
        f = self.src_fetch.get(src)
        return bool(f and f.get("skip", 0) > now)

    def src_note(self, src: str, n: int) -> None:
        now = time.time()
        f = self.src_fetch.setdefault(src, {"ok": 0, "fail": 0, "streak": 0, "n": 0, "t": 0.0, "skip": 0.0})
        f["t"] = now
        if n > 0:
            f.update(ok=f["ok"] + 1, streak=0, n=n, skip=0.0)
            if self.src_weak(src):                   # دریافت می‌شود ولی بازدهی ندارد: ۶ ساعت کنار، سپس یک فرصت دوباره
                f["skip"] = now + SRC_WEAK_WAIT
        else:
            f["fail"] += 1
            f["streak"] += 1
            # سقفِ شمارشِ شکست: سورسِ «موقتاً خراب» نباید برای همیشه قفل شود (SRC_FAIL_CAP بار بعد از ۶ بار، دوباره از ۱۵ دقیقه)
            n_ = min(f["streak"], SRC_FAIL_CAP)
            f["skip"] = now + min(SRC_FAIL_MAX, SRC_FAIL_BASE * 2 ** (n_ - 1))

    def sources_health(self) -> list:
        now = time.time()
        out = []
        for src in (getattr(self.a, "source", None) or []):
            f = self.src_fetch.get(src, {})
            t, g = _pair(self.src_stats.get(src), (0.0, 0.0))
            st = "new"
            if f:
                st = "skip" if self.src_skip(src, now) else ("weak" if self.src_weak(src) else ("fail" if f.get("streak") else "ok"))
            out.append({"src": mask_uri(src)[:70], "state": st, "n": f.get("n", 0), "tested": int(t), "good": int(g),
                        "age": int(now - f["t"]) if f.get("t") else None,
                        "wait": int(max(0, f.get("skip", 0) - now))})
        return out

    async def fetch_sources(self) -> list:
        px = self.active.http_port if self.active and self.active.alive() else None
        routes = ([px] if px else []) + [None]
        srcs = [s_ for s_ in self.a.source if not self.src_skip(s_)]
        if not srcs:                                 # همه در عقب‌نشینی‌اند: بی‌منبع نمانیم، همه را امتحان کن
            srcs = list(self.a.source)
            for s_ in srcs:
                if s_ in self.src_fetch:
                    self.src_fetch[s_]["skip"] = 0.0
        elif len(srcs) < len(self.a.source):
            log(f"ℹ {len(self.a.source) - len(srcs)} سورسِ خراب/ضعیف موقتاً کنار گذاشته شد (دوباره امتحان می‌شود)")
        # سورسِ در عقب‌نشینی را هر ۱۰ دقیقه یک بار دوباره امتحان کن؛ وگرنه کانفیگ تازه‌ی سورسی که موقتاً
        # خطا داده هیچ‌وقت دیده نمی‌شود. (اگر همه در عقب‌نشینی باشند، بالا همه‌شان امتحان می‌شوند.)
        now_ = time.time()
        retry = [s_ for s_ in self.a.source
                 if s_ not in srcs and now_ - self.src_fetch.get(s_, {}).get("t", 0.0) >= SRC_RETRY_WINDOW]
        if retry:
            for s_ in retry:
                self.src_fetch[s_]["skip"] = 0.0
            srcs = list(dict.fromkeys(list(srcs) + retry))
            log(f"ℹ {len(retry)} سورسِ در عقب‌نشینی دوباره امتحان می‌شود (شاید کانفیگ تازه آورده باشد)")

        async def one(src):
            for u in mirrors(src):
                for rt in routes:
                    r = await arun(http_get, u, rt, 25.0, True, 40 << 20)
                    if 200 <= r.status < 300 and r.body:
                        got = [(x, src) for x in extract_uris(r.body.decode("utf-8", "ignore"))]
                        if got:                      # متن خالی/صفحه‌ی خطا («بدون کانفیگ») موفق حساب نشود
                            self.src_note(src, len(got))
                            return got
            self.src_note(src, 0)
            return []

        res = await asyncio.gather(*(one(s_) for s_ in srcs))
        return [p for r in res for p in r]

    async def _test_once(self, n: Node, frag: int, lat_timeout: float = 6.0):
        ok, stage = await self._test_once_inner(n, frag, lat_timeout)
        n.last_stage = stage
        return ok, stage

    async def _test_once_inner(self, n: Node, frag: int, lat_timeout: float = 6.0):
        """تست کامل روی پورت موقت: تأخیر → IP/کشور + سایت فیلترشده → سرعت. خروجی: (موفق؟، مرحله‌ی شکست)"""
        n.frag = frag
        if getattr(self.a, "dns_guard", True):
            await self.resolve_node(n)
        port = free_port()
        px = self.make_proc(n, port)
        try:
            if not await px.start():
                return False, "start"
            lat = await arun(latency_probe, port, URL_204, lat_timeout)
            if lat is None:
                return False, "lat"
            if lat > self.a.max_latency:
                return False, "slow"
            info, reach = await asyncio.gather(arun(exit_info, port), arun(reach_ok, port, self.a.check_url))
            if not info or info.get("loc") == "IR" or not reach:
                return False, "geo"
            sp = await arun(speed_test, port, SPEED_BYTES_SCAN, SPEED_TIMEOUT)
            n.m_lat, n.m_sp, n.loc = lat, sp, info.get("loc", "")
            if sp < self.min_speed():
                return False, "speed"
            n.tested_at = time.time()
            return True, ""
        finally:
            await px.stop()

    async def test_node(self, n: Node) -> bool:
        fresh = n.ok == 0
        ok, strat = await self._test_node(n)
        degraded = self.health.degraded()
        for b in features(n):
            if ok or not degraded:              # در قطعیِ شبکه، شکست‌ها به حسابِ «ویژگیِ کانفیگ» نوشته نمی‌شود
                self.know.add(b, ok)            # نرخ موفقیتِ هر ویژگی روی این شبکه
        if ok and fresh and strat:
            self.know.add_win(strat)            # کدام راهبرد برای رکوردِ تازه برنده شد
        return ok

    async def _test_node(self, n: Node):
        """-> (موفق؟، راهبرد). ترتیب: پروفایل فرگمنتِ قبلاً موفق → بدون فرگمنت (اگر روی این شبکه بی‌امید نیست) →
        پروفایل‌های فرگمنت به ترتیب بُرد‌های این شبکه → آی‌پی تمیز (فقط کانفیگ‌های پشت کلودفلر)."""
        mode, elig = self.a.fragment, fragment_ok(n)
        nprof = len(FRAG_PROFILES) - 1
        wins = self.know.wins()
        order = sorted(range(1, nprof + 1), key=lambda p: -wins.get(f"frag{p}", 0))
        tried: set = set()
        if elig and mode != "off" and n.frag:
            tried.add(int(n.frag))
            ok, _ = await self._test_once(n, int(n.frag))
            if ok:
                return True, f"frag{int(n.frag)}"
        if mode == "on" and elig:
            for p in order:
                if p in tried:
                    continue
                ok, _ = await self._test_once(n, p)
                if ok:
                    return True, f"frag{p}"
            n.frag = 0
            return False, ""
        skip_plain = elig and mode == "auto" and self.know.plain_hopeless()
        if skip_plain and self.plain_probes > 0:
            self.plain_probes -= 1             # کاوش: شاید فیلتر شل شده یا شبکه عوض شده باشد (وگرنه برای همیشه روی فرگمنت می‌مانیم)
            skip_plain = False
        if not skip_plain:
            ok, stage = await self._test_once(n, 0)
            if ok:
                return True, "plain"
            n.frag = 0
            if stage != "lat":
                return False, ""
        if elig and mode == "auto" and (skip_plain or self.frag_budget > 0):
            if not skip_plain:
                self.frag_budget -= 1
            for p in order:
                if p in tried:
                    continue
                ok, st = await self._test_once(n, p, 4.0)
                if ok:
                    return True, f"frag{p}"
                if st != "lat":
                    break
            n.frag = 0
        if getattr(self.a, "clean_ip", True) and cf_fronted(n) and self.clean_budget > 0:
            self.clean_budget -= 1
            prev = (n.ip, n.ip_ts)
            for ip in await self.clean_candidates(3):
                n.ip, n.ip_ts = ip, time.time()
                ok, _ = await self._test_once(n, 0, 4.0)
                if ok:
                    self.clean_hits[ip] = self.clean_hits.get(ip, 0) + 1
                    log(f"  ☁ آی‌پی تمیز برای {n.name[:24]}: {ip}")
                    return True, "clean"
                self.clean_fail[ip] = self.clean_fail.get(ip, 0) + 1
            n.ip, n.ip_ts = prev
        return False, ""

    async def scan(self, stop_after: int, force: bool = False) -> list:
        async with self.scan_lock:
            if getattr(self.a, "only_mine", False):
                log("حالت فقط-شخصی: اسکن سورس‌های عمومی خاموش است")
                return []
            if self.health.blackout:
                # شبکه مختل است: اسکنِ ۸۰۰ کانفیگ فقط باتری و ترافیک می‌سوزاند و انبار را آلوده می‌کند. فقط سلامتِ شبکه را می‌سنجیم.
                if not (force or self.health.probe_due()):
                    return []
                if not await self.canary():
                    return []
            log("🔍 در حال اسکن کانفیگ‌ها ...")
            self.frag_budget = 40
            self.clean_budget = 30
            self.plain_probes = 6              # کاوش: «بدون فرگمنت» حتی اگر روی این شبکه بی‌امید به نظر برسد، چند بار امتحان شود
            if not await local_ok():
                log("اینترنت محلی قطع است؛ اسکن را رد می‌کنم (رکوردها دورریخته نمی‌شوند)")
                return []
            uris = await self.fetch_sources()
            now, seen, nodes, skipped = time.time(), set(), [], 0
            unsupported = unsafe = 0
            if (self.singbox is None and not self.singbox_tried and getattr(self.a, "singbox", "auto") == "auto"
                    and any(u.startswith(("hysteria2://", "hy2://", "tuic://")) for u, _ in uris)):
                await self.try_install_singbox()
            for u, src in uris:
                n = parse_any(u)
                if not n or n.key in seen or n.key in self.pool:
                    continue
                seen.add(n.key)
                if unsafe_host(n.host):                  # آدرس داخلی/نامعتبر در کانفیگ عمومی: اصلاً تست نمی‌شود
                    unsafe += 1
                    continue
                if not self.supported(n):
                    unsupported += 1
                    continue
                n.src = src
                if self.is_dead(n.key) or now - self.bad.get(n.key, 0) <= BAD_TTL:
                    skipped += 1
                    continue
                nodes.append(n)
            random.shuffle(nodes)
            nodes = nodes[: self.a.scan_limit]
            doh0 = self.doh_count
            log(f"{len(uris)} لینک دریافت شد؛ {len(nodes)} رکورد جدید برای تست، "
                f"{skipped} رکورد بی‌فایده‌ی قبلی رد شد"
                + (f"، {unsupported} رکورد ناسازگار با Xray نصب‌شده" if unsupported else "")
                + (f"، {unsafe} رکورد با آدرس داخلی/نامعتبر کنار گذاشته شد" if unsafe else ""))

            sem = asyncio.Semaphore(300)

            async def tp(n):
                async with sem:
                    if getattr(self.a, "dns_guard", True):
                        await self.resolve_node(n)
                    if n.engine == "singbox":
                        n.tcp = 1.0                      # QUIC/UDP: TCP-پینگ معنی ندارد
                    else:
                        n.tcp = await tcp_rtt(n.ip or n.host, n.port, 3.0) or 0.0

            await asyncio.gather(*(tp(n) for n in nodes))
            if self.doh_count - doh0 > 3:
                log(f"🧭 در مجموع DNS محلی برای {self.doh_count - doh0} دامنه جعلی/خالی بود و با DoH حل شد")
            reach = sum(1 for n in nodes if n.tcp)
            if nodes and reach >= max(3, 0.03 * len(nodes)) and await local_ok():
                dropped = 0
                for n in nodes:
                    if not n.tcp:
                        self.mark_dead(n.key)
                        dropped += 1
                if dropped:
                    log(f"{dropped} رکورد بدون پاسخ TCP دورریخته شد")
            elif nodes:
                log("پاسخ‌دهی TCP مشکوک است (شبکه؟)؛ رکوردهای بی‌پاسخ دورریخته نشدند")
            try:
                alive = sorted([n for n in nodes if n.tcp], key=lambda n: -self.prior_score(n))[: self.a.test_limit]
            except Exception as e:                  # رتبه‌بندی فقط بهینه‌سازی است؛ اگر شکست خورد ترتیبِ تصادفی (shuffle قبلی) می‌ماند
                log_exc("رتبه‌بندی (ترتیب ساده استفاده شد)", e)
                alive = [n for n in nodes if n.tcp][: self.a.test_limit]
            log(f"{len(alive)} کانفیگ به TCP پاسخ دادند؛ تست واقعی ...")

            good: list = []
            slow_seen: list = []
            stop = asyncio.Event()

            async def worker(n):
                async with self.sem:
                    if stop.is_set():
                        return
                    ok_ = await self.test_node(n)
                    if n.src:
                        st_ = self.src_stats.setdefault(n.src, [0, 0])
                        st_[0] += 1
                        st_[1] += int(ok_)
                        if st_[0] > 500:
                            st_[0], st_[1] = st_[0] // 2, st_[1] // 2
                    if ok_:
                        self.note_ok(n)
                        self.pool[n.key] = n
                        good.append(n)
                        log(f"  ✓ {n.name[:28]:28} {n.latency:5.0f}ms {n.speed:6.1f}Mbps {n.loc}"
                            + (" +frag" if n.frag else ""))
                        if len(good) >= stop_after:
                            stop.set()
                    elif n.last_stage == "speed" and n.m_sp > 0:
                        slow_seen.append(n)      # زنده ولی کند: تصمیمش تا پایان اسکن عقب می‌افتد
                    else:
                        self.note_fail(n)

            tasks = [asyncio.create_task(worker(n)) for n in alive]
            allt = asyncio.ensure_future(asyncio.gather(*tasks, return_exceptions=True))
            waiter = asyncio.create_task(stop.wait())
            await asyncio.wait({allt, waiter}, return_when=asyncio.FIRST_COMPLETED)
            for t in tasks:
                t.cancel()
            waiter.cancel()
            await allt
            await asyncio.gather(waiter, return_exceptions=True)
            if slow_seen:
                stock = [x for x in self.pool.values() if x.speed >= self.a.min_speed and not self.is_dead(x.key)]
                if not good and not stock:
                    # هیچ رکورد قابل‌قبولی نیست: «کند ولی وصل» بهتر از «بدون اتصال» است
                    best = sorted(slow_seen, key=lambda x: -x.m_sp)[:3]
                    self.eff_min_speed = max(0.1, min(self.a.min_speed, 0.6 * best[0].m_sp))
                    for x in best:
                        x.tested_at = time.time()
                        self.note_ok(x)
                        self.pool[x.key] = x
                        good.append(x)
                    slow_seen = [x for x in slow_seen if x not in best]
                    log(f"⚠ هیچ رکوردی با سرعت قابل‌قبول نبود؛ حالت کاهش‌یافته: بهترین‌های کند پذیرفته شدند "
                        f"(آستانه‌ی موقت {self.eff_min_speed:.2f}Mbps)")
                for x in slow_seen:
                    self.note_fail(x)
            if any(x.m_sp >= self.a.min_speed for x in good):
                self.scan_fail_streak = 0
            else:
                self.scan_fail_streak += 1
            self.last_scan = time.time()
            self.trim_pool()
            self.save_cache()
            log(f"اسکن تمام شد: {len(good)} رکورد سالم، انبار: {len(self.pool)}، دورریخته‌ها: {len(self.dead)}")
            return good

    # ---------- انتخاب ----------
    # ---------- DNS امن و آی‌پی تمیز ----------
    async def resolve_node(self, n: Node) -> None:
        """اگر DNS محلی برای دامنه‌ی سرور جواب خالی یا جعلی بدهد، با DoH حل می‌شود و آی‌پی در n.ip می‌ماند."""
        if is_ip(n.host):
            n.rip = n.host.strip("[]")
            return
        now = time.time()
        if n.ip and now - n.ip_ts < IP_TTL:
            n.rip = n.ip
            return
        n.ip = ""
        emb = embedded_ip(n.host)
        if emb:
            n.ip = n.rip = emb
            n.ip_ts = now
            return
        ent = DNS_CACHE.get(n.host)
        if ent and ent[0] > now:
            n.ip, n.rip = ent[1], ent[2]
            n.ip_ts = now if n.ip else 0.0
            return
        sys_ips = await arun(_system_resolve, n.host)
        good = [i for i in sys_ips if not bad_ip(i)]
        if good:
            n.rip = good[0]
            DNS_CACHE[n.host] = (now + 600, "", n.rip)
            return
        px = self.active.http_port if self.active and self.active.alive() else None
        ips = await arun(doh_resolve, n.host, px)
        if ips:
            n.ip = n.rip = ips[0]
            n.ip_ts = now
            DNS_CACHE[n.host] = (now + 600, n.ip, n.rip)
            if n.host not in self.dns_warned:
                self.dns_warned.add(n.host)
                self.doh_count += 1
                if self.doh_count <= 3:           # با لیست‌های بزرگ لاگ پر نشود؛ جمع‌بندی در پایان اسکن می‌آید
                    log(f"🧭 DNS محلی برای {n.host[:40]} جعلی/خالی بود؛ با DoH حل شد")
        else:
            DNS_CACHE[n.host] = (now + 120, "", "")

    async def refresh_clean_ips(self) -> None:
        """نمونه‌گیری تصادفی از رنج‌های کلودفلر؛ سریع‌ترین‌های پاسخ‌گوی TCP:443 نگه داشته می‌شوند."""
        nets = [ipaddress.ip_network(r) for r in CF_RANGES]
        total = sum(x.num_addresses for x in nets)
        sample: set = set()
        while len(sample) < min(80, total):
            net = random.choice(nets)
            sample.add(str(net[random.randrange(net.num_addresses)]))
        sem = asyncio.Semaphore(60)

        async def one(ip):
            async with sem:
                return ip, await tcp_rtt(ip, 443, 1.5)

        res = await asyncio.gather(*(one(ip) for ip in sample))
        self.clean = sorted([(ip, r) for ip, r in res if r], key=lambda x: x[1])[:16]
        self.clean_ts = time.time()
        log(f"☁ {len(self.clean)} آی‌پی کلودفلرِ پاسخ‌گو برای جایگزینی پیدا شد")

    def clean_stale(self) -> bool:
        # اگر هیچ آی‌پی پاسخ‌گویی پیدا نشد، تا ۵ دقیقه دوباره امتحان نمی‌کنیم (کش منفی)؛ وگرنه ۶ ساعت
        return time.time() - self.clean_ts > (6 * 3600 if self.clean else 300)

    async def clean_candidates(self, k: int) -> list:
        if self.clean_stale():
            async with self.clean_lock:
                if self.clean_stale():            # شاید کارگر قبلی همین الان انجامش داده
                    await self.refresh_clean_ips()
        rtt = dict(self.clean)
        ips = set(rtt) | set(self.clean_hits)

        def key(ip):
            return (self.clean_fail.get(ip, 0) - 3 * self.clean_hits.get(ip, 0), rtt.get(ip, 9999.0))
        return sorted(ips, key=key)[:k]

    # ---------- انبار رکوردها: نگه‌داشتن خوب‌ها، دورریختن بی‌فایده‌ها ----------
    @staticmethod
    def dead_ttl(count: int) -> float:
        return 3600.0 * min(2 ** max(count - 1, 0), 48)       # ۱ساعت، ۲، ۴، ... حداکثر ۴۸ ساعت

    def is_dead(self, key: str) -> bool:
        e = self.dead.get(key)
        return bool(e) and time.time() - e[0] < self.dead_ttl(e[1])

    def mark_dead(self, key: str) -> None:
        cnt = self.dead.get(key, (0, 0))[1]
        self.dead[key] = (time.time(), cnt + 1)
        self.pool.pop(key, None)

    def note_ok(self, n: Node) -> None:
        first = n.ok == 0
        n.ok += 1
        n.streak = 0
        n.last_ok = time.time()
        n.latency = n.m_lat if first or not n.latency else n.latency * 0.5 + n.m_lat * 0.5
        n.speed = n.m_sp if first or not n.speed else n.speed * 0.5 + n.m_sp * 0.5
        if n.ok + n.fails > 30:
            n.ok, n.fails = n.ok // 2, n.fails // 2
        self.dead.pop(n.key, None)
        self.bad.pop(n.key, None)
        self.health.observe(True, n.ok >= 2)
        self.empty_rounds = 0
        self._net_up()
        if n.m_sp >= self.a.min_speed and self.eff_min_speed is not None:
            self.eff_min_speed = None
            log("✅ رکوردِ سریع پیدا شد؛ از حالت کاهش‌یافته خارج شدیم")

    def note_fail(self, n: Node) -> bool:
        """True اگر رکورد دورریخته شد. رکوردِ بی‌سابقه یا دوبار پشت‌سرهم شکست‌خورده دور ریخته می‌شود؛
        شکست تک‌باره‌ی رکوردِ سابقه‌دار فقط کنارش می‌گذارد (شاید خطای لحظه‌ای بوده)."""
        known = n.ok >= 2                                   # قبلاً واقعاً (چند بار) کار کرده است
        self.health.observe(False, known)
        if self.health.degraded():
            self.spawn_canary()
        if n.mine:                      # سرور شخصی هرگز دور ریخته نمی‌شود؛ فقط حدود ۶۰ ثانیه کنار می‌رود
            n.fails += 1
            self.bad[n.key] = time.time() - BAD_TTL + 60
            return False
        if known and self.health.degraded():
            # همه‌ی تست‌ها هم‌زمان شکست می‌خورند (قطعی/لیست‌سفید؟): کانفیگِ سابقه‌دار را قربانی نکن؛ فقط ~۱ دقیقه کنار بگذار
            self.bad[n.key] = time.time() - BAD_TTL + 60
            return False
        n.fails += 1
        n.streak += 1
        if n.ok == 0 or n.streak >= 2:
            self.mark_dead(n.key)
            return True
        self.bad[n.key] = time.time()
        return False

    def _net_up(self) -> None:
        """هر موفقیتِ واقعی یعنی شبکه سالم است."""
        if self.health.leave():
            log("✅ شبکه برگشت؛ کانفیگ‌های نگهداری‌شده سالم مانده‌اند و دوباره استفاده می‌شوند")
            notify("SmartBypass", "شبکه برگشت")
            self.scan_fail_streak = 0
            self.last_scan = 0.0
            try:
                self.kick.set()
            except Exception:
                pass

    def spawn_canary(self) -> None:
        if self.closed or self.health.blackout or self.canary_lock.locked():
            return
        if not self.health.suspect():
            return
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return                                       # بیرون از حلقه‌ی رویداد (مثلاً ابزار/تست): بعداً مانیتور انجامش می‌دهد
        self.spawn(self.canary())

    async def canary(self) -> bool:
        """چند کانفیگِ «سابقه‌دار» را واقعاً تست می‌کند تا «قطعیِ شبکه» از «خرابیِ خودِ کانفیگ‌ها» جدا شود.
        True = شبکه سالم (یا قابل‌اثبات‌نبودنِ قطعی)، False = قطعیِ شبکه تأیید شد."""
        if self.canary_lock.locked():
            return not self.health.blackout
        async with self.canary_lock:
            if self.closed:
                return True
            act = self.active
            if act is not None and act.alive():                          # تونلِ فعال جواب می‌دهد = شبکه سالم است
                if await arun(latency_probe, act.http_port, URL_204, 6.0) is not None:
                    self.health.observe(True, True)
                    self._net_up()
                    return True
            known = sorted((n for n in self.pool.values() if n.ok >= 2 and (act is None or n.key != act.node.key)),
                           key=lambda n: -n.score())[:3]
            if not known:
                return True                                              # چیزی برای سنجیدن نیست و هیچ سابقه‌داری هم در خطر نیست
            for n in known:
                if self.closed:
                    return True
                if await self.test_node(n):
                    self.note_ok(n)                                      # note_ok خودش _net_up را صدا می‌زند
                    return True
            if self.health.enter():
                notify("SmartBypass", "شبکه مختل است (قطعی اینترنت بین‌الملل)؛ کانفیگ‌ها حفظ می‌شوند")
                log(f"⛔ شبکه مختل است: {len(known)} کانفیگِ سابقه‌دار هم هم‌زمان جواب ندادند (قطعیِ بین‌الملل/لیست‌سفید؟). "
                    f"انبار حفظ می‌شود و دور ریخته نمی‌شود؛ بررسی بعدی {fmt_wait(self.health.backoff)} دیگر")
            else:
                log(f"⛔ شبکه هنوز مختل است؛ بررسی بعدی {fmt_wait(self.health.backoff)} دیگر")
            return False

    async def rescan(self, n: int = 6) -> list:
        """اسکنِ دستیِ کاربر: اگر شبکه مختل اعلام شده، همین حالا بررسی می‌شود (نه منتظرِ عقب‌نشینی)."""
        return await self.scan(n, force=True)

    def maybe_scan(self) -> None:
        """فقط وقتی رکورد خوبِ نگهداری‌شده کم است دنبال رکورد جدید می‌گردد."""
        ex = {b.node.key for b in self.backends()}
        if getattr(self.a, "only_mine", False):
            return
        if self.scan_lock.locked() or time.time() - self.last_scan < self.scan_gap():
            return
        have = len(self.candidates(ex))
        if have >= self.a.keep_min:
            return
        self.spawn(self.scan(stop_after=max(3, self.a.keep_min - have)))

    async def recheck(self, force: bool = False) -> None:
        """بازبینی سبک رکوردهای نگهداری‌شده (بدون دانلود لیست تازه): خوب‌ها تازه می‌مانند، خراب‌ها دور ریخته می‌شوند."""
        if self.recheck_busy:
            return
        self.recheck_busy = True
        try:
            if not await local_ok() or (self.health.blackout and not force):
                return
            now = time.time()
            keep = {b.node.key for b in self.backends()}
            age = 0 if force else self.a.recheck * 60
            stale = sorted((n for n in self.pool.values() if n.key not in keep and now - n.tested_at > age),
                           key=lambda n: -n.score())[:12]
            if not stale:
                return
            res = await asyncio.gather(*(self.trial(n, False) for n in stale), return_exceptions=True)
            okn = sum(1 for r in res if isinstance(r, Node))
            log(f"🧹 بازبینی {len(stale)} رکورد نگهداری‌شده: {okn} سالم، {len(stale) - okn} کنار گذاشته/دورریخته شد")
            self.save_cache()
        finally:
            self.recheck_busy = False

    def trim_pool(self, cap: int = 200) -> None:
        if len(self.pool) <= cap:
            return
        keep = {b.node.key for b in self.backends()} | {n.key for n in self.pool.values() if n.mine}
        for n in sorted(self.pool.values(), key=lambda n: n.score())[: len(self.pool) - cap]:
            if n.key not in keep:
                self.pool.pop(n.key, None)

    def candidates(self, exclude=()) -> list:
        now = time.time()
        c = [n for n in self.pool.values()
             if n.key not in exclude and not self.is_dead(n.key) and self.supported(n)
             and now - self.bad.get(n.key, 0) > BAD_TTL * (1 + min(n.strikes, 5))]
        return sorted(c, key=lambda n: -n.score())

    async def trial(self, n: Node, prio: bool = True) -> Optional[Node]:
        """تست یک رکورد. prio=True (پیش‌فرض: انتخاب فعال/آماده‌باش) صف جدای خودش را دارد و پشت اسکنِ پس‌زمینه معطل نمی‌ماند؛
        بازبینی دوره‌ای (prio=False) در صف عادی می‌ماند."""
        if time.time() - n.tested_at < 30:   # تازه تست شده
            return n
        async with (self.sem_prio if prio else self.sem):
            ok = await self.test_node(n)
        if ok:
            self.note_ok(n)
            return n
        if not await local_ok():          # قطعی اینترنتِ خودِ ما است، نه عیبِ رکورد: دورش نریز
            return None
        self.note_fail(n)
        return None

    async def race(self, nodes: list) -> Optional[Node]:
        """چند کاندید همزمان؛ اولین موفق برنده است و بقیه لغو می‌شوند."""
        tasks = [asyncio.create_task(self.trial(n)) for n in nodes]
        pending = set(tasks)
        try:
            while pending:
                done, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
                for d in done:
                    try:
                        r = d.result()
                    except Exception:
                        r = None
                    if r:
                        return r
            return None
        finally:
            for t in tasks:
                t.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

    async def acquire(self, exclude=(), rounds: Optional[int] = None) -> Optional[Node]:
        r = 0
        while (rounds is None or r < rounds) and not self.closed:
            if self.health.blackout:                       # شبکه مختل است: کاندیدها را نسوزان؛ فقط منتظر بررسیِ بعدی بمان
                if self.health.probe_due():
                    await self.canary()
                else:
                    await asyncio.sleep(min(5.0, max(0.2, self.health.next_probe - time.time())))
                if rounds is not None:
                    r += 1
                continue
            cands = self.candidates(exclude)
            for grp in ([c for c in cands if c.mine], [c for c in cands if not c.mine]):   # شخصی‌ها اول و جدا
                for i in range(0, len(grp), RACE):
                    w = await self.race(grp[i:i + RACE])
                    if w:
                        self.empty_rounds = 0
                        return w
            try:
                await self.scan(stop_after=3)
            except asyncio.CancelledError:
                raise
            except Exception as e:             # خرابیِ اسکن (داده‌ی ناقص/باگ) نباید کل موتور را بیندازد؛ ثبت می‌شود و دوباره تلاش می‌کنیم
                log_exc("اسکن کانفیگ‌ها", e)
                self.scan_errors += 1
                await asyncio.sleep(min(5.0 * self.scan_errors, 30.0))
            else:
                self.scan_errors = 0
            r += 1
            if not await local_ok():
                log("اینترنت محلی قطع است؛ منتظر می‌مانم (رکوردهای نگهداری‌شده دورریخته نمی‌شوند)")
                await asyncio.sleep(10)
                continue
            if not self.candidates(exclude) and (rounds is None or r < rounds):
                wait = min(15.0 * 2 ** min(self.empty_rounds, 2), 60.0)      # ۱۵، ۳۰، ۶۰ ثانیه؛ سورس‌ها را نکوب
                self.empty_rounds += 1
                log(f"کانفیگ سالمی پیدا نشد؛ {wait:.0f} ثانیه بعد دوباره تلاش می‌کنم")
                await asyncio.sleep(wait)
        return None

    # ---------- بک‌اند / سوئیچ ----------
    async def new_backend(self, n: Node) -> Optional[Backend]:
        if self.closed:
            return None
        if getattr(self.a, "dns_guard", True):
            await self.resolve_node(n)
            if self.closed:
                return None
        px = self.make_proc(n, free_port(), free_port(), self.opts)
        try:
            ok = await px.start()
        except BaseException:
            await px.stop()
            raise
        if self.closed:                      # وسط راه‌اندازی، موتور بسته شد
            await px.stop()
            return None
        if not ok:
            self.note_fail(n)
            return None
        return Backend(n, px)

    async def retire(self, be: Backend, grace: float) -> None:
        """Xray قبلی تا پایان اتصال‌های جاریش (یا حداکثر grace ثانیه) زنده می‌ماند."""
        try:
            end = time.time() + grace
            while be.conns > 0 and time.time() < end:
                await asyncio.sleep(1)
        finally:
            await be.proc.stop()

    def promote(self, be: Backend, reason: str, penalize: bool) -> None:
        old = self.active
        self.active = be
        if self.pinned and be.node.key != self.pinned:
            self.pinned = None                       # فعالِ سنجاق‌شده جایش را به دیگری داد (خرابی/سوئیچ دستی): سنجاق برداشته می‌شود
        self.last_switch = time.time()
        self.last_reason, self.last_switch_wall = reason, time.time()
        if old is not None:
            self.switches += 1
            self.switch_times.append(time.time())
            if penalize:
                self.note_fail(old.node)
                if not old.node.mine:
                    old.node.strikes += 1
            if penalize or not old.alive():
                self.spawn(self.retire(old, 25))
            else:
                self.add_standby(old)                 # سالم است (سوئیچ دستی/ارتقا): به‌عنوان آماده‌باش نگه دار
        log(f"🟢 فعال: {be.node.name[:36]} | {be.lat:.0f}ms | {be.speed:.1f}Mbps ({reason})")
        if old is not None and (penalize or "کپچا" in reason):
            notify("SmartBypass", f"کانفیگ عوض شد: {be.node.name[:32]} ({reason[:40]})")
        self.spawn(self.refresh_exit())
        self.save_cache()

    async def refresh_exit(self) -> None:
        be = self.active
        if be is not None and be.alive():
            info = await arun(exit_info, be.http_port)
            if info:
                self.exit = info

    async def best_of(self, nodes: list, want: int = 1, grace: float = BEST_GRACE,
                      timeout: float = BEST_TIMEOUT) -> list:
        """همه‌ی کاندیدها هم‌زمان تست می‌شوند و «بهترین‌ها» برمی‌گردند (نه سریع‌ترینِ جواب‌دهنده)؛ بهترین اول.
        به محض رسیدن به `want` نتیجه، فقط `grace` ثانیه برای کندترها صبر می‌کنیم (نه تا آخرِ timeout)؛
        اگر کاندید بهتری دیرتر برسد، refresh_standbys بعداً جایش را می‌دهد."""
        tasks = [asyncio.create_task(self.trial(n)) for n in nodes]
        got: list = []
        pending = set(tasks)
        deadline = time.monotonic() + timeout
        enough_at: Optional[float] = None
        try:
            while pending:
                limit = deadline if enough_at is None else min(deadline, enough_at + grace)
                left = limit - time.monotonic()
                if left <= 0:
                    break
                done, pending = await asyncio.wait(pending, timeout=left, return_when=asyncio.FIRST_COMPLETED)
                for t in done:
                    if not t.cancelled() and t.exception() is None and t.result():
                        got.append(t.result())
                if enough_at is None and len(got) >= want:
                    enough_at = time.monotonic()
        finally:
            for t in tasks:
                t.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
        got.sort(key=lambda n: self.rank_of(n, n.latency, n.speed), reverse=True)
        return got

    async def fill_standby(self) -> None:
        """آماده‌باش‌ها را تا تعداد هدف پر می‌کند؛ از بین چند کاندیدِ بالای انبار «قوی‌ترین‌ها» برگزیده می‌شوند
        (ترجیحاً میزبانِ متفاوت از فعال و بقیه، تا یک قطعیِ مشترک همه را نیندازد)."""
        if self.standby_lock.locked() or self.standby_target() <= 0:
            return
        async with self.standby_lock:
            for sb in [x for x in self.standbys if not x.alive()]:
                self.drop_standby(sb)
                await sb.proc.stop()
            for _ in range(3):
                need = self.standby_target() - len(self.standbys)
                if need <= 0 or self.closed:
                    return
                have = self.backends()
                ex = {b.node.key for b in have}
                hosts = {b.node.host for b in have}
                cands = self.candidates(ex)
                fresh = [c for c in cands if c.host not in hosts] or cands
                pool = [c for c in fresh if c.mine][:RACE] + [c for c in fresh if not c.mine][:max(RACE, 2 * need + 2)]
                if not pool:
                    break
                for n in await self.best_of(pool, want=need):
                    if len(self.standbys) >= self.standby_target() or self.closed:
                        break
                    be = await self.new_backend(n)
                    if be is not None:
                        self.standbys.append(be)
                        log(f"🟡 آماده‌باش: {n.name[:36]} | {n.latency:.0f}ms | {n.speed:.1f}Mbps")
                self.sort_standbys()
            if len(self.standbys) < self.standby_target():
                self.maybe_scan()

    async def failover(self, reason: str, dead: bool, penalize: bool = True, force: bool = False) -> bool:
        """سوئیچ. dead/force: بدون مقایسه؛ در غیر این‌صورت فقط اگر جایگزین واقعاً بهتر باشد."""
        log(f"⚠ {reason}")
        check = not (dead or force)
        be: Optional[Backend] = None
        for sb in list(self.standbys):                      # بهترین اول
            if not sb.alive():
                self.drop_standby(sb)
                continue
            lat = await arun(latency_probe, sb.http_port, URL_204, 5.0)
            if lat is None:                                 # این یکی هم خراب است؛ بعدی
                self.drop_standby(sb)
                await sb.proc.stop()
                continue
            if check:
                sp = await arun(speed_test, sb.http_port, SPEED_BYTES_MON, SPEED_TIMEOUT)
                sb.lat, sb.speed, sb.measured = lat, sp, time.time()
                if not self.better(lat, sp, sb.node):
                    log("کانفیگ آماده‌باش بهتر از فعلی نیست؛ سوئیچ نمی‌کنم")
                    self.last_switch = time.time() + 90
                    return False
            self.drop_standby(sb)
            be = sb
            break
        if be is None:
            ex = {self.active.node.key} if self.active else set()
            while be is None:
                n = await self.acquire(ex, None if dead else 2)
                if n is None:
                    break
                if check and not self.better(n.latency, n.speed, n):
                    log("کانفیگ جدیدِ پیداشده بهتر از فعلی نیست؛ سوئیچ نمی‌کنم")
                    self.last_switch = time.time() + 90
                    return False
                be = await self.new_backend(n)
        if be is None:
            log("کانفیگ بهتری پیدا نشد؛ روی کانفیگ فعلی می‌مانم")
            self.last_switch = time.time() + 120
            return False
        self.promote(be, reason, penalize)
        self.spawn(self.fill_standby())
        return True

    async def refresh_standbys(self) -> bool:
        """آماده‌باش‌ها همیشه «بهترین‌های انبار» بمانند: اگر رکورد تازه‌تست‌شده‌ای (مثلاً از اسکن) به‌مراتب قوی‌تر از ضعیف‌ترین
        آماده‌باش پیدا شد، جایش بنشیند (تا اینجا آماده‌باش فقط وقتی عوض می‌شد که می‌مرد). True = تعویض شد."""
        if self.standby_target() <= 0 or self.closed or self.standby_lock.locked():
            return False
        async with self.standby_lock:
            if len(self.standbys) < self.standby_target():
                return False                                   # کمبود را fill_standby پر می‌کند
            worst = self.standbys[-1]
            wr = self.rank_of(worst.node, worst.lat, worst.speed)
            ex = {b.node.key for b in self.backends()}
            hosts = {b.node.host for b in self.backends() if b is not worst}
            now = time.time()
            better = []
            for c in self.candidates(ex):
                if now - c.tested_at > 900 or not c.speed or c.host in hosts:
                    continue
                cr = self.rank_of(c, c.latency, c.speed)
                if cr[0] > wr[0] or (cr[0] == wr[0] and cr[1] > wr[1] * UPGRADE_GAIN):
                    better.append((cr, c))
            if not better:
                return False
            c = max(better, key=lambda t: t[0])[1]
            ok = await self.best_of([c])                       # قبل از جایگزینی، دوباره سالم بودنش را تأیید کن
            if not ok or self.closed:
                return False
            be = await self.new_backend(c)
            if be is None:
                return False
            log(f"🟡 آماده‌باش قوی‌تر پیدا شد: {c.name[:36]} | {c.latency:.0f}ms | {c.speed:.1f}Mbps (جای ضعیف‌ترین)")
            self.add_standby(be)                               # ظرفیت پر است: ضعیف‌ترین خودکار بسته می‌شود
            return True

    async def check_standbys(self) -> None:
        """سلامت آماده‌باش‌ها: پروسه‌ی مرده فوری حذف می‌شود؛ پروبِ ناموفق فقط وقتی که دو بار پشت‌سرهم تکرار شود
        (یک پروبِ گذرا نباید یک Xray سالم را بکشد و دوباره تست و راه‌اندازی بخواهد)."""
        for sb, ok in await asyncio.gather(*(self.standby_ok(x) for x in list(self.standbys))):
            if ok:
                sb.misses = 0
                continue
            sb.misses += 1
            if not sb.alive() or sb.misses >= 2:
                log("🟡 آماده‌باش از کار افتاد؛ جایگزین می‌شود")
                self.drop_standby(sb)
                await sb.proc.stop()

    async def standby_ok(self, sb: Backend) -> tuple:
        ok = sb.alive() and await arun(latency_probe, sb.http_port, URL_204, 5.0) is not None
        return sb, bool(ok)

    async def manual_switch(self) -> None:
        await self.failover("سوئیچ دستی", False, penalize=False, force=True)

    async def use_node(self, key: str) -> tuple:
        """کانفیگِ انتخابیِ کاربر را فعال می‌کند (از آماده‌باش، یا با راه‌اندازی تازه). برمی‌گرداند (ok, کد):
        ok | already | not_found | busy | failed. بعد از موفقیت «سنجاق» می‌شود: ارتقای خودکار جایش را نمی‌گیرد،
        مگر خودش خراب شود (آن‌وقت failover عادی کار می‌کند)."""
        n = self.pool.get(key)
        if n is None or self.closed:
            return False, "not_found"
        act = self.active
        if act is not None and act.node.key == key and act.alive():
            self.pinned = key
            return True, "already"
        if self.use_lock.locked():
            return False, "busy"
        async with self.use_lock:
            be = next((b for b in self.standbys if b.node.key == key and b.alive()), None)
            if be is not None:
                self.drop_standby(be)
            else:
                be = await self.new_backend(n)
                if be is None:
                    log(f"⚠ انتخاب دستی: {n.name[:30]} راه‌اندازی نشد")
                    return False, "failed"
            lat = await arun(latency_probe, be.http_port, URL_204, 6.0)
            if lat is None or self.closed:
                log(f"⚠ انتخاب دستی: {n.name[:30]} جواب نداد؛ روی کانفیگ فعلی می‌مانم")
                await be.proc.stop()
                return False, "failed"
            be.lat, be.measured = lat, time.time()
            self.pinned = key
            self.promote(be, "انتخاب دستی", False)
            self.spawn(self.fill_standby())
            return True, "ok"

    async def test_one(self, key: str) -> tuple:
        """تست دستیِ یک کانفیگ از انبار (دکمه‌ی «تست»). (ok، {ms، mbps}) یا (False، کد خطا)."""
        n = self.pool.get(key)
        if n is None or self.closed:
            return False, "not_found"
        n.tested_at = 0.0                                   # کش «تازه تست شده» نادیده گرفته شود
        res = await self.trial(n)
        if res is None:
            return False, "failed"
        return True, {"ms": round(n.latency), "mbps": round(n.speed, 1)}

    # ---------- پایش ----------
    async def ticker(self) -> None:
        hist: collections.deque = collections.deque(maxlen=3)
        last = (self.http_relay.up + self.socks_relay.up, self.http_relay.down + self.socks_relay.down, time.time())
        samp_sum, samp_n, samp_t = 0.0, 0, time.time()
        while True:
            await asyncio.sleep(1)
            up = self.http_relay.up + self.socks_relay.up
            down = self.http_relay.down + self.socks_relay.down
            now = time.time()
            dt = max(now - last[2], 1e-3)
            hist.append(((up - last[0]) * 8 / dt / 1e6, (down - last[1]) * 8 / dt / 1e6))
            last = (up, down, now)
            self.rate_up = sum(h[0] for h in hist) / len(hist)
            self.rate_down = sum(h[1] for h in hist) / len(hist)
            samp_sum += self.rate_down
            samp_n += 1
            if now - samp_t >= History.SAMPLE:
                be = self.active
                ok = be is not None and be.alive()
                HIST.add(be.lat if ok else None, be.speed if ok else None, samp_sum / max(samp_n, 1) if ok else None, now)
                samp_sum, samp_n, samp_t = 0.0, 0, now

    async def monitor(self) -> None:
        """حلقه‌ی پایش؛ هر خطای غیرمنتظره ثبت می‌شود و پایش از نو شروع می‌شود (برنامه هرگز بی‌نگهبان نمی‌ماند)."""
        while True:
            try:
                await self._monitor_loop()
            except asyncio.CancelledError:
                raise
            except Exception as e:
                log_exc("مانیتور (پایش دوباره شروع می‌شود)", e)
                await asyncio.sleep(2)

    async def _monitor_loop(self) -> None:
        a = self.a
        fails = slow_lat = slow_sp = slow_rel = 0
        last_speed = last_sb = last_tick = time.time()
        net_cand = ("", 0)
        last_gc = 0.0
        last_up = 0.0                      # بررسی ارتقا بلافاصله بعد از آماده شدن اولین آماده‌باش
        while True:
            act = self.active
            # در شرایط مشکوک (خطا، کندی، توقف، اتصال‌های تکرارشده) بازه‌ی بررسی کوتاه می‌شود
            suspect = bool(fails or slow_lat or slow_sp or slow_rel or self.recent_stalls() >= 3
                           or (act is not None and self.hedge_hosts(act) >= 1))
            try:
                await asyncio.wait_for(self.kick.wait(), min(a.interval, 2.5) if suspect else a.interval)
                await asyncio.sleep(0.3)         # جلوگیری از چرخش بی‌وقفه
            except asyncio.TimeoutError:
                pass
            self.kick.clear()
            nid = net_id()
            if nid == "offline" or nid == self.know.cur:
                net_cand = ("", 0)
            else:                                # تغییر باید در دو بررسیِ پشت‌سرهم دیده شود (نوسان VPN/آداپتور مجازی)
                net_cand = (nid, net_cand[1] + 1) if net_cand[0] == nid else (nid, 1)
            if net_cand[1] >= 2:
                net_cand = ("", 0)
                self.on_network_change(nid)
                fails = slow_lat = slow_sp = slow_rel = 0
                last_speed = last_sb = 0.0
            if self.health.probe_due() and not self.canary_lock.locked():
                self.spawn(self.canary())
            t_now = time.time()
            if t_now - last_tick > max(60.0, a.interval * 6):
                log("⏰ وقفه‌ی طولانی (خواب سیستم؟)؛ بررسی فوری")
                fails = slow_lat = slow_sp = slow_rel = 0
                last_speed = last_sb = 0.0
            last_tick = t_now
            act = self.active
            if act is None or not act.alive():
                await self.failover("پروسه Xray متوقف شد", True)
                fails = slow_lat = slow_sp = slow_rel = 0
                continue

            lat = await arun(latency_probe, act.http_port, URL_204, 4.0 if suspect else 6.0)
            if lat is None:
                if not await local_ok():
                    log("اینترنت محلی قطع است؛ منتظر می‌مانم (سوئیچ نمی‌کنم)")
                    continue
                fails += 1
            else:
                fails = 0
                act.node.last_ok = time.time()
                act.lat = lat if not act.lat else act.lat * 0.6 + lat * 0.4
                slow_lat = slow_lat + 1 if (lat > a.max_latency or self.passive_slow(act)) else 0
                slow_rel = slow_rel + 1 if act.note_lat(lat) else 0

            now = time.time()
            busy = self.rate_down >= a.busy_mbps          # کاربر در حال استفاده است: ترافیک واقعی گواه سلامت است
            stalled = self.recent_stalls() >= 6 and now - last_speed >= 15
            sp = None
            if lat is not None and (stalled or (not busy and now - last_speed >= a.speed_interval)):
                sp = await arun(speed_test, act.http_port, SPEED_BYTES_MON, SPEED_TIMEOUT)
                last_speed = time.time()
                act.speed = sp if not act.speed else act.speed * 0.5 + sp * 0.5
                slow_sp = slow_sp + 1 if sp < self.min_speed() else 0
                log(f"📶 {act.node.name[:28]} | {lat:.0f}ms | {sp:.1f}Mbps"
                    + (" | توقف‌های مشکوک" if stalled else ""))
            elif busy:
                slow_sp = 0

            cool = time.time() - self.last_switch > 20
            can = cool and self.recent_switches(300) < 3        # ضد رفت‌وبرگشت: بیش از ۳ سوئیچ در ۵ دقیقه ممنوع
            reason, dead, force = None, False, False
            if fails >= 2:
                reason, dead = "اتصال قطع شد", True
            elif cool and self.hedge_hosts(act) >= 3:
                reason, force = "اتصال‌ها روی کانفیگ فعلی گیر می‌کنند", True
            elif can and slow_lat >= 3:
                reason = self.lat_reason(lat, act)
            elif can and slow_rel >= 3:
                reason = (f"تأخیر ۲٫۵ برابرِ حالت عادیِ همین کانفیگ "
                          f"({f'{lat:.0f}' if lat is not None else '?'} به‌جای ~{act.base_lat:.0f}ms)")
            elif can and slow_sp >= 2:
                reason = f"سرعت پایین ({sp:.1f}Mbps)" if sp is not None else "سرعت پایین"
            if reason:
                await self.failover(reason, dead, force=force)
                fails = slow_lat = slow_sp = slow_rel = 0
                last_speed = last_up = last_sb = time.time()
                continue

            # نگهداری آماده‌باش‌ها
            if not a.no_standby and time.time() - last_sb > 30:
                last_sb = time.time()
                await self.check_standbys()
                if len(self.standbys) < self.standby_target():
                    self.spawn(self.fill_standby())
                elif not busy:
                    self.spawn(self.refresh_standbys())

            # ارتقای فعال: اگر قوی‌ترین آماده‌باش به‌مراتب بهتر از فعلی بود، همین الان جایش را بگیرد
            sb = self.standby
            pinned_ok = bool(self.pinned and act is not None and act.node.key == self.pinned and act.alive())
            if (sb is not None and not busy and not pinned_ok and time.time() - last_up > a.upgrade_interval
                    and time.time() - self.last_switch > 60):
                last_up = time.time()
                if time.time() - sb.measured > 240:            # اندازه‌گیریِ کهنه: دوباره بسنج
                    slat = await arun(latency_probe, sb.http_port, URL_204, 5.0)
                    ssp = await arun(speed_test, sb.http_port, SPEED_BYTES_MON, SPEED_TIMEOUT) if slat else 0.0
                    if slat and ssp > 0:
                        sb.lat, sb.speed, sb.measured = slat, ssp, time.time()
                if (time.time() - sb.measured <= 240 and self.should_upgrade(act, sb.lat, sb.speed, sb.node)
                        and sb in self.standbys):
                    self.drop_standby(sb)
                    self.promote(sb, "ارتقا: قوی‌ترین کانفیگ", False)
                    self.spawn(self.fill_standby())
                    continue

            if (getattr(a, "tun", False) and self.tun_state == "on" and self.tun is not None and not self.tun.alive()
                    and time.time() - self.tun_last > 60):
                log("⚠ پروسه‌ی TUN متوقف شد؛ راه‌اندازی دوباره")
                await self.start_tun()

            # کپچای گوگل: خروجیِ فعال را هر ~۲۰ دقیقه می‌سنجیم؛ اگر کپچاخور بود و آماده‌باشِ تمیز داریم، جابه‌جا می‌شویم
            if (act is not None and not busy and time.time() - last_gc > 1200 and not pinned_ok
                    and time.time() - self.last_switch > 60):
                last_gc = time.time()
                if await arun(google_captcha, act.http_port):
                    act.node.gcap = time.time()
                    for b in list(self.standbys):
                        if b.alive() and b.node.gcap and time.time() - b.node.gcap < GCAP_TTL:
                            continue
                        if not b.alive():
                            continue
                        gc = await arun(google_captcha, b.http_port)
                        if gc:
                            b.node.gcap = time.time()
                        elif gc is False and b in self.standbys:
                            log(f"🧩 گوگل از {act.node.name[:24]} کپچا می‌دهد؛ رفتن به {b.node.name[:24]} (جستجوی آزاد)")
                            self.drop_standby(b)
                            self.promote(b, "کپچای گوگل روی کانفیگ قبلی", False)
                            self.spawn(self.fill_standby())
                            break
                    else:
                        log("🧩 گوگل کپچا می‌دهد و آماده‌باشِ تمیز پیدا نشد؛ در چرخه‌ی بعد دوباره بررسی می‌شود")
                    continue
                elif act.node.gcap and time.time() - act.node.gcap >= GCAP_TTL:
                    act.node.gcap = 0.0

            # انبار: فقط وقتی رکورد خوبِ کافی نداریم دنبال رکورد جدید می‌گردیم (مگر --rescan صریح داده شده باشد)
            nowm = time.time()
            if a.rescan and nowm - self.last_scan > a.rescan * 60 and not self.scan_lock.locked():
                self.spawn(self.scan(6))
            else:
                self.maybe_scan()
            if a.recheck > 0 and nowm - self.last_recheck > a.recheck * 60 and not busy and not self.recheck_busy:
                self.last_recheck = nowm
                self.spawn(self.recheck())
            # آزمون نشت دوره‌ای: هر ۳۰ دقیقه، بی‌سروصدا؛ اگر نشت دید فقط هشدار می‌دهد (اتصال را نمی‌بندد)
            if nowm - self.last_leak > 1800:
                self.last_leak = nowm
                bp = self.bp
                pp = bp.live_http_port() if bp is not None else None
                tun_on = bool(bp is not None and bp.tun_state == "on")
                gd = (bp.opts.get("asset_dir") if bp is not None else None) or find_geo(self.xray_path_guess(a))
                lines = await arun(leak_test, pp, tun_on, gd)
                bad = sum(1 for x in lines if x.startswith("⚠"))
                self.leak_summary = (f"⚠ {bad} مورد نشت" if bad else "✓ نشتی دیده نشد") + f" · {time.strftime('%H:%M')}"
                if bad:
                    log("🚨 آزمون نشت دوره‌ای: " + " | ".join(x for x in lines if x.startswith("⚠")))
            if nowm - self.last_save > 300:
                self.last_save = nowm
                self.save_cache()
            if getattr(a, "mine_sub", None) and nowm - self.last_mine > SUB_REFRESH:
                self.last_mine = nowm
                self.spawn(self.add_mine())

    async def start_relay(self, relay: "Relay", preferred: int, avoid: set, label: str) -> int:
        """رله را روی پورت دلخواه بالا می‌آورد؛ اگر مشغول بود (مثلاً v2rayN یا نسخه‌ی دیگری از همین برنامه) پورت آزاد
        بعدی را برمی‌دارد و می‌گوید چه پروسه‌ای پورت را گرفته. با --strict-ports جایگزینی نمی‌کند."""
        tries = 1 if getattr(self.a, "strict_ports", False) else 40
        p = preferred
        for _ in range(tries):
            while p in avoid and p < 65535:
                p += 1
            try:
                await relay.start(p)
            except OSError:
                p += 1
                if p > 65535:
                    break
                continue
            if p != preferred:
                owner = await arun(port_owner, preferred)
                log(f"⚠ پورت {label} {preferred} مشغول بود" + (f" (توسط {owner})" if owner else "")
                    + f"؛ از پورت {p} استفاده شد")
            return p
        owner = await arun(port_owner, preferred)
        raise EngineError(f"پورت {label} ({preferred}) مشغول است" + (f" — توسط {owner}" if owner else "")
                          + ". پورت دیگری بدهید (--http-port / --socks-port) یا برنامه‌ی دیگر را ببندید.")

    async def start_tun(self) -> None:
        """حالت TUN (اختیاری). هر خطایی فقط همین قابلیت را کنار می‌گذارد؛ پروکسی معمولی کار می‌کند."""
        self.tun_last = time.time()
        if not is_admin():
            self.tun_state = "need_admin"
            log("⚠ حالت TUN نیاز به دسترسی ادمین دارد (ویندوز: Run as administrator | لینوکس: root)؛ فعال نشد")
            return
        self.singbox_tried = False             # TUN صریحاً خواسته شده: دانلودِ قبلاً ناموفق دوباره (این بار با فیلترشکن) امتحان شود
        await self.try_install_singbox()
        if not self.singbox:
            self.tun_state = "no_singbox"
            log("⚠ حالت TUN نیاز به sing-box دارد و در دسترس نیست")
            return
        ver = await arun(singbox_version, self.singbox)
        if ver is None or ver < TUN_MIN_VERSION:
            self.tun_state = "old_singbox"
            log(f"⚠ حالت TUN نیاز به sing-box نسخه‌ی ۱٫۱۱ یا بالاتر دارد (نسخه‌ی فعلی: {ver or 'نامعلوم'}) — از «نصب sing-box» در ابزارها به‌روزش کنید")
            return
        if self.tun is not None:
            await self.tun.stop()
        topts = dict(self.opts)
        gd = self.opts.get("asset_dir") or find_geo(self.xray)
        if gd and not self.a.no_direct_ir:
            try:
                suf, full = await arun(geo_domains, str(Path(gd) / "geosite.dat"), "CATEGORY-IR")
                cidrs = await arun(geo_cidrs, str(Path(gd) / "geoip.dat"), "IR")
                topts.update(ir_suffix=suf, ir_full=full, ir_cidrs=cidrs)
                log(f"🇮🇷 TUN: {len(suf) + len(full)} دامنه و {len(cidrs)} بازه‌ی IP ایرانی مستقیم می‌رود")
            except Exception as e:
                log_exc("خواندن فهرست ایران برای TUN", e)
        self.tun = TunProc(self.singbox, self.a.socks_port, topts, ver)
        if await self.tun.start():
            self.tun_state = "on"
            log("🛡 حالت TUN فعال شد: کل ترافیک سیستم از فیلترشکن می‌گذرد")
        else:
            self.tun_state = "failed"
            why = redact((self.tun.last_err or "").strip().splitlines()[0])[:300] if (self.tun.last_err or "").strip() else "بدون پیام (پروسه بلافاصله بسته شد)"
            log(f"⚠ حالت TUN بالا نیامد: {why} — پروکسی معمولی ادامه دارد")
            self.tun = None
            await arun(tun_cleanup)

    async def start_killswitch(self) -> None:
        """بعد از برقراری اتصال: فایروال را قفل می‌کند و فوراً سالم‌بودن اینترنتِ فیلترشکن را می‌سنجد؛ ناموفق = برگرداندن."""
        a = self.a
        progs = [self.xray, self.singbox or "", sys.executable]
        for nm in ("python.exe", "pythonw.exe"):
            progs.append(str(Path(sys.executable).with_name(nm)))
        tun_on = self.tun_state == "on"
        iran = list(self.tun.opts.get("ir_cidrs") or []) if (tun_on and self.tun is not None) else []
        err = await arun(ks_enable, progs, tun_on, iran)
        if err:
            self.ks_state = "failed"
            notify("SmartBypass", "Kill switch فعال نشد")
            log(f"⚠ kill switch فعال نشد: {err}")
            return
        act = self.active
        ok = bool(act is not None and await arun(latency_probe, act.http_port) is not None)
        if ok and tun_on:                     # برنامه‌های عادیِ سیستم هم باید هنوز اینترنت داشته باشند
            probe = await arun(_curl_ip, "https://api.ipify.org")
            ok = bool(probe) or shutil.which("curl") is None
        if not ok:
            # برداشتنِ قفل خودش هم باید موفق باشد؛ وگرنه کاربر بی‌اینترنت می‌ماند و باید بداند چه کند
            freed = await arun(ks_disable)
            self.ks_state = "failed"
            log("⚠ kill switch بعد از اعمال، اینترنت را قطع کرد؛ خودکار برداشته شد" if freed else
                "⚠ kill switch بعد از اعمال اینترنت را قطع کرد و برداشتنش هم ناموفق بود؛ "
                "CMD را به‌عنوان Administrator باز کنید و بزنید: netsh advfirewall set allprofiles firewallpolicy blockinbound,allowoutbound")
            return
        self.ks_state = "on"
        notify("SmartBypass", "Kill switch فعال شد")
        log("🔒 kill switch فعال شد: اگر فیلترشکن قطع شود، اینترنت مستقیم نمی‌رود")

    async def run(self) -> None:
        a = self.a
        self.loop = asyncio.get_running_loop()
        await self.setup_routing()
        await self.apply_caps(self.xray)
        if getattr(a, "singbox", "auto") != "off":
            self.singbox = find_singbox(a)
        self.know.switch(net_id())
        if getattr(a, "tor", False):
            self.tor = TorManager(a, proxy_port=a.http_port)
            self.spawn(self.tor.run_forever())
        if not a.fresh:
            self.load_cache()
        await self.add_mine()
        log("در حال یافتن اولین کانفیگ سالم ...")
        while self.active is None:
            n = await self.acquire()
            be = await self.new_backend(n) if n else None
            if be is not None:
                self.active = be
                log(f"🟢 متصل: {be.node.name[:36]} | {be.lat:.0f}ms | {be.speed:.1f}Mbps")
                notify("SmartBypass", f"متصل شد: {be.node.name[:32]}")
        avoid = {a.dash_port} if a.dash_port else set()
        a.http_port = await self.start_relay(self.http_relay, a.http_port, avoid, "HTTP")
        avoid.add(a.http_port)
        a.socks_port = await self.start_relay(self.socks_relay, a.socks_port, avoid, "SOCKS")
        await self.start_lan(avoid)
        if a.dash_port:
            try:
                await self.dash.start(a.dash_port)
            except OSError as e:
                log(f"⚠ داشبورد روی پورت {a.dash_port} باز نشد ({e}); بدون داشبورد ادامه می‌دهم")
                a.dash_port = 0
        if getattr(a, "tun", False):
            await self.start_tun()
        if a.system_proxy:
            set_system_proxy(a.http_port, True)
            log("پروکسی سیستم فعال شد")
        if getattr(a, "kill_switch", False):
            await self.start_killswitch()
        print(f"\n  HTTP    : 127.0.0.1:{a.http_port}\n  SOCKS   : 127.0.0.1:{a.socks_port}"
              + (f"\n  داشبورد : http://127.0.0.1:{a.dash_port}" if a.dash_port else "")
              + "\n  خروج با Ctrl+C\n", flush=True)
        self.spawn(self.ticker())
        self.spawn(self.refresh_exit())
        self.spawn(self.fill_standby())
        await self.monitor()

    async def start_lan(self, avoid: set) -> None:
        """رله‌های اشتراکیِ LAN (فقط اگر روشن و رمز معتبر باشد). شکست در این بخش کل برنامه را متوقف نمی‌کند."""
        self.lan_state = "off"
        if not self.lan_relays:
            return
        avoid = set(avoid) | {self.a.http_port, self.a.socks_port}
        base = int(getattr(self.a, "lan_port", 10820) or 10820)
        try:
            if {base, base + 1} & avoid:
                raise OSError("پورت با پورت‌های برنامه یکی است")
            for r, off in zip(self.lan_relays, (0, 1)):
                await r.start(base + off)
            self.lan_ports = (base, base + 1)
            self.lan_state = "on"
            log(f"📡 اشتراک LAN روشن شد (HTTP {base} / SOCKS {base + 1}، با رمز، فقط شبکه‌ی خصوصی). "
                f"اگر ویندوز پرسید، «Private networks» را مجاز کنید.")
            notify("SmartBypass", "اشتراک LAN روشن شد")
        except OSError as e:
            self.lan_state = "failed"
            for r in self.lan_relays:
                if r.server is not None:
                    r.server.close()
                    r.server = None
            log(f"⚠ اشتراک LAN روشن نشد ({e}); بقیه‌ی برنامه عادی کار می‌کند")

    def lan_info(self) -> dict:
        on = getattr(self, "lan_state", "off")
        d = {"state": on}
        if on == "on":
            d.update(ip=lan_ip(), http=self.lan_ports[0], socks=self.lan_ports[1], user=LAN_USER,
                     pw=getattr(self.a, "lan_password", ""),
                     clients=self.lan_relays[0].active_peers() if self.lan_relays else 0)
        return d

    async def shutdown(self) -> None:
        self.closed = True
        restore_system_proxy()
        if self.tor is not None:
            await self.tor.stop()
        if self.ks_state == "on" or ks_active() or ks_state_failed(self.ks_state):
            try:
                await arun(ks_cleanup_on_exit)
                log("🔓 kill switch برداشته شد")
            except Exception as e:
                log(f"⚠ خطا در برداشتن kill switch: {e!r}")
            self.ks_state = "off"
        pending = list(self.tasks)
        for t in pending:
            t.cancel()
        await asyncio.gather(*pending, return_exceptions=True)   # تا finally ها (توقف Xray های بازنشسته) اجرا شوند
        if self.tun is not None:
            await self.tun.stop()
            await arun(tun_cleanup)
        for be in self.backends():
            await be.proc.stop()
        for srv in (self.http_relay.server, self.socks_relay.server, self.dash.server, *[r.server for r in self.lan_relays]):
            if srv is not None:
                srv.close()
        self.save_cache()
        log("خاموش شد.")


# --------------------------------------------------------------------------- #
#  رابط گرافیکی: پنل وب محلی + مدیر چرخه‌ی عمر موتور
# --------------------------------------------------------------------------- #
GUI_CHOICES = {"fragment": ("auto", "on", "off"), "lang": ("fa", "en"), "theme": ("auto", "light", "dark"), "profile": tuple(PROFILES),
               "fp": ("chrome", "firefox", "safari", "ios", "android", "edge", "randomized", "random", "none"),
               "tor_transport": ("auto", "obfs4", "snowflake", "webtunnel")}


def config_path() -> Path:
    return HOME / "config.json"


_SECRET_FIELDS = ("panel_pin", "lan_password")   # این فیلدها هرگز به‌صورت متنِ آشکار روی دیسک نمی‌روند
_ENC_PREFIX = "enc:v1:"


def _secret_key() -> bytes:
    """کلیدِ رمزنگاریِ فیلدهای حساس: یک بار ساخته و با دسترسی فقط‌مالک (0600) ذخیره می‌شود."""
    kf = HOME / "secret.key"
    try:
        key = kf.read_bytes().strip()
        if len(key) >= 32:
            return key
    except OSError:
        pass
    key = secrets.token_hex(32).encode()
    try:
        kf.parent.mkdir(parents=True, exist_ok=True)
        atomic_write(kf, key, 0o600)
    except OSError:
        pass
    return key


def _keystream(nonce: bytes, length: int) -> bytes:
    out = bytearray()
    counter = 0
    while len(out) < length:
        out += hmac.new(_secret_key(), nonce + counter.to_bytes(4, "big"), hashlib.sha256).digest()
        counter += 1
    return bytes(out[:length])


def _enc_secret(s: str) -> str:
    if not s or str(s).startswith(_ENC_PREFIX):
        return s
    raw = str(s).encode("utf-8")
    nonce = secrets.token_bytes(8)
    ks = _keystream(nonce, len(raw))
    body = bytes(a ^ b for a, b in zip(raw, ks))
    mac = hmac.new(_secret_key(), nonce + body, hashlib.sha256).digest()[:8]   # صحت‌سنجی: خرابی/دست‌کاری لو می‌رود
    return _ENC_PREFIX + (nonce + body + mac).hex()


def _dec_secret(s: str) -> str:
    s = str(s or "")
    if not s.startswith(_ENC_PREFIX):
        return s                      # تنظیماتِ قدیمیِ متنِ آشکار: خوانده و هنگام ذخیرهٔ بعدی رمز می‌شود
    try:
        blob = bytes.fromhex(s[len(_ENC_PREFIX):])
        if len(blob) <= 8:            # حداقل ۸ بایت nonce + دست‌کم یک بایت داده
            return ""
        nonce, rest = blob[:8], blob[8:]
        # قالب تازه: nonce(8) + body + mac(8) — صحت‌سنجی می‌شود (خرابی/دست‌کاری لو می‌رود)
        if len(rest) > 8:
            body, mac = rest[:-8], rest[-8:]
            want = hmac.new(_secret_key(), nonce + body, hashlib.sha256).digest()[:8]
            if hmac.compare_digest(mac, want):
                return _secret_text(body, nonce)
        # قالب قدیمی (بدون mac): فقط اگر خروجی «متعارف» باشد قبول می‌شود
        txt = _secret_text(rest, nonce)
        if txt and any(unicodedata.category(c) in ("Mn", "Me", "Cf", "Co", "Cs", "Cn") for c in txt):
            return ""
        return txt
    except (ValueError, UnicodeDecodeError):
        return ""


def _secret_text(body: bytes, nonce: bytes) -> str:
    """بدنه‌ی رمزشده را باز می‌کند؛ اگر UTF-8 نبود یا نویسه‌ی کنترلی داشت، خالی برمی‌گرداند."""
    ks = _keystream(nonce, len(body))
    txt = bytes(a ^ b for a, b in zip(body, ks)).decode("utf-8")
    if any(ord(c) < 0x20 and c not in "\t\n\r" for c in txt):
        return ""
    return txt


def load_config(path: Optional[Path] = None) -> dict:
    try:
        d = json.loads((path or config_path()).read_text(encoding="utf-8"))
        if not isinstance(d, dict):
            return {}
        for k in _SECRET_FIELDS:
            if d.get(k):
                d[k] = _dec_secret(d[k])
        return d
    except Exception:
        return {}


def save_config(cfg: dict, path: Optional[Path] = None) -> None:
    p = path or config_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    out = dict(cfg)
    for k in _SECRET_FIELDS:
        if out.get(k):
            out[k] = _enc_secret(out[k])
    atomic_write(p, json.dumps(out, ensure_ascii=False, indent=2), 0o600)


def _safe_rules(raw) -> dict:
    try:
        return clean_rules(raw)
    except ValueError:
        return clean_rules({})


def ui_settings(cfg: dict) -> dict:
    """نمایش تنظیمات برای پنل (گزینه‌های «no_…» به شکل مثبت)."""
    return {
        "system_proxy": bool(cfg.get("system_proxy", True)),
        "direct_ir": not cfg.get("no_direct_ir", False),
        "block_ads": bool(cfg.get("block_ads", False)),
        "tun": bool(cfg.get("tun", False)),
        "kill_switch": bool(cfg.get("kill_switch", False)),
        "fragment": cfg.get("fragment", "auto"),
        "only_mine": bool(cfg.get("only_mine", False)),
        "standby": not cfg.get("no_standby", False),
        "standby_count": int(cfg.get("standby_count", 2)),
        "min_speed": float(cfg.get("min_speed", 1.0)),
        "max_latency": int(cfg.get("max_latency", 3000)),
        "http_port": int(cfg.get("http_port", 10809)),
        "socks_port": int(cfg.get("socks_port", 10808)),
        "fp": cfg.get("fp", "chrome"),
        "extra_sources": list(cfg.get("gui_extra_sources", [])),
        "autoconnect": bool(cfg.get("gui_autoconnect", True)),
        "lang": cfg.get("gui_lang", "fa"),
        "theme": cfg.get("gui_theme", "auto") if cfg.get("gui_theme", "auto") in GUI_CHOICES["theme"] else "auto",
        "insecure_ok": bool(cfg.get("insecure_ok", False)),
        "singbox": cfg.get("singbox", "auto") != "off",
        "autostart": bool(cfg.get("autostart", False)),
        "lan_share": bool(cfg.get("lan_share", False)),
        "lan_password": cfg.get("lan_password") if lan_password_ok(cfg.get("lan_password")) else "",
        "lan_port": int(cfg.get("lan_port", 10820)) if isinstance(cfg.get("lan_port", 10820), int) else 10820,
        "notify": bool(cfg.get("notify", True)),
        "profile": cfg.get("profile") if cfg.get("profile") in PROFILES else "balanced",
        "panel_pin": bool(cfg.get("panel_pin", "")),
        "tor": bool(cfg.get("tor", False)),
        "tor_transport": cfg.get("tor_transport", "auto") if cfg.get("tor_transport", "auto") in GUI_CHOICES["tor_transport"] else "auto",
        "rules": _safe_rules(cfg.get("rules")),
    }


FA_NAMES = {"system_proxy": "پروکسی سیستم", "direct_ir": "سایت‌های ایرانی مستقیم", "block_ads": "مسدودسازی تبلیغات", "tun": "حالت TUN", "kill_switch": "Kill switch", "standby": "کانفیگ آماده‌باش",
            "autoconnect": "اتصال خودکار", "only_mine": "فقط کانفیگ‌های شخصی", "singbox": "Hysteria2/TUIC", "autostart": "شروع خودکار", "lan_share": "اشتراک LAN", "lan_password": "رمز LAN", "lan_port": "پورت LAN", "notify": "اعلان‌ها", "profile": "پروفایل", "rules": "قوانین دلخواه",
            "insecure_ok": "پذیرش گواهی بدون اعتبارسنجی", "fragment": "فرگمنت", "fp": "اثر انگشت TLS", "lang": "زبان",
            "tor": "شبکه‌ی Tor (مستقل)", "tor_transport": "ترنسپورت Tor",
            "standby_count": "تعداد آماده‌باش", "min_speed": "حداقل سرعت", "max_latency": "حداکثر تأخیر", "http_port": "پورت HTTP", "socks_port": "پورت SOCKS"}


def cfg_from_ui(ui: dict, cfg: dict, dash_port: int) -> dict:
    """تنظیمات ارسالی از پنل را اعتبارسنجی می‌کند و در یک کپی از cfg می‌نویسد (ValueError با پیام فارسی)."""
    out = dict(cfg)

    def boolean(k):
        if not isinstance(ui[k], bool):
            raise ValueError(f"مقدار «{FA_NAMES.get(k, k)}» باید روشن/خاموش باشد")
        return ui[k]

    def number(k, lo, hi, cast):
        try:
            v = cast(ui[k])
        except (TypeError, ValueError):
            raise ValueError(f"مقدار «{FA_NAMES.get(k, k)}» عدد معتبر نیست")
        if not (lo <= v <= hi):
            raise ValueError(f"مقدار «{FA_NAMES.get(k, k)}» باید بین {lo} و {hi} باشد")
        return v

    for k in ("system_proxy", "only_mine", "insecure_ok", "block_ads", "tun", "kill_switch", "autostart", "notify", "lan_share", "tor"):
        if k in ui:
            out[k] = boolean(k)
    if "direct_ir" in ui:
        out["no_direct_ir"] = not boolean("direct_ir")
    if "standby" in ui:
        out["no_standby"] = not boolean("standby")
    if "autoconnect" in ui:
        out["gui_autoconnect"] = boolean("autoconnect")
    if "singbox" in ui:
        out["singbox"] = "auto" if boolean("singbox") else "off"
    if "rules" in ui:
        out["rules"] = clean_rules(ui["rules"])
    for k, dest in (("fragment", "fragment"), ("fp", "fp"), ("lang", "gui_lang"), ("theme", "gui_theme"), ("profile", "profile"), ("tor_transport", "tor_transport")):
        if k in ui:
            if ui[k] not in GUI_CHOICES[k]:
                raise ValueError(f"مقدار «{FA_NAMES.get(k, k)}» نامعتبر است")
            out[dest] = ui[k]
    if "standby_count" in ui:
        out["standby_count"] = number("standby_count", 1, 4, int)
    if "min_speed" in ui:
        out["min_speed"] = number("min_speed", 0.1, 1000.0, float)
    if "max_latency" in ui:
        out["max_latency"] = number("max_latency", 200, 30000, int)
    for k in ("http_port", "socks_port"):
        if k in ui:
            out[k] = number(k, 1024, 65535, int)
    if "lan_port" in ui:
        out["lan_port"] = number("lan_port", 1024, 65533, int)
    if "lan_password" in ui:
        pw = ui["lan_password"]
        if pw not in ("", None) and not lan_password_ok(pw):
            raise ValueError("رمز LAN باید ۸ تا ۶۴ نویسه‌ی چاپی (بدون فاصله) باشد")
        out["lan_password"] = pw or ""
    if out.get("lan_share") and not lan_password_ok(out.get("lan_password")):
        out["lan_password"] = lan_gen_password()           # روشن کردن اشتراک بدون رمز ممکن نیست
    if "panel_pin" in ui:
        pv = ui["panel_pin"]
        if pv in (None, "") or pv is False:
            out["panel_pin"] = ""                       # حذف قفل
        elif isinstance(pv, dict) and isinstance(pv.get("new"), str):
            new = pv["new"].strip()
            if new and (not new.isdigit() or not 4 <= len(new) <= 12):
                raise ValueError("رمز پنل باید ۴ تا ۱۲ رقم باشد")
            out["panel_pin"] = new
        elif isinstance(pv, str) and pv:
            raise ValueError("رمز پنل باید ۴ تا ۱۲ رقم باشد")
    if "extra_sources" in ui:
        src = ui["extra_sources"]
        if not isinstance(src, list) or len(src) > 20:
            raise ValueError("سورس‌های اضافه باید فهرستی حداکثر ۲۰تایی باشند")
        clean = []
        for x in src:
            x = str(x).strip()
            if not x:
                continue
            if not x.lower().startswith(("http://", "https://")) or len(x) > 500 or any(c.isspace() for c in x):
                raise ValueError(f"آدرس سورس نامعتبر است: {x[:60]}")
            if x not in clean:
                clean.append(x)
        out["gui_extra_sources"] = clean
    ports = [int(out.get("http_port", 10809)), int(out.get("socks_port", 10808)), int(dash_port)]
    if len(set(ports)) != 3:
        raise ValueError("پورت‌های HTTP، SOCKS و پنل باید با هم فرق داشته باشند")
    if out.get("lan_share"):
        lp = int(out.get("lan_port", 10820))
        if {lp, lp + 1} & set(ports):
            raise ValueError("پورت‌های LAN با پورت‌های دیگر یکی است")
    return out


def load_mine_file(path) -> tuple:
    """فایل کانفیگ شخصی: هر خط لینک کانفیگ یا آدرس ساب (http...)؛ # = توضیح. -> (mine, mine_sub)"""
    mine: list = []
    subs: list = []
    for ln in Path(path).read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if ln and not ln.startswith("#"):
            (subs if ln.lower().startswith(("http://", "https://")) else mine).append(ln)
    return mine, subs


def mine_path() -> Path:
    return HOME / "mine.txt"


def mine_read() -> list:
    try:
        return [x.strip() for x in mine_path().read_text(encoding="utf-8").splitlines()
                if x.strip() and not x.strip().startswith("#")]
    except OSError:
        return []


def mine_write(lines: list) -> None:
    HOME.mkdir(parents=True, exist_ok=True)
    atomic_write(mine_path(), "\n".join(lines) + ("\n" if lines else ""), 0o600)


def mask_uri(u: str) -> str:
    """نمایش امن یک کانفیگ شخصی: اعتبارنامه‌ها (UUID/رمز) هرگز نمایش داده نمی‌شوند."""
    if u.lower().startswith(("http://", "https://")):
        return f"sub: {urlparse(u).netloc}/…"
    n = parse_any(u)
    if n is None:
        return "؟ (نامعتبر)"
    return f"{n.outbound['protocol']}://•••@{n.host}:{n.port}" + (f"  # {n.name[:30]}" if n.name and n.name != n.host else "")


def find_app_browser() -> Optional[str]:
    """مرورگر مبتنی بر Chromium برای باز کردن پنل در پنجره‌ی برنامه‌مانند (--app)."""
    cands: list = []
    sysn = platform.system()
    if sysn == "Windows":
        for env in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
            base = os.environ.get(env)
            if base:
                cands += [os.path.join(base, "Microsoft", "Edge", "Application", "msedge.exe"),
                          os.path.join(base, "Google", "Chrome", "Application", "chrome.exe")]
    elif sysn == "Darwin":
        cands += ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                  "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
                  "/Applications/Chromium.app/Contents/MacOS/Chromium",
                  "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"]
    else:
        for nm in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "brave-browser"):
            p = shutil.which(nm)
            if p:
                cands.append(p)
    return next((c for c in cands if os.path.exists(c)), None)


def open_panel(url: str) -> bool:
    """پنل را در پنجره‌ی برنامه‌مانند باز می‌کند؛ اگر نشد، در مرورگر پیش‌فرض."""
    exe = find_app_browser()
    if exe:
        try:
            subprocess.Popen([exe, f"--app={url}", "--window-size=1040,820"], stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except OSError:
            pass
    try:
        import webbrowser
        return bool(webbrowser.open(url))
    except Exception:
        return False


def write_panel_info(port: int) -> None:
    try:
        HOME.mkdir(parents=True, exist_ok=True)
        (HOME / "panel.json").write_text(json.dumps({"port": port, "pid": os.getpid()}))
    except OSError:
        pass


def read_panel_port() -> int:
    try:
        return int(json.loads((HOME / "panel.json").read_text()).get("port", 0))
    except Exception:
        return 0


class Supervisor:
    """چرخه‌ی عمر موتور (اتصال/قطع) را برای پنل گرافیکی مدیریت می‌کند؛ پنل همیشه بالا می‌ماند."""
    gui = True

    def __init__(self, base):
        self.base = base
        self.state = "stopped"
        self.message = ""
        self.bp: Optional[Bypass] = None
        self.task: Optional[asyncio.Task] = None
        self.quit_event = asyncio.Event()
        self.quitting = False
        self.tools: dict = {}
        self.tool_out = ""
        self.restart_needed = False
        self.bg: set = set()
        self.lock = asyncio.Lock()
        self.dash = Dash(self)
        self.tor: Optional[TorManager] = None
        self.tor_task: Optional[asyncio.Task] = None

    # ----- تنظیمات / کانفیگ شخصی -----
    def get_settings(self) -> dict:
        return ui_settings(load_config())

    def stats_report(self) -> dict:
        """آمار تفصیلی: مصرف، میانگین‌ها و بهترین/بدترین کانفیگ‌ها از تاریخچه‌ی ۲۴ ساعته."""
        h = HIST
        if not h.loaded:
            h.load()
        pts = h.pts
        now = time.time()
        days = {}
        lat_all, sp_all = [], []
        for t, lat, sp, down in pts:
            if t is None:
                continue
            day = time.strftime("%Y-%m-%d", time.localtime(t))
            d = days.setdefault(day, {"down": 0.0, "n": 0, "lat": [], "sp": []})
            d["down"] += down or 0.0
            d["n"] += 1
            if lat is not None:
                d["lat"].append(lat)
                lat_all.append(lat)
            if sp is not None:
                d["sp"].append(sp)
                sp_all.append(sp)
        per = [{"day": k, "down_mb": round(v["down"], 1), "samples": v["n"],
                "lat_avg": round(sum(v["lat"]) / len(v["lat"])) if v["lat"] else None,
                "sp_avg": round(sum(v["sp"]) / len(v["sp"]), 1) if v["sp"] else None}
               for k, v in sorted(days.items(), reverse=True)[:7]]
        bp = self.bp
        keys = sorted(bp.pool.keys()) if bp is not None else []
        return {
            "sessions": len(keys),
            "total_down_mb": round(sum((d["down"] for d in days.values()), 0.0), 1),
            "lat_avg": round(sum(lat_all) / len(lat_all)) if lat_all else None,
            "lat_max": round(max(lat_all)) if lat_all else None,
            "sp_avg": round(sum(sp_all) / len(sp_all), 1) if sp_all else None,
            "leak": getattr(self, "leak_summary", "") or None,   # ممکن است قبل از هر leaktest مقداری نداشته باشد
            "tor": self.tor_status().get("state", "off"),
            "per_day": per,
        }

    def effective_args(self):
        cfg = load_config()
        d = dict(vars(self.base))
        for k, v in cfg.items():
            if k in d and not k.startswith("gui_"):
                d[k] = v
        if "system_proxy" not in cfg:
            d["system_proxy"] = True
        extra = list(cfg.get("gui_extra_sources", []))
        d["source"] = list(dict.fromkeys(list(d.get("source") or DEFAULT_SOURCES) + extra))
        fm, fs = mine_read_split()
        mine = list(d.get("mine") or []) + fm
        subs = list(d.get("mine_sub") or []) + fs
        d["mine"], d["mine_sub"] = mine, subs
        r = _safe_rules(cfg.get("rules"))
        d["direct_domain"] = list(d.get("direct_domain") or []) + r["direct"]
        d["proxy_domain"] = list(d.get("proxy_domain") or []) + r["proxy"]
        d["block_domain"] = list(d.get("block_domain") or []) + r["block"]
        d["app_proxy"], d["app_direct"] = r["app_proxy"], r["app_direct"]
        d["dash_port"] = 0                 # پنل را خود Supervisor اجرا می‌کند
        d["doctor"] = d["update_xray"] = d["install_singbox"] = d["scan_only"] = False
        d["install_tor"] = d["tor_refresh"] = d["tor_only"] = False
        if d.get("only_mine") and not (mine or subs):
            d["only_mine"] = False
        return types.SimpleNamespace(**d)

    def mine_list(self) -> dict:
        return {"items": [{"i": i, "label": mask_uri(u)} for i, u in enumerate(mine_read())]}

    # ----- وضعیت -----
    def tor_status(self) -> dict:
        st = {"installed": bool(find_tor_bin(self.base)), "running": False, "state": "off",
              "bootstrap": 0, "transport": "", "socks_port": 9150, "last_err": ""}
        if self.tor is not None:
            st.update(self.tor.status())
            st["running"] = self.tor.state == "running"
        return st

    def sync_tor(self) -> None:
        """Tor را با تنظیمات همگام می‌کند: اگر «tor» روشن است بالا بیاید، اگر خاموش است پایین."""
        if not hasattr(self, "tor_task"):
            self.tor_task, self.tor = None, None
        want = bool(load_config().get("tor", False))
        running = self.tor_task is not None and not self.tor_task.done()
        if want and not running:
            cfg = load_config()
            a = self.effective_args()
            a.tor_transport = cfg.get("tor_transport", "auto")
            self.tor = TorManager(a)
            self.tor_task = asyncio.ensure_future(self.tor.run_forever())
            log("Tor: روشن شدن از تنظیمات پنل")
        elif not want and running:
            log("Tor: خاموش شدن از تنظیمات پنل")
            self.tor_task.cancel()
            self.bg.add(asyncio.ensure_future(self._stop_tor()))
            self.tor_task, self.tor = None, None

    async def _stop_tor(self) -> None:
        m = self.tor
        if m is not None:
            try:
                await m.stop()
            except Exception as e:
                log_exc("tor_stop", e)

    def idle_status(self) -> dict:
        return {"connected": False, "node": "", "proto": "", "frag": False, "latency": None, "speed": None,
                "exit_ip": "", "exit_loc": "", "down_mbps": 0.0, "up_mbps": 0.0, "bytes_down": 0, "bytes_up": 0,
                "conns": 0, "stalls": 0, "hedges": 0, "standby": "", "active": None, "standbys": [], "switches": 0, "uptime": 0, "pool": 0, "dead": 0,
                "verified": 0, "ttfb": None, "routing": "off", "degraded": False, "wins": {}, "net": {"blackout": False, "since": 0.0, "next": 0.0, "kept": 0}, "last_reason": "",
                "last_ago": None, "nodes": [], "sources": [], "subs": [], "lan": {"state": "off"}, "ports": {"http": 0, "socks": 0}, "tor": None}

    def status(self) -> dict:
        st = self.bp.status() if self.bp is not None else self.idle_status()
        if self.bp is None:
            cfg_ = ui_settings(load_config())
            st["ports"] = {"http": cfg_["http_port"], "socks": cfg_["socks_port"]}
        st["tor"] = self.tor_status()
        state = self.state
        if self.bp is not None and state == "starting" and self.bp.active is not None:
            state = "running"
        if state == "running" and self.message == "در حال آماده‌سازی …":
            self.message = ""                  # پیام «در حال آماده‌سازی» بعد از اتصال نباید بماند
        st.update({"gui": True, "state": state, "message": self.message, "version": VERSION,
                   "restart_needed": self.restart_needed and state in ("running", "starting"),
                   "tools": self.tools, "tool_out": self.tool_out,
                   "settings": ui_settings(load_config()), "log": list(LOGS)[-80:]})
        return st

    # ----- اتصال / قطع -----
    def spawn(self, coro) -> None:
        t = asyncio.ensure_future(coro)
        self.bg.add(t)
        t.add_done_callback(self.bg.discard)

    async def connect(self) -> None:
        async with self.lock:
            if self.state in ("starting", "running", "stopping"):
                return
            self.state, self.message, self.restart_needed = "starting", "در حال آماده‌سازی …", False
        a_eff = self.effective_args()
        try:
            xray = await ensure_xray(a_eff)
            if self.state != "starting":          # کاربر وسط دانلود/آماده‌سازی «قطع» را زد
                return
            bp = Bypass(a_eff, xray)
            self.bp = bp
            self.task = asyncio.create_task(self._run(bp))
        except EngineError as e:
            self.state, self.message, self.bp = "error", str(e), None
        except Exception as e:
            self.state, self.message, self.bp = "error", repr(e), None

    async def _run(self, bp: "Bypass") -> None:
        try:
            await bp.run()
        except asyncio.CancelledError:
            raise
        except Exception as e:
            if not isinstance(e, EngineError):
                log_exc("موتور", e)           # مکان دقیق خطا در لاگ می‌ماند (فایل:خط)
            self.state, self.message = "error", (str(e) if isinstance(e, EngineError) else repr(e))
            try:
                await bp.shutdown()           # Xray ها/پروکسی سیستم را تمیز کن
            except Exception:
                pass
            if self.bp is bp:
                self.bp = None
            if not isinstance(e, EngineError):
                self.spawn(self._auto_retry())

    AUTO_RETRY_MAX = 3
    AUTO_RETRY_WINDOW = 600.0

    async def _auto_retry(self) -> None:
        """خطای غیرمنتظره (نه خطای تنظیمات): خودکار و با عقب‌نشینی (۵، ۱۵، ۴۵ ثانیه) دوباره وصل شو؛ حداکثر ۳ بار در ۱۰ دقیقه."""
        now = time.time()
        self.retry_times = [t for t in getattr(self, "retry_times", []) if now - t < self.AUTO_RETRY_WINDOW]
        if len(self.retry_times) >= self.AUTO_RETRY_MAX:
            log("⛔ تلاش خودکار متوقف شد (۳ خطای پیاپی)؛ لطفاً «گزارش» را از ابزارها بگیرید یا دستی وصل شوید")
            return
        self.retry_times.append(now)
        delay = 5.0 * 3 ** (len(self.retry_times) - 1)
        self.message = f"{self.message} — تلاش خودکار {len(self.retry_times)}/{self.AUTO_RETRY_MAX} تا {delay:.0f} ثانیه دیگر"
        await asyncio.sleep(delay)
        if self.state == "error" and self.bp is None:      # کاربر در این فاصله دستی کاری نکرده باشد
            log("↻ اتصال مجدد خودکار پس از خطا")
            await self.connect()

    async def disconnect(self) -> None:
        async with self.lock:
            if self.bp is None and self.task is None:
                if self.state in ("starting", "stopping", "error"):
                    self.state, self.message = "stopped", ""
                return
            self.state, self.message = "stopping", ""
        bp, task = self.bp, self.task
        if task is not None:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        if bp is not None:
            try:
                await bp.shutdown()
            except Exception as e:
                log(f"خطا هنگام قطع: {e!r}")
        self.bp, self.task = None, None
        self.state, self.message = "stopped", ""
        if getattr(self, "tor_task", None) is not None and not self.tor_task.done():
            log("Tor: خاموش شدن همراه با قطع اتصال")
            self.tor_task.cancel()
            self.bg.add(asyncio.ensure_future(self._stop_tor()))
            self.tor_task, self.tor = None, None

    async def manual_switch(self) -> None:
        if self.bp is not None:
            self.bp.spawn(self.bp.manual_switch())     # در مجموعه‌ی کارهای خودِ موتور: با shutdown() لغو می‌شود

    async def scan(self, n: int) -> None:
        if self.bp is not None:
            self.bp.spawn(self.bp.scan(n))

    async def rescan(self, n: int = 6) -> None:
        if self.bp is not None:
            self.bp.spawn(self.bp.rescan(n))

    @staticmethod
    def xray_path_guess(a) -> str:
        exe = "xray.exe" if os.name == "nt" else "xray"
        return a.xray_path or (str(HOME / exe))

    # ----- ابزارها -----
    async def run_tool(self, name: str) -> None:
        if self.tools.get(name, {}).get("state") == "running":
            return
        self.tools[name] = {"state": "running", "message": ""}
        a_eff = self.effective_args()
        try:
            if name == "doctor":
                lines: list = []
                await doctor(a_eff, emit=lines.append)
                self.tool_out = "\n".join(lines)
                self.tools[name] = {"state": "done", "message": ""}
            elif name == "leaktest":
                bp = self.bp
                pp = bp.live_http_port() if bp is not None else None
                tun_on = bool(bp is not None and bp.tun_state == "on")
                gd = (bp.opts.get("asset_dir") if bp is not None else None) or find_geo(self.xray_path_guess(a_eff))
                lines = await arun(leak_test, pp, tun_on, gd)
                self.tool_out = "\n".join(lines)
                bad = sum(1 for x in lines if x.startswith("⚠"))
                self.tools[name] = {"state": "done", "message": f"{bad} مورد نشت" if bad else "نشتی دیده نشد"}
            elif name == "update_xray":
                bp = self.bp
                p = await ensure_xray(a_eff, force=True, proxy_port=bp.live_http_port() if bp is not None else None)
                self.tools[name] = {"state": "done", "message": f"Xray به‌روز شد: {p}"}
            elif name == "install_singbox":
                bp = self.bp
                p = await ensure_singbox(a_eff, force=True, proxy_port=bp.live_http_port() if bp is not None else None)
                self.tools[name] = {"state": "done", "message": f"sing-box نصب شد: {p}"}
            elif name == "install_tor":
                p = await arun(install_tor)
                if not p:
                    raise EngineError("نصب Tor ناموفق بود")
                self.tools[name] = {"state": "done", "message": f"Tor نصب شد: {p}"}
            elif name == "tor_refresh":
                m = self.tor if self.tor is not None else TorManager(a_eff)
                store = load_bridge_store()
                ts = m._transports() or list(TOR_TRANSPORTS)
                got = await m.fetch_bridges(store, ts)
                if self.tor is not None:
                    self.tor.refresh_at = time.time() + TOR_BRIDGE_TTL
                self.tools[name] = {"state": "done", "message": f"پل تازه: {got}"}
        except EngineError as e:
            self.tools[name] = {"state": "error", "message": str(e)}
        except Exception as e:
            self.tools[name] = {"state": "error", "message": repr(e)}

    # ----- API پنل -----
    async def api(self, name: str, data: dict) -> tuple:
        if not isinstance(data, dict):             # بدنه‌ی نامعتبر (null/لیست/عدد) = ۴۰۰، نه استثنا
            data = {}
        if name == "stats":                       # پنل صفحه‌ی «آمار» را با POST /api/stats می‌خواند
            return 200, self.stats_report()
        if name == "doctorwebreport":             # گزارش کاملِ آخرین اجرای دکتر وب (برای دکمه‌ی کپی)
            try:
                txt = (HOME / "doctor-web.txt").read_text(encoding="utf-8", errors="ignore")
            except OSError:
                txt = ""
            return 200, {"report": txt[-20000:]}
        if name == "profile":
            prof = data.get("name")
            # نام پروفایل‌های تنظیمات هم پذیرفته می‌شود تا /api/profile با هر دو نام‌گذاری کار کند
            if prof in ("balanced", "gaming", "download", "stable"):
                cfg = load_config()
                cfg["profile"] = prof
                save_config(cfg)
                log(f"🎯 پروفایل اعمال شد: {prof}")
                return 200, {"ok": True}
            if prof not in ("speed", "secure", "censored", "paranoid"):
                return 400, {"error": "bad_profile"}
            cfg = load_config()
            if prof == "speed":
                cfg["profile"] = "balanced"; cfg["tor"] = False; cfg["system_proxy"] = True
            elif prof == "secure":
                cfg["profile"] = "stable"; cfg["tor"] = True; cfg["kill_switch"] = True
            elif prof == "paranoid":
                cfg["profile"] = "stable"; cfg["tor"] = True; cfg["kill_switch"] = True
                cfg["block_ads"] = True; cfg["system_proxy"] = True
                bopts = getattr(self.bp, "opts", None)   # بدون راه‌اندازی مجدد: سوییچ بعدی اعمال می‌کند
                if bopts is not None:
                    bopts["paranoid"] = True
            else:
                cfg["profile"] = "safe"; cfg["tor"] = True
                cfg["tor_transport"] = "auto"; cfg["kill_switch"] = True
            if prof != "paranoid":
                bopts = getattr(self.bp, "opts", None)
                if bopts is not None:
                    bopts["paranoid"] = False
            save_config(cfg)
            if getattr(self, "tor", None) is not None:
                self.sync_tor()
            log(f"🎯 پروفایل اعمال شد: {prof}")
            return 200, {"ok": True}
        if name == "connect":
            self.spawn(self.connect())
            return 200, {"ok": True}
        if name == "disconnect":
            self.spawn(self.disconnect())
            return 200, {"ok": True}
        if name == "use":
            key = data.get("key")
            bp = self.bp
            if not isinstance(key, str) or not key or bp is None or self.state not in ("starting", "running"):
                return 409, {"error": "not_running"}
            try:
                ok, code = await asyncio.wait_for(bp.use_node(key), 45)
            except asyncio.TimeoutError:
                return 504, {"error": "failed"}
            return (200, {"ok": True, "code": code}) if ok else (409, {"error": code})
        if name in ("testnode", "nodelink"):
            key = data.get("key")
            bp = self.bp
            if not isinstance(key, str) or not key or bp is None or self.state not in ("starting", "running"):
                return 409, {"error": "not_running"}
            n = bp.pool.get(key)
            if n is None:
                return 409, {"error": "not_found"}
            if name == "nodelink":
                return 200, {"ok": True, "link": n.uri, "qr": qr_matrix(n.uri) if data.get("qr") else None}
            try:
                ok, res = await asyncio.wait_for(bp.test_one(key), 60)
            except asyncio.TimeoutError:
                return 504, {"error": "failed"}
            return (200, {"ok": True, **res}) if ok else (409, {"error": res})
        if name == "lanqr":
            info = self.bp.lan_info() if self.bp is not None else {"state": "off"}
            if info.get("state") != "on" or not info.get("pw"):
                return 409, {"error": "lan_off"}
            link = "http://{}:{}@{}:{}".format(info["user"], info["pw"], info["ip"], info["http"])
            return 200, {"ok": True, "link": link, "socks": "socks5://{}:{}@{}:{}".format(info["user"], info["pw"], info["ip"], info["socks"]), "qr": qr_matrix(link)}
        if name == "settings":
            ui_in = data.get("settings", {})
            if not isinstance(ui_in, dict):          # null/عدد/رشته = درخواست نامعتبر، نه کرش
                return 400, {"error": "تنظیمات نامعتبر است"}
            try:
                cfg = cfg_from_ui(ui_in, load_config(), self.base.dash_port or 10810)
            except ValueError as e:
                return 400, {"error": str(e)}
            msg = ""
            if "autostart" in ui_in and bool(cfg.get("autostart")) != bool(load_config().get("autostart", False)):
                ok_, msg = await arun(autostart_set, bool(cfg["autostart"]))
                if not ok_:
                    cfg["autostart"] = bool(load_config().get("autostart", False))      # اعمال نشد: وضعیت قبلی می‌ماند
                    return 400, {"error": msg}
            save_config(cfg)
            running = self.state in ("starting", "running")
            if data.get("apply") and running:
                async def restart():
                    await self.disconnect()
                    await self.connect()
                self.spawn(restart())
            elif running:
                self.restart_needed = True
            if self.bp is not None:
                _NOTIFY["on"] = bool(cfg.get("notify", True))
            self.sync_tor()          # تغییر «tor» بلافاصله اعمال می‌شود؛ بقیه تنظیمات با اتصال بعدی
            return 200, {"ok": True, "settings": ui_settings(cfg), "restart": bool(data.get("apply") and running), "msg": msg}
        if name == "tor_toggle":
            cfg = load_config()
            cfg["tor"] = not bool(cfg.get("tor", False))
            save_config(cfg)
            self.sync_tor()          # روشن/خاموش شدن فوری Tor بدون تغییر بقیه تنظیمات
            return 200, {"ok": True, "settings": ui_settings(cfg), "tor": cfg["tor"]}
        if name == "update":
            manifest = str(data.get("url", "")).strip()
            if not manifest.startswith(("http://", "https://")):
                return 400, {"error": "bad_url"}
            status, msg = await arun(app_self_update, manifest, Path(__file__).name,
                                     self.socks_port if self.state in ("starting", "running") else None)
            return 200, {"ok": status in ("updated", "up_to_date"), "status": status, "version": msg}
        if name == "tor_refresh":
            if self.tor is None:
                return 409, {"error": "tor_off"}
            self.spawn(self.run_tool("tor_refresh"))
            return 200, {"ok": True}
        if name == "backup":
            return 200, {"ok": True, "backup": make_backup()}
        if name == "restore":
            try:
                res = apply_backup(data.get("backup"))
            except ValueError as e:
                return 400, {"error": str(e)}
            if self.state in ("starting", "running"):
                self.restart_needed = True
            return 200, {"ok": True, **res, "settings": self.get_settings(), **self.mine_list()}
        if name == "subrefresh":
            if self.bp is None:
                return 409, {"error": "not_running"}
            self.bp.last_mine = time.time()
            self.bp.spawn(self.bp.add_mine())
            return 200, {"ok": True}
        if name == "mine":
            lines = mine_read()
            invalid = 0
            added = 0
            if data.get("clear"):
                lines = []
            elif isinstance(data.get("remove"), int):
                if 0 <= data["remove"] < len(lines):
                    lines.pop(data["remove"])
            elif isinstance(data.get("add"), (list, tuple)):      # چند لینک یک‌جا (پنل همیشه رشته می‌فرستد)
                for item in data["add"]:
                    if isinstance(item, str):
                        for ln in item.splitlines():
                            ln = ln.strip()
                            if not ln or ln.startswith("#"):
                                continue
                            ok = ln.lower().startswith(("http://", "https://")) or parse_any(ln) is not None
                            if ok and ln not in lines:
                                lines.append(ln)
                                added += 1
                            elif not ok:
                                invalid += 1
            elif isinstance(data.get("add"), str):
                for ln in data["add"].splitlines():
                    ln = ln.strip()
                    if not ln or ln.startswith("#"):
                        continue
                    ok = ln.lower().startswith(("http://", "https://")) or parse_any(ln) is not None
                    if ok and ln not in lines:
                        lines.append(ln)
                        added += 1
                    elif not ok:
                        invalid += 1
            mine_write(lines)
            if self.bp is not None and (added or data.get("remove") is not None or data.get("clear")):
                self.restart_needed = True
                mine, subs = mine_read_split()
                self.bp.a.mine, self.bp.a.mine_sub = mine, subs
                if added:
                    self.bp.spawn(self.bp.add_mine())
            return 200, {"ok": True, "added": added, "invalid": invalid, **self.mine_list()}
        if name == "tool":
            tname = data.get("name")
            if tname in ("doctor", "update_xray", "install_singbox", "leaktest", "install_tor", "tor_refresh"):
                self.spawn(self.run_tool(tname))
                return 200, {"ok": True}
            if tname == "tor":                     # برخی کلاینت‌ها نام ابزار را «tor» می‌فرستند
                self.spawn(self.run_tool("tor_refresh"))
                return 200, {"ok": True}
            return 400, {"error": "unknown tool"}
        if name == "quit":
            self.quitting = True
            self.quit_event.set()
            return 200, {"ok": True}
        return 404, {"error": "unknown"}


def mine_read_split() -> tuple:
    mine, subs = [], []
    for ln in mine_read():
        (subs if ln.lower().startswith(("http://", "https://")) else mine).append(ln)
    return mine, subs


UNINSTALL_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\{B7C3F6E2-5A41-4C0B-9E6D-5B0F3A7D2C11}_is1"


def uninstall_reg_info(exe_dir: Optional[str] = None) -> dict:
    """اطلاعات ردیف «Programs and Features» برای SmartBypass (کنترل‌پنل ویندوز).

    اگر نصب‌کننده (Inno Setup) کلید Uninstall را ننوشته باشد یا ناقص باشد، برنامه خودش
    آن را کامل می‌کند تا حذف از کنترل‌پنل همیشه کار کند.
    """
    d = exe_dir or str(Path(sys.executable).resolve().parent)
    return {
        "DisplayName": "SmartBypass",
        "DisplayVersion": VERSION,
        "Publisher": "SmartBypass",
        "DisplayIcon": str(Path(d) / "SmartBypass.exe") + ",0",
        "InstallLocation": d,
        "UninstallString": str(Path(d) / "unins000.exe"),
        "QuietUninstallString": str(Path(d) / "unins000.exe") + " /SILENT",
        "URLInfoAbout": "https://github.com/cloudlocki9020/SmartBypass",
        "NoModify": 1,
        "NoRepair": 1,
    }


def register_uninstall(exe_dir: Optional[str] = None) -> bool:
    """اگر SmartBypass با نصب‌کننده نصب شده و ردیف Uninstall در کنترل‌پنل نیست، بسازش.

    فقط وقتی که unins000.exe کنار exe باشد (نصب واقعی) کار می‌کند؛ نسخه‌ی پرتابل دست نمی‌خورد.
    """
    if os.name != "nt":
        return False
    info = uninstall_reg_info(exe_dir)
    unins = Path(info["UninstallString"])
    if not unins.is_file():
        return False
    try:
        import winreg
    except Exception:
        return False
    try:
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, UNINSTALL_KEY, 0, winreg.KEY_READ) as k:
                winreg.QueryValueEx(k, "DisplayName")
                return True          # از قبل هست
        except OSError:
            pass
        with winreg.CreateKeyEx(winreg.HKEY_LOCAL_MACHINE, UNINSTALL_KEY, 0,
                                winreg.KEY_WRITE | winreg.KEY_WOW64_64KEY) as k:
            for name, val in info.items():
                winreg.SetValueEx(k, name, 0,
                                  winreg.REG_DWORD if isinstance(val, int) else winreg.REG_SZ, val)
        return True
    except Exception as e:
        log_exc("register_uninstall", e)
        return False


def _tray_badge(im, on: bool, size: int = 64):
    """یک نقطه‌ی رنگیِ وضعیت گوشه‌ی آیکون تری: سبز = وصل، خاکستری = قطع.

    نقطه با حاشیه‌ی روشن/تیره کشیده می‌شود تا روی هر پس‌زمینه‌ای (نوار وظیفه‌ی روشن یا تیره) دیده شود.
    """
    try:
        from PIL import ImageDraw
    except Exception:
        return im
    d = ImageDraw.Draw(im)
    r = max(3, round(size * 0.13))        # شعاع نقطه (روی ۱۶px هم دیده می‌شود)
    cx, cy = size - r - 1, size - r - 1   # گوشه‌ی پایین-راست
    ring = max(1, r // 3)
    d.ellipse((cx - r - ring, cy - r - ring, cx + r + ring, cy + r + ring), fill=(255, 255, 255, 235))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(34, 197, 94, 255) if on else (148, 163, 184, 255))
    return im


def _tray_icon_image(on: bool, size: int = 64, badge: bool = True):
    """تصویر آیکون تری: اگر logo.png/icon.png باشد همان، وگرنه آیکون هندسیِ پیش‌فرض.

    حالت «قطع» کمی بی‌رنگ‌تر است و یک نقطه‌ی رنگی وضعیت (سبز=وصل، خاکستری=قطع) روی آیکون می‌نشیند
    تا در نوار وظیفه بی‌نگاه‌کردن به منو هم بشود فهمید وصل است یا نه.
    """
    try:
        from PIL import Image, ImageDraw
    except Exception:
        return None
    out = None
    try:
        for cand in _logo_candidates() + [p.with_name("icon.png") for p in _logo_candidates()]:
            try:
                if cand.exists() and cand.is_file():
                    im = Image.open(cand).convert("RGBA")
                    if im.size != (size, size):
                        im = im.resize((size, size))
                    if not on:
                        r, g, b, a = im.split()
                        r, g, b = (c.point(lambda v: int(v * 0.45 + 40)) for c in (r, g, b))
                        im = Image.merge("RGBA", (r, g, b, a))
                    out = im
                    break
            except Exception:
                continue
    except Exception:
        pass
    if out is None:
        out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        dr = ImageDraw.Draw(out)
        pad = max(2, size // 16)
        dr.ellipse((pad, pad, size - pad, size - pad), fill=(45, 212, 191, 255) if on else (90, 100, 120, 255))
        dr.ellipse((size // 3, size // 3, size * 2 // 3, size * 2 // 3), fill=(11, 18, 32, 255))
    return _tray_badge(out, on, size) if badge else out


TRAY_LABELS = {
    "fa": {
        "toggle": "اتصال / قطع",
        "tor": "شبکه‌ی Tor",
        "open": "باز کردن پنل",
        "settings": "تنظیمات",
        "rescan": "اسکن مجدد کانفیگ‌ها",
        "restart": "راه‌اندازی دوباره‌ی موتور",
        "doctor": "دکتر وب (تعمیر شبکه)",
        "copy_link": "کپی آدرس پروکسی",
        "open_log": "نمایش لاگ",
        "quit": "خروج",
    },
    "en": {
        "toggle": "Connect / Disconnect",
        "tor": "Tor network",
        "open": "Open panel",
        "settings": "Settings",
        "rescan": "Rescan configs",
        "restart": "Restart engine",
        "doctor": "Web Doctor (repair network)",
        "copy_link": "Copy proxy address",
        "open_log": "Show log",
        "quit": "Quit",
    },
}


def tray_lang() -> str:
    """زبان منوی تری از تنظیمات برنامه (gui_lang)؛ هر چیز جز en → fa."""
    try:
        lg = str(load_config().get("gui_lang", "fa") or "fa").lower()
    except Exception:
        lg = "fa"
    return "en" if lg.startswith("en") else "fa"


def tray_labels(lang: str = None) -> dict:
    """برچسب‌های منوی تری به زبان انتخاب‌شده (fa/en)."""
    lg = (lang or tray_lang() or "fa").lower()
    lg = "en" if lg.startswith("en") else "fa"
    return dict(TRAY_LABELS[lg])


def tray_menu_spec(sup, url: str, lang: str = None) -> list:
    """توصیف منوی راست‌کلیک تری: [(id, برچسب, callback, {options})] — بدون pystray تا تست‌پذیر باشد.

    lang: زبان منو (fa/en)؛ خالی = از تنظیمات برنامه (gui_lang) خوانده می‌شود.
    options: checked (تابع/مقدار بولین)، enabled (تابع/مقدار)، default، visible.
    """
    def _state(*_a) -> str:
        try:
            return str(getattr(sup, "state", "") or "stopped")
        except Exception:
            return "stopped"

    def _connected(*_a) -> bool:
        return _state() in ("running", "starting")

    def _tor_on(*_a) -> bool:
        try:
            if getattr(sup, "tor", None) is not None and getattr(sup.tor, "state", "") in ("running", "starting"):
                return True
            return bool(load_config().get("tor", False))
        except Exception:
            return False

    def _toggle(*_a):
        if _connected():
            sup.spawn(sup.disconnect())
        else:
            sup.spawn(sup.connect())

    def _tor_toggle(*_a):
        cfg = load_config()
        cfg["tor"] = not bool(cfg.get("tor", False))
        save_config(cfg)
        try:
            sup.sync_tor()
        except Exception as e:
            log_exc("tray_tor_toggle", e)

    def _rescan(*_a):
        try:
            fn = getattr(sup, "rescan", None) or getattr(sup, "scan", None)
            if fn is not None:
                sup.spawn(fn(6))
        except Exception as e:
            log_exc("tray_rescan", e)

    def _doctor(*_a):
        async def _dw():
            try:
                await arun(doctor_web, lambda m: log(m))
            except Exception as e:
                log_exc("دکتر وب", e)
        try:
            sup.spawn(_dw())
        except Exception as e:
            log_exc("tray_doctor", e)

    def _settings(*_a):
        open_panel(url.rstrip("/") + "/#set")

    def _copy_link(*_a):
        try:
            cfg = load_config()
            hp = int(cfg.get("http_port", 10809) or 10809)
            sp = int(cfg.get("socks_port", 10808) or 10808)
            txt = f"http://127.0.0.1:{hp}  socks5://127.0.0.1:{sp}"
            try:
                import subprocess as _sp
                _sp.run(["powershell", "-NoProfile", "-Command", f"Set-Clipboard -Value '{txt}'"],
                        capture_output=True, timeout=8, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            except Exception:
                pass
            notify("SmartBypass", txt)
        except Exception as e:
            log_exc("tray_copy_link", e)

    def _restart(*_a):
        """راه‌اندازی دوباره‌ی موتور: قطع و اتصال مجدد (بدون بستن پنل)."""
        async def _rr():
            try:
                await sup.disconnect()
                await sup.connect()
            except Exception as e:
                log_exc("tray_restart", e)
        try:
            sup.spawn(_rr())
        except Exception as e:
            log_exc("tray_restart", e)

    def _open_log(*_a):
        try:
            p = HOME / "log.txt"
            if p.exists():
                if os.name == "nt":
                    os.startfile(str(p))            # noqa: S606 - فایل لاگ خودِ برنامه
                else:
                    open_panel("file://" + str(p))
        except Exception as e:
            log_exc("tray_open_log", e)

    def _quit_all(*_a):
        """خروج از تری = خروج کامل از برنامه (پنل و پروسه بسته می‌شوند و finally پاک‌سازی می‌کند)."""
        try:
            sup.quitting = True
            sup.quit_event.set()
        except Exception:
            pass

    t = tray_labels(lang or tray_lang())
    return [
        ("toggle", t["toggle"], _toggle, {"default": True, "checked": _connected}),
        ("tor", t["tor"], _tor_toggle, {"checked": _tor_on}),
        ("sep1", None, None, {}),
        ("open", t["open"], lambda *_a: open_panel(url), {}),
        ("settings", t["settings"], _settings, {}),
        ("rescan", t["rescan"], _rescan, {"enabled": _connected}),
        ("restart", t["restart"], _restart, {"enabled": _connected}),
        ("sep2", None, None, {}),
        ("doctor", t["doctor"], _doctor, {}),
        ("copy_link", t["copy_link"], _copy_link, {}),
        ("open_log", t["open_log"], _open_log, {}),
        ("sep3", None, None, {}),
        ("quit", t["quit"], _quit_all, {}),
    ]


def start_tray(sup, url: str) -> None:
    """آیکون system tray با منوی راست‌کلیک کامل (اختیاری؛ اگر pystray/Pillow نبود، بی‌صدا رد می‌شود)."""
    try:
        import threading as _th
        import pystray
    except Exception:
        return

    def _build_menu(lang: str):
        """منوی تری به زبان داده‌شده (fa/en) — با تغییر زبان برنامه، دوباره ساخته می‌شود."""
        items = []
        for mid, label, cb, opts in tray_menu_spec(sup, url, lang=lang):
            if mid.startswith("sep"):
                items.append(pystray.Menu.SEPARATOR)
                continue
            kw = {}
            if "checked" in opts:
                kw["checked"] = opts["checked"]
            if "enabled" in opts:
                kw["enabled"] = opts["enabled"]
            if opts.get("default"):
                kw["default"] = True
            items.append(pystray.MenuItem(label, cb, **kw))
        return pystray.Menu(*items)

    try:
        lang_now = tray_lang()
        ic = pystray.Icon("SmartBypass", _tray_icon_image(False), "SmartBypass", _build_menu(lang_now))
    except Exception as e:
        log_exc("start_tray", e)
        return

    def poll():
        nonlocal lang_now
        while not sup.quit_event.is_set():
            try:
                ic.icon = _tray_icon_image(sup.state == "running")
            except Exception:
                pass
            try:                                  # زبان برنامه عوض شد؟ منو را به همان زبان بازبساز
                lg = tray_lang()
                if lg != lang_now:
                    lang_now = lg
                    ic.menu = _build_menu(lg)
                    ic.update_menu()
            except Exception:
                pass
            # threading.Event.wait(ثانیه) — قبلاً آرگومان به asyncio.Event داده می‌شد و TypeError می‌داد
            # و نخ تری همان اول می‌مرد (آیکون تری هیچ‌وقت به‌روز نمی‌شد و «خروج» از تری کار نمی‌کرد).
            try:
                sup.quit_event.wait(2.0)
            except Exception:
                time.sleep(2.0)
        try:
            ic.stop()
        except Exception:
            pass

    _th.Thread(target=ic.run, daemon=True).start()
    _th.Thread(target=poll, daemon=True).start()


async def gui_main(a) -> None:
    port0 = a.dash_port or 10810
    if await arun(panel_alive, port0):          # همین الان یک پنل روی این پورت بالاست: همان را باز کن
        url0 = f"http://127.0.0.1:{port0}/"
        log(f"پنل از قبل در حال اجراست: {url0}")
        if not a.no_browser:
            open_panel(url0)
        return
    sup = Supervisor(a)
    port = None
    for p in range(port0, min(port0 + 20, 65536)):
        try:
            await sup.dash.start(p)
            port = p
            break
        except OSError:
            continue
    if port is None:
        owner = await arun(port_owner, port0)
        raise EngineError(f"پورت پنل ({port0}) مشغول است" + (f" — توسط {owner}" if owner else "") + ". با --dash-port پورت دیگری بدهید.")
    if port != port0:
        log(f"⚠ پورت پنل {port0} مشغول بود؛ از {port} استفاده شد")
    a.dash_port = port
    write_panel_info(port)
    try:                                        # ردیف حذف در کنترل‌پنل ویندوز همیشه موجود باشد
        register_uninstall()
    except Exception as e:
        log_exc("register_uninstall", e)
    url = f"http://127.0.0.1:{port}/"
    log(f"🖥 پنل گرافیکی: {url}")
    if not a.no_browser:
        open_panel(url)
    start_tray(sup, url)
    cfg = load_config()
    if cfg.get("gui_autoconnect", True) and not getattr(a, "no_autoconnect", False):
        sup.spawn(sup.connect())
    try:
        await sup.quit_event.wait()
    finally:
        try:
            await sup.disconnect()
        except Exception as e:                 # خروج باید در هر حالتی kill switch را بردارد
            log(f"خطا هنگام قطع در خروج: {e!r}")
        for t in list(sup.bg):
            t.cancel()
        if sup.dash.server is not None:
            sup.dash.server.close()
        try:
            await arun(ks_cleanup_on_exit)
        except Exception as e:
            log(f"خطا در پاک‌سازی kill switch هنگام خروج: {e!r}")
        try:
            (HOME / "panel.json").unlink(missing_ok=True)
        except OSError:
            pass


_HTTP_RE = re.compile(r"https?://[^\s<>\"'`]+")


def _public_urls() -> list:
    return [m_ for u in DEFAULT_SOURCES for m_ in mirrors(u)] + [URL_204, TRACE_URL, CHECK_URL] + list(GEO_URLS.values())


def redact(text: str) -> str:
    """اطلاعات محرمانه را از متن گزارش پاک می‌کند:
    لینک‌های کانفیگ (UUID/رمز)، آدرس‌های http(s) غیرعمومی (ساب شخصی با توکن در مسیر/کوئری؛ فقط دامنه می‌ماند)،
    و پوشه‌ی خانه‌ی کاربر (نام کاربری سیستم). آدرس سورس‌های پیش‌فرضِ برنامه می‌ماند تا عیب‌یابی ممکن باشد."""
    text = URI_RE.sub(lambda m_: m_.group(0).split("://", 1)[0] + "://<redacted>", text)
    known = _public_urls()

    def url(m_):
        raw = m_.group(0)
        u = raw.rstrip(".,:;)")                                       # «آدرس:» یا «آدرس.» در متن گزارش
        tail = raw[len(u):]
        if len(u) >= 25 and any(k.startswith(u) for k in known):      # حتی اگر برای نمایش کوتاه شده باشد
            return raw
        pu = urlparse(u)
        return f"{pu.scheme}://{pu.netloc.rsplit('@', 1)[-1]}/<redacted>" + tail
    text = _HTTP_RE.sub(url, text)
    try:
        home = str(Path.home())
        if len(home) > 3:
            for h in {home, home.replace("\\", "/")}:
                text = text.replace(h, "~")
    except RuntimeError:
        pass
    return text


async def doctor(a, emit=None) -> int:
    emit = emit or (lambda s_: print(s_, flush=True))
    rep_: list = []
    fails = 0

    def say(ok, msg: str) -> None:
        nonlocal fails
        if ok is False:
            fails += 1
        line = f"{'✅' if ok else ('⚠' if ok is None else '❌')} {msg}"
        rep_.append(line)
        emit(line)

    emit(f"SmartBypass v{VERSION} — بررسی سلامت (doctor)\n")
    say(sys.version_info >= (3, 9), f"Python {platform.python_version()} روی {platform.system()} {platform.machine()}")
    exe = "xray.exe" if os.name == "nt" else "xray"
    xray = a.xray_path or shutil.which("xray") or (str(HOME / exe) if (HOME / exe).exists() else None)
    if xray:
        try:
            r = subprocess.run([xray, "version"], capture_output=True, timeout=10, text=True)
            say(r.returncode == 0, f"Xray: {(r.stdout.splitlines() or ['?'])[0][:80]}  ({xray})")
        except Exception as e:
            say(False, f"Xray اجرا نشد: {e}")
    else:
        say(None, "Xray پیدا نشد؛ هنگام اجرای عادی خودش دانلود می‌شود (یا --xray-path بدهید)")
    sbx = find_singbox(a)
    if sbx:
        try:
            r = subprocess.run([sbx, "version"], capture_output=True, timeout=10, text=True)
            say(r.returncode == 0, f"sing-box: {(r.stdout.splitlines() or ['?'])[0][:80]}  ({sbx})")
        except Exception as e:
            say(False, f"sing-box اجرا نشد: {e}")
    else:
        say(None, "sing-box پیدا نشد (فقط برای Hysteria2/TUIC لازم است؛ هنگام نیاز خودش دانلود می‌شود یا --install-singbox)")
    geo = find_geo(xray or "xray")
    if geo and xray:
        okg = await arun(validate_geo, xray, {"routing": True, "direct_domains": ["domain:ir"], "geo": True, "asset_dir": geo})
        say(okg, f"فایل‌های geo ({geo}) " + ("معتبرند" if okg else "را Xray نپذیرفت؛ فقط .ir و فهرست داخلی مستقیم می‌رود"))
    else:
        say(None, "فایل‌های geo پیدا نشد؛ اجرای عادی فهرست ایران را دانلود می‌کند (وگرنه فقط .ir و فهرست داخلی مستقیم است)")
    for nm, p in (("HTTP", a.http_port), ("SOCKS", a.socks_port), ("داشبورد", a.dash_port)):
        if not p:
            continue
        try:
            with socket.socket() as sk:
                sk.bind(("127.0.0.1", p))
            say(True, f"پورت {nm} ({p}) آزاد است")
        except OSError:
            owner = await arun(port_owner, p)
            say(False, f"پورت {nm} ({p}) مشغول است" + (f" — توسط {owner}" if owner else " (نسخه‌ی دیگری در حال اجراست؟)"))
    if (HOME / "sysproxy.json").exists():
        say(None, "اجرای قبلی تمیز بسته نشده؛ اگر اینترنت قطع است: python smartbypass.py --reset-proxy")
    nid = net_id()
    say(nid != "offline", f"شبکه‌ی فعلی: {nid}")
    say(await local_ok(), f"اتصال محلی (TCP به {LOCAL_CHECK[0]})")
    ips = await arun(doh_resolve, "example.com", None)
    say(True if ips else None, "DoH (رزولوی امن) " + ("در دسترس است" if ips else "جواب نداد؛ در دسترس بودنش فقط از پشت فیلترشکن ممکن است"))
    for src in a.source:
        got: list = []
        for u in mirrors(src):
            r = await arun(http_get, u, None, 25.0, True, 40 << 20)
            if 200 <= r.status < 300 and r.body:
                got = extract_uris(r.body.decode("utf-8", "ignore"))
                break
        if got:
            cnt = collections.Counter(x.split("://")[0] for x in got)
            say(True, f"سورس {src[:70]}: {len(got)} لینک ({', '.join(f'{k}:{v}' for k, v in cnt.items())})")
        else:
            say(False, f"سورس {src[:70]} در دسترس نیست یا لینکی ندارد (مستقیم و آینه امتحان شد)")
    try:
        d = json.loads(CACHE.read_text())
        age = (time.time() - CACHE.stat().st_mtime) / 3600
        wins = {k[4:]: v[0] for k, v in d.get("know", {}).get(nid, {}).items() if k.startswith("win=")}
        say(True, f"انبار: {len(d.get('pool', []))} رکورد خوب، {len(d.get('dead', {}))} دورریخته، "
                  f"آخرین ذخیره {age:.1f} ساعت پیش، راهبردهای موفقِ این شبکه: {wins or '—'}")
    except Exception:
        say(None, "هنوز انباری ذخیره نشده (اولین اجرا؟)")
    mine = list(getattr(a, "mine", None) or [])
    subs = list(getattr(a, "mine_sub", None) or [])
    if mine or subs:
        okn = sum(1 for u in mine if parse_any(u))
        say(okn == len(mine), f"کانفیگ‌های شخصی: {okn}/{len(mine)} معتبر، {len(subs)} ساب شخصی")
    try:
        HOME.mkdir(parents=True, exist_ok=True)
        body = "\n".join(rep_) + "\n\n--- لاگ همین اجرا ---\n" + "\n".join(LOGS)
        lf = HOME / "log.txt"
        if lf.exists():
            body += "\n\n--- انتهای لاگ اجراهای قبلی ---\n" + "\n".join(lf.read_text(encoding="utf-8", errors="ignore").splitlines()[-200:])
        cf = HOME / "crash.txt"
        if cf.exists():
            body += "\n\n--- خطاهای ثبت‌شده (crash.txt؛ آخرین‌ها) ---\n" + "\n".join(cf.read_text(encoding="utf-8", errors="ignore").splitlines()[-120:])
        path = HOME / "report.txt"
        atomic_write(path, redact(body))
        emit(f"\nگزارش (بدون لینک کانفیگ و اطلاعات محرمانه) ذخیره شد: {path}\nاگر مشکلی دارید همین فایل را بفرستید.")
    except OSError:
        pass
    emit("\n" + ("همه چیز سالم است." if not fails else f"{fails} مورد نیاز به رسیدگی دارد."))
    return 1 if fails else 0


async def amain(a) -> None:
    try:
        await _amain(a)
    except EngineError as e:
        sys.exit(str(e))


async def _amain(a) -> None:
    if getattr(a, "doctor", False):
        sys.exit(await doctor(a))
    if getattr(a, "update_xray", False):
        path = await ensure_xray(a, force=True)
        try:
            ver = subprocess.run([path, "version"], capture_output=True, text=True, timeout=10).stdout.splitlines()[0]
        except Exception:
            ver = "?"
        print(f"Xray به‌روز شد: {ver}\n{path}")
        return
    if getattr(a, "install_singbox", False):
        path = await ensure_singbox(a, force=True)
        try:
            ver = subprocess.run([path, "version"], capture_output=True, text=True, timeout=10).stdout.splitlines()[0]
        except Exception:
            ver = "?"
        print(f"sing-box نصب شد: {ver}\n{path}")
        return
    if getattr(a, "install_tor", False):
        path = await arun(install_tor)
        if not path:
            sys.exit("نصب Tor ناموفق بود")
        print(f"Tor نصب شد: {path}")
        return
    if getattr(a, "tor_refresh", False):
        m = TorManager(a)
        store = load_bridge_store()
        ts = m._transports() or list(TOR_TRANSPORTS)
        got = await m.fetch_bridges(store, ts)
        print(f"گرفتن پل: {got} خط تازه — "
              + "; ".join(f"{t}: {len(pick_bridges(store, t, 999))}" for t in ts))
        return
    if getattr(a, "tor_only", False):
        m = TorManager(a)
        ok = await m.start()
        try:
            if not ok:
                sys.exit(f"Tor وصل نشد: {m.last_err}")
            print(f"🟢 Tor فعال: SOCKS 127.0.0.1:{m.socks_port} | کنترل {m.control_port} "
                  f"| پل‌های پشتیبان هر ۶ ساعت تازه می‌شوند")
            await arun(STOP.wait)
        finally:
            await m.stop()
        return
    xray = await ensure_xray(a)
    b = Bypass(a, xray)
    try:
        if a.scan_only:
            good = await b.scan(stop_after=a.test_limit)
            for n in sorted(good, key=lambda n: -n.score())[:15]:
                print(f"{n.score():6.1f}  {n.latency:5.0f}ms  {n.speed:6.1f}Mbps  {n.loc:3}  {n.name[:40]}")
            return
        await b.run()
    finally:
        await b.shutdown()


def main() -> None:
    ap = argparse.ArgumentParser(description="SmartBypass - فیلترشکن هوشمند v2ray")
    ap.add_argument("--source", action="append", help="لینک ساب / فایل متنی / t.me/s/CHANNEL (قابل تکرار)")
    ap.add_argument("--sources-file", help="فایل متنی با یک سورس در هر خط")
    ap.add_argument("--http-port", type=int, default=10809)
    ap.add_argument("--socks-port", type=int, default=10808)
    ap.add_argument("--dash-port", type=int, default=10810, help="پورت داشبورد (0 = خاموش)")
    ap.add_argument("--system-proxy", action="store_true", help="تنظیم خودکار پروکسی سیستم")
    ap.add_argument("--min-speed", type=float, default=1.0, help="حداقل سرعت قابل قبول (Mbps)")
    ap.add_argument("--max-latency", type=float, default=3000, help="حداکثر تأخیر قابل قبول (ms)")
    ap.add_argument("--interval", type=float, default=10, help="فاصله چک سلامت (ثانیه)")
    ap.add_argument("--speed-interval", type=float, default=60, help="فاصله تست سرعت فعال (ثانیه)")
    ap.add_argument("--upgrade-interval", type=float, default=150, help="فاصله‌ی بررسی ارتقا به آماده‌باش (ثانیه)")
    ap.add_argument("--busy-mbps", type=float, default=1.5, help="بالاتر از این ترافیک، تست سرعت فعال انجام نمی‌شود")
    ap.add_argument("--rescan", type=float, default=0,
                    help="جست‌وجوی اجباری رکورد جدید هر N دقیقه (0 = فقط وقتی رکورد خوب کم است)")
    ap.add_argument("--keep-min", type=int, default=6, help="کمتر از این تعداد رکورد خوب → دنبال رکورد جدید می‌گردد")
    ap.add_argument("--recheck", type=float, default=15, help="بازبینی رکوردهای نگهداری‌شده هر N دقیقه (0 = خاموش)")
    ap.add_argument("--store-max", type=int, default=100, help="حداکثر رکوردِ ذخیره‌شده‌ی دائمی")
    ap.add_argument("--workers", type=int, default=12, help="تعداد تست همزمان")
    ap.add_argument("--scan-limit", type=int, default=800)
    ap.add_argument("--test-limit", type=int, default=150)
    ap.add_argument("--check-url", default=CHECK_URL, help="سایت فیلترشده‌ای که باید باز شود ('' = خاموش)")
    ap.add_argument("--fragment", choices=["auto", "on", "off"], default="auto",
                    help="شکستن ClientHello برای دور زدن DPI: auto = فقط برای کانفیگ‌هایی که بدونش کار نمی‌کنند")
    ap.add_argument("--no-direct-ir", action="store_true", help="سایت‌های .ir هم از فیلترشکن بروند")
    ap.add_argument("--direct-domain", action="append", help="دامنه‌ای که باید مستقیم برود (قابل تکرار)")
    ap.add_argument("--kill-switch", action="store_true", help="ویندوز/ادمین: اگر فیلترشکن قطع شد، اینترنت مستقیم نرود (فایروال)")
    ap.add_argument("--killswitch-off", action="store_true", help="اضطراری: قوانین kill switch را بردار و خارج شو")
    ap.add_argument("--doctor-web", action="store_true",
                    help="دکتر وب (بدون پنل گرافیکی): پروکسی سیستم، فایروال kill switch، کارت TUN، "
                         "Winsock/TCP-IP و DNS را تعمیر و اینترنت را برمی‌گرداند، سپس خارج می‌شود")
    ap.add_argument("--tun", action="store_true", help="حالت TUN: کل ترافیک سیستم (نیاز به ادمین/root و sing-box ۱٫۱۱+)")
    ap.add_argument("--block-ads", action="store_true", help="مسدودسازی تبلیغات و ردیاب‌ها (نیاز به geosite.dat)")
    ap.add_argument("--block-domain", action="append", help="دامنه‌ای که مسدود شود (قابل تکرار)")
    ap.add_argument("--proxy-domain", action="append", help="دامنه‌ای که حتماً از فیلترشکن برود (قابل تکرار)")
    ap.add_argument("--profile", choices=list(PROFILES), default="balanced",
                    help="پروفایل کاربرد: balanced، gaming (تأخیر کم)، download (سرعت بالا)، stable (پایدار)")
    ap.add_argument("--lan-share", action="store_true", help="اشتراک پروکسی در شبکه‌ی محلی (با رمز؛ فقط IP خصوصی)")
    ap.add_argument("--lan-password", default="", help="رمز اشتراک LAN (۸ تا ۶۴ نویسه؛ خالی = خودکار)")
    ap.add_argument("--lan-port", type=int, default=10820, help="پورت HTTP اشتراک LAN (SOCKS = بعدی)")
    ap.add_argument("--no-notify", dest="notify", action="store_false", help="اعلان‌های سیستم‌عامل خاموش")
    ap.add_argument("--doh", action="store_true", help="رزولوی DNS سرورها با DoH (1.1.1.1)")
    ap.add_argument("--fp", default="chrome",
                    choices=["chrome", "firefox", "safari", "ios", "android", "edge", "randomized", "random", "none"],
                    help="اثر انگشت TLS (uTLS) برای کانفیگ‌هایی که fp ندارند؛ none = خاموش")
    ap.add_argument("--no-dns-guard", dest="dns_guard", action="store_false",
                    help="رزولوی DoH برای دامنه‌های سرور (وقتی DNS محلی جعلی است) را خاموش کن")
    ap.add_argument("--no-clean-ip", dest="clean_ip", action="store_false",
                    help="جست‌وجوی آی‌پی تمیز کلودفلر را خاموش کن")
    ap.add_argument("--mine", action="append",
                    help="لینک کانفیگ شخصیِ شما (قابل تکرار). نکته: روی خط فرمان در لیست پروسه‌ها دیده می‌شود؛ --mine-file امن‌تر است")
    ap.add_argument("--mine-file", help="فایل متنی: هر خط یک لینک کانفیگ شخصی یا آدرس ساب شخصی (http...)؛ # = توضیح")
    ap.add_argument("--mine-sub", action="append", help="آدرس ساب شخصیِ شما (قابل تکرار)")
    ap.add_argument("--only-mine", action="store_true", help="فقط با کانفیگ‌های شخصی کار کن (بدون هیچ سورس عمومی)")
    ap.add_argument("--reset-proxy", action="store_true",
                    help="پروکسی سیستم را به حالت قبل برگردان و خارج شو (اگر برنامه ناگهانی بسته شد و اینترنت قطع است)")
    ap.add_argument("--config", help="فایل تنظیمات JSON (پیش‌فرض: ~/.smartbypass/config.json)")
    ap.add_argument("--save-config", action="store_true",
                    help="گزینه‌های همین اجرا (به‌جز --mine) را در فایل تنظیمات ذخیره کن و خارج شو")
    ap.add_argument("--update-xray", action="store_true", help="آخرین Xray را دانلود و در ~/.smartbypass نصب کن")
    ap.add_argument("--tor", action="store_true",
                    help="شبکه‌ی Tor را کنار v2ray روشن کن (SOCKS جداگانه روی 9150؛ پل obfs4/snowflake/webtunnel خودکار گرفته و تازه می‌شود)")
    ap.add_argument("--tor-only", action="store_true",
                    help="فقط Tor بدون v2ray (SOCKS 127.0.0.1:9150)")
    ap.add_argument("--tor-transport", choices=["auto", "obfs4", "snowflake", "webtunnel"], default="auto",
                    help="ترنسپورت پل Tor (پیش‌فرض auto: هر چه در دسترس باشد)")
    ap.add_argument("--tor-socks-port", type=int, default=None, help="پورت SOCKS تور (پیش‌فرض 9150)")
    ap.add_argument("--tor-control-port", type=int, default=None, help="پورت Control تور (پیش‌فرض 9151)")
    ap.add_argument("--tor-bridges-file", help="فایل خطوط پل دستی؛ هر خط یک پل (با ترنسپورت‌های خودکار ترکیب می‌شود)")
    ap.add_argument("--tor-path", help="مسیر فایل tor (اگر خودتان دارید)")
    ap.add_argument("--tor-refresh", action="store_true", help="گرفتن پل‌های تازه‌ی Tor و خارج شدن")
    ap.add_argument("--install-tor", action="store_true",
                    help="Tor Expert Bundle رسمی + ترنسپورت‌های obfs4/snowflake/webtunnel را در ~/.smartbypass/tor نصب کن و خارج شو")
    ap.add_argument("--version", action="version", version=f"SmartBypass {VERSION}")
    ap.add_argument("--gui", action="store_true", help="رابط گرافیکی: پنل وب محلی با کنترل کامل (اتصال، تنظیمات، ...)")
    ap.add_argument("--no-browser", action="store_true", help="با --gui پنجره/مرورگر را خودکار باز نکن")
    ap.add_argument("--no-autoconnect", action="store_true", help="با --gui خودکار وصل نشو (فقط پنل را باز کن)")
    ap.add_argument("--doctor", action="store_true", help="بررسی سلامت سیستم + نوشتن گزارش بدون اطلاعات محرمانه")
    ap.add_argument("--singbox", choices=["auto", "off"], default="auto",
                    help="موتور sing-box برای Hysteria2/TUIC: auto = اگر لازم شد دانلود/استفاده کن")
    ap.add_argument("--sing-box-path", dest="singbox_path", help="مسیر فایل sing-box (اگر خودتان دارید)")
    ap.add_argument("--install-singbox", action="store_true", help="آخرین sing-box را دانلود و نصب کن و خارج شو")
    ap.add_argument("--insecure-ok", action="store_true",
                    help="رکوردهای Hysteria2/TUIC با insecure=1 (بدون اعتبارسنجی گواهی) هم پذیرفته شوند (ناامن‌تر)")
    ap.add_argument("--strict-ports", action="store_true",
                    help="اگر پورت مشغول بود جایگزین نکن و خطا بده (پیش‌فرض: پورت آزاد بعدی برداشته می‌شود)")
    ap.add_argument("--no-standby", action="store_true", help="بدون کانفیگ آماده‌باش (مصرف کمتر)")
    ap.add_argument("--standby-count", type=int, default=2,
                    help="تعداد کانفیگ‌های آماده‌باش (۱ تا ۴؛ پیش‌فرض ۲). هر کدام یک Xray جداگانه است")
    ap.add_argument("--fresh", action="store_true", help="کش قبلی را نادیده بگیر")
    ap.add_argument("--scan-only", action="store_true", help="فقط اسکن کن و بهترین‌ها را چاپ کن")
    ap.add_argument("--xray-path", help="مسیر فایل xray (اگر خودتان دارید)")
    orig_defaults = {x.dest: x.default for x in ap._actions}
    pre, _ = ap.parse_known_args()
    cfg_path = Path(pre.config) if pre.config else HOME / "config.json"
    if cfg_path.exists():
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            ap.set_defaults(**{k: v for k, v in cfg.items() if k in orig_defaults})
        except Exception as e:
            print(f"فایل تنظیمات خوانده نشد ({cfg_path}): {e}", file=sys.stderr)
    a = ap.parse_args()
    if a.save_config:
        skip = {"mine", "config", "save_config", "doctor", "reset_proxy", "scan_only", "fresh", "update_xray", "help", "version"}
        out = {k: v for k, v in vars(a).items() if k in orig_defaults and k not in skip and v != orig_defaults[k]}
        HOME.mkdir(parents=True, exist_ok=True)
        cfg_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"تنظیمات ذخیره شد: {cfg_path}\n" + json.dumps(out, ensure_ascii=False))
        sys.exit(0)
    global LOGFILE, DEFAULT_FP
    DEFAULT_FP = a.fp
    try:
        HOME.mkdir(parents=True, exist_ok=True)
        lf = HOME / "log.txt"
        if lf.exists() and lf.stat().st_size > 1_000_000:
            lf.replace(HOME / "log.old")
        LOGFILE = lf
    except OSError:
        pass
    if a.reset_proxy:
        if not recover_system_proxy():
            set_system_proxy(0, False)
        ks_cleanup_on_exit()
        print("پروکسی سیستم غیرفعال شد (به حالت قبل برگشت).")
        sys.exit(0)
    a.mine = list(a.mine or [])
    a.mine_sub = list(a.mine_sub or [])
    if a.mine_file:
        m_, s_ = load_mine_file(a.mine_file)
        a.mine += m_
        a.mine_sub += s_
    if a.only_mine and not a.gui and not (a.mine or a.mine_sub):
        sys.exit("--only-mine نیاز به حداقل یک --mine / --mine-file / --mine-sub دارد")
    srcs = a.source or []
    if a.sources_file:
        srcs += [ln.strip() for ln in Path(a.sources_file).read_text(encoding="utf-8").splitlines()
                 if ln.strip() and not ln.strip().startswith("#")]
    a.source = srcs or DEFAULT_SOURCES
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    for sig_name in ("SIGTERM", "SIGHUP"):          # SIGHUP: بسته شدن ترمینال
        try:
            signal.signal(getattr(signal, sig_name), lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
        except Exception:
            pass
    if os.name == "nt":
        _install_win_ctrl_handler()
    if sys.stdout is None:                    # pythonw / بدون کنسول
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")
    if getattr(a, "doctor_web", False):
        lines = doctor_web(lambda m: print(m, flush=True))
        try:
            HOME.mkdir(parents=True, exist_ok=True)
            (HOME / "doctor-web.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
            print(f"گزارش ذخیره شد: {HOME / 'doctor-web.txt'}")
        except OSError:
            pass
        sys.exit(0)
    if getattr(a, "killswitch_off", False):
        ok = ks_disable() if ks_active() else True
        print("kill switch برداشته شد؛ اینترنت به حالت عادی برگشت." if ok else
              "برداشتن kill switch ناموفق بود؛ CMD را به‌عنوان Administrator باز کنید و بزنید:\n"
              "  netsh advfirewall set allprofiles firewallpolicy blockinbound,allowoutbound\n"
              f"  netsh advfirewall firewall delete rule name={KS_NAME}")
        sys.exit(0 if ok else 1)
    if not a.doctor and not getattr(a, "doctor_web", False):
        other = acquire_instance_lock()
        if other and a.gui:
            pp = read_panel_port() or a.dash_port or 10810
            ov = running_panel_version(pp)
            if ov and ov != VERSION:         # نسخه‌ی قدیمی هنوز باز است: جایگزین می‌شود، نه اینکه دوباره پنل قدیمی باز شود
                print(f"نسخه‌ی {ov} هنوز در حال اجراست؛ جایگزینی با {VERSION} ...")
                if replace_old_instance(other, pp):
                    other = 0
        if other:
            if a.gui:                         # پنل از قبل در حال اجراست: فقط بازش کن
                pp = read_panel_port() or a.dash_port or 10810
                if not a.no_browser:
                    open_panel(f"http://127.0.0.1:{pp}/")
                print(f"پنل از قبل در حال اجراست: http://127.0.0.1:{pp}/")
                os._exit(0)
            sys.exit("نسخه‌ی دیگری از برنامه در حال اجراست" + (f" (PID {other})" if other > 0 else "")
                     + ". آن را ببندید (یا پنلش را باز کنید: python smartbypass.py --gui).")
        recover_system_proxy()
        recover_stale_system_proxy()
        ks_recover()
        reap_orphans()                    # برای هر دو حالت (CLI و گرافیکی)؛ فقط بعد از گرفتن قفل، پس نسخه‌ی زنده لمس نمی‌شود
        raise_fd_limit()
    code = 0
    try:
        asyncio.run(gui_main(a) if a.gui else amain(a))
    except EngineError as e:
        if a.gui:
            fatal_gui(str(e))
        else:
            print(str(e), file=sys.stderr)
        code = 1
    except KeyboardInterrupt:
        pass
    except Exception:
        tb = traceback.format_exc()
        log(tb)
        if a.gui:
            fatal_gui("خطای غیرمنتظره؛ جزئیات در ~/.smartbypass/log.txt:\n" + tb.strip().splitlines()[-1])
        else:
            print(tb, file=sys.stderr)
        code = 1
    except SystemExit as e:
        if e.code not in (None, 0):
            if isinstance(e.code, str):
                print(e.code, file=sys.stderr)
            code = 1 if isinstance(e.code, str) else int(e.code)
    finally:
        STOP.set()
        _cleanup()   # os._exit اتکا به atexit را از بین می‌برد
        sys.stdout.flush()
        os._exit(code)   # بدون معطل شدن روی تردهای تست در حال انتظار


if __name__ == "__main__":
    main()
