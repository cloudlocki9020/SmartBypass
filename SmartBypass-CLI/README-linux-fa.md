# SmartBypass برای Kali Linux

همهٔ امکانات نسخهٔ ویندوز در این نسخه هم موجود است: کانفیگ‌های v2ray/xray، sing-box، TUN، Kill switch (به‌صورت iptables)، دانلود خودکار پل‌های Tor (obfs4 / snowflake / webtunnel)، اشتراک LAN با QR، نشت‌سنجی و پنل وب.

## نصب

```bash
sudo ./install-linux.sh
```

این اسکریپت `python3-tk`، `tor`، `obfs4proxy` و `iptables` را نصب و سرویس Tor را فعال می‌کند.

## اجرا

```bash
./smartbypass-cli.sh           # CLI
./smartbypass-cli.sh --gui     # پنل وب در مرورگر (همان رابط GUI)
```

## نکته‌های لینوکس

- **TUN و Kill switch** به `sudo` نیاز دارند و در صورت نبود دسترسی، برنامه به‌صورت خودکار به پروکسی ساده برمی‌گردد.
- باینری‌های `xray` و `sing-box` نسخهٔ لینوکس در اولین اتصال به‌صورت خودکار دانلود و در پوشهٔ برنامه ذخیره می‌شوند.
- برای Tor حتماً `tor` و `obfs4proxy` از مخازن نصب شده باشند؛ پل‌های snowflake و webtunnel توسط خود برنامه گرفته می‌شوند.
- اشتراک LAN: موبایل باید به همان شبکهٔ WiFi متصل باشد؛ QR در بخش تنظیمات نمایش داده می‌شود.

## Kill switch در لینوکس

Kill switch با قواعد iptables اجرای بدون تونل را مسدود می‌کند؛ خاموش‌کردن دستی:

```bash
sudo iptables -F OUTPUT
sudo iptables -F INPUT
```
