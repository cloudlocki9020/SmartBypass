#!/data/data/com.termux/files/usr/bin/bash
# SmartBypass — نصب روی اندروید با Termux
# اجرا در Termux:  bash install-termux.sh
set -e
cd "$(dirname "$0")"

echo "==> نصب بسته‌های Termux..."
pkg update -y
pkg install -y python tor openssl curl unzip procps

echo "==> نصب ماژول‌های پایتون (در صورت نیاز)..."
python3 -m pip install --quiet requests 2>/dev/null || true

echo "==> اجازه اجرا به اسکریپت‌ها..."
chmod +x smartbypass-cli.sh smartbypass.py 2>/dev/null || true

echo
echo "نصب کامل شد. اجرا:"
echo "  ./smartbypass-cli.sh            # خط فرمان"
echo "  ./smartbypass-cli.sh --gui      # پنل وب (در مرورگر گوشی)"
echo
echo "نکته‌ها:"
echo "  - xray نسخهٔ arm64 اولین بار هنگام اتصال خودکار دانلود می‌شود."
echo "  - TUN و Kill switch روی اندروید بدون دسترسی root کار نمی‌کنند؛"
echo "    پروکسی محلی (127.0.0.1) کار می‌کند."
echo "  - Termux باید در تنظیمات اندروید از خواب‌رفتن معاف شود (Battery optimization)."
