# ساخت SmartBypass.exe و نصب‌کننده (ویندوز)

ساخت فایل `.exe` فقط روی خودِ ویندوز ممکن است (PyInstaller از لینوکس برای ویندوز خروجی نمی‌دهد). این پوشه همه‌چیز را آماده دارد؛ **این مراحل هنوز روی ویندوز واقعی تست نشده‌اند**، پس اگر خطایی دیدید متنش را بفرستید.

## پیش‌نیاز (فقط روی کامپیوتر سازنده)
1. Python 3.9 یا بالاتر (با تیک «Add python.exe to PATH»).
2. برای نصب‌کننده: [Inno Setup 6](https://jrsoftware.org/isinfo.php).

## مراحل
1. پوشه‌ی `BUILD-EXE` را باز کنید و `build-exe.bat` را اجرا کنید (دوبار کلیک). نتیجه: `dist\SmartBypass\SmartBypass.exe` — کل پوشه‌ی `dist\SmartBypass` را می‌شود مستقیم کپی و اجرا کرد؛ Python لازم نیست.
   - اگر می‌خواهید exe همیشه با Administrator اجرا شود (برای TUN و kill switch راحت‌تر است): `build-exe.bat admin`
2. `make-installer.bat` را اجرا کنید. نتیجه: `Output\SmartBypass-Setup-3.40.exe` با آیکون، میانبر منوی Start/دسکتاپ، گزینه‌ی «اجرا با ویندوز» و حذف‌کننده (uninstall) که وظیفه‌ی زمان‌بندی و قوانین kill switch را هم پاک می‌کند.

## نصب‌کننده: زبان و تم
- **زبان**: اول از همه صفحه‌ی انتخاب زبان می‌آید (فارسی پیش‌فرض، انگلیسی دوم). فایل‌های زبان `Persian.isl` و `EnglishMessages.isl` کنار `smartbypass.iss` هستند.
- **تم روشن/تیره**: با `WizardStyle=modern dynamic` ظاهر نصب‌کننده خودکار با تم ویندوز هماهنگ می‌شود (Inno Setup 6.6 به بالا).
- **صفحه‌ی «تم ظاهری»**: بعد از انتخاب پوشه، سه گزینه دارد: خودکار / روشن / تیره.
- **ذخیره‌ی انتخاب‌ها**: زبان و تم در `%APPDATA%\SmartBypassInstaller.ini` ذخیره می‌شوند و بار بعد همان‌ها انتخاب‌شده نشان داده می‌شوند.
- **انتقال به خود برنامه**: همان زبان و تم در `~/.smartbypass/config.json` به‌صورت `gui_lang` و `gui_theme` نوشته می‌شوند تا برنامه از اولین اجرا با همان زبان و تم باز شود (در برنامه هم از «تنظیمات → تم ظاهری» قابل تغییر است).

## تست دود خودکار (بعد از هر ساخت)
فایل `smoke-exe.py` نصب‌کننده را بی‌صدا نصب می‌کند، exe را بدون مرورگر و بدون وصل خودکار اجرا می‌کند، **۳۳ مسیر API پنل** را صدا می‌زند، لاگ برنامه را برای خطای داخلی می‌خواند و در پایان همه‌چیز را حذف می‌کند:

```bat
python smoke-exe.py --setup Output\SmartBypass-Setup-3.40.exe
python smoke-exe.py --exe "dist\SmartBypass\SmartBypass.exe"   :: بدون نصب، همان exe پوشه‌ای
python smoke-exe.py --setup ... --lang english --port 11020 --keep
```

- کد خروج `0` = همه سبز، `1` = چیزی شکست (فهرست موارد قرمز چاپ می‌شود).
- `--keep` پوشه‌ی نصب را برای دیباگ نگه می‌دارد، `--no-log-check` بررسی لاگ را رد می‌کند، `--timeout` ثانیه‌ی انتظار برای بالا آمدن پنل است.
- هیچ ترافیک واقعی رد و بدل نمی‌شود (`--no-autoconnect`) و پروکسی/فایروال سیستم دست نمی‌خورد.
- ⚠️ پوشه‌ی نصب موقت با `tempfile.mkdtemp` ساخته نمی‌شود؛ آن مجوز `0700` می‌دهد و نصب‌کننده‌ی ادمین فایل exe را قفل/غیرقابل‌اجرا می‌کند (`WinError 5`). اسکریپت از `tempfile.gettempdir()` استفاده می‌کند.

### `smoke.bat` (دوبار کلیک)
`smoke.bat` کنار `smoke-exe.py` آخرین `SmartBypass-Setup-*.exe` را خودش پیدا می‌کند (`Output\`، سپس دو پوشه بالاتر، سپس همین پوشه) و تست دود را اجرا می‌کند:

```bat
smoke.bat                 :: آخرین Setup، زبان پیش‌فرض فارسی
smoke.bat english         :: نصب با رابط انگلیسی
smoke.bat persian 11020   :: زبان و پورت پنل
smoke.bat --keep          :: پوشه‌ی نصب موقت برای دیباگ نگه داشته شود
```
کد خروج `0` = سبز، `1` = شکست (و اگر پایتون نباشد یا Setup پیدا نشود هم پیام می‌دهد).

## ساخت خودکار کل نسخه (`release.py`)
`release.py` همه‌ی زنجیره را با یک دستور انجام می‌دهد: **تست‌ها → exe → نصب‌کننده → zip** (و اختیاری: تست دود exe نصب‌شده). خروجی‌ها در `Release\` جمع می‌شوند: `SmartBypass-Setup-X.YZ.exe`، `SmartBypass-vX.YZ.zip` و `REPORT.txt`.

```bat
python release.py --bump patch            :: 3.40 -> 3.41 و همه‌ی مراحل
python release.py                         :: همان نسخه‌ی فعلی، بدون تست دود
python release.py --bump patch --smoke    :: + تست دود exe نصب‌شده
python release.py --bump minor --no-tests :: پرش از تست‌های واحد
python release.py --version 3.42 --smoke --out D:\builds
```

کارهایی که خودش انجام می‌دهد:
- شماره‌ی نسخه را **همه‌جا** عوض می‌کند: `VERSION` در هر سه کپی `smartbypass.py`، `#define AppVersion` در `smartbypass.iss`، نام Setup در `make-installer.bat` و `README-BUILD-fa.md`، لینک‌های `README.md`، و لیست نسخه‌های مجاز در `test_smartbypass.py`.
- `smartbypass.py` / `logo.png` / `smartbypass_gui.pyw` را کنار `BUILD-EXE` کپی می‌کند، exe را می‌سازد و فایل‌های موقت را برمی‌دارد.
- `ISCC.exe` را در مسیرهای معمول Inno Setup 6 پیدا می‌کند.
- zip را بدون `__pycache__`/`dist`/`build`/`Output`/`Release` می‌سازد.
- هر مرحله که شکست بخورد، با پیام روشن و کد ۱ متوقف می‌شود (مثلاً تست قرمز → exe ساخته نمی‌شود).

## نکته‌ها
- **آنتی‌ویروس**: فایل‌های ساخته‌شده با PyInstaller گاهی هشدار اشتباه (false positive) می‌گیرند. به همین دلیل حالت «پوشه‌ای» (`--onedir`) انتخاب شده که کمتر هشدار می‌گیرد. اگر هشدار آمد، پوشه را در استثناهای Defender بگذارید.
- داده‌ها (تنظیمات، کانفیگ‌ها، Xray/sing-box) مثل قبل در `C:\Users\<شما>\.smartbypass` ذخیره می‌شوند؛ با به‌روزرسانی یا حذف برنامه پاک نمی‌شوند.
- Xray و sing-box داخل exe نیستند و مثل قبل از پنل (یا از zip دستی طبق `MANUAL-INSTALL-fa.md`) نصب می‌شوند.
- آیکون: `icon.ico` (می‌توانید با فایل خودتان جایگزین کنید).
- تغییر نسخه: عدد `AppVersion` را در `smartbypass.iss` هم عوض کنید.
