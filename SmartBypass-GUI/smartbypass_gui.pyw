# -*- coding: utf-8 -*-
# دوبار کلیک کنید (ویندوز: بدون پنجره‌ی کنسول). برنامه را با رابط گرافیکی (پنل وب محلی) اجرا می‌کند.
# گزینه‌های اضافه هم پذیرفته می‌شوند، مثلاً: --no-autoconnect  یا  --dash-port 10810
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = [sys.argv[0], "--gui"] + sys.argv[1:]
import smartbypass  # noqa: E402

smartbypass.main()
