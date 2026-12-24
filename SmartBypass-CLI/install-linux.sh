#!/bin/bash
# SmartBypass — نصب وابستگی‌ها برای Kali Linux / Debian / Ubuntu
# اجرا:  chmod +x install-linux.sh && sudo ./install-linux.sh
set -e
cd "$(dirname "$0")"

echo "==> نصب بسته‌های سیستمی..."
if command -v apt-get >/dev/null 2>&1; then
    sudo apt-get update
    sudo apt-get install -y python3 python3-tk tor obfs4proxy curl unzip ca-certificates iptables
else
    echo "! apt-get پیدا نشد؛ این بسته‌ها را دستی نصب کنید:" >&2
    echo "  python3 python3-tk tor obfs4proxy curl unzip iptables" >&2
fi

echo "==> اجازه اجرا به اسکریپت‌ها..."
chmod +x smartbypass-cli.sh SmartBypass-CLI.bat smartbypass.py 2>/dev/null || true

echo "==> بررسی سرویس Tor..."
sudo systemctl enable tor 2>/dev/null || true

echo
echo "نصب کامل شد. اجرا:"
echo "  ./smartbypass-cli.sh            # خط فرمان"
echo "  ./smartbypass-cli.sh --gui      # رابط وب (در مرورگر)"
echo
echo "نکته‌ها:"
echo "  - TUN و Kill switch به دسترسی root نیاز دارند (sudo)."
echo "  - xray و sing-box اولین بار هنگام اتصال به‌صورت خودکار دانلود می‌شوند."
