<div align="center" dir="rtl">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/amupouya/papilio-tools/main/assets/logo-dark.webp">
    <img src="https://raw.githubusercontent.com/amupouya/papilio-tools/main/assets/logo-light.webp" width="540" alt="Papilio Tools">
  </picture>
  <h1>Papilio Tools</h1>
  <p>جعبه‌ابزار تایپ‌دار برای کشف ماژول‌ها، تنظیمات، دنباله‌ها، عملیات عددی، کوئری و تبدیل داده در برنامه‌های ماژولار پایتون</p>
  <p>بر پایهٔ کتابخانهٔ استاندارد پایتون، با افزونه‌های اختیاری از جمله <a href="https://docs.pydantic.dev/">Pydantic</a> و <a href="https://dishka.readthedocs.io/">Dishka</a></p>
  <p>
    <a href="https://github.com/amupouya/papilio-tools/blob/main/CHANGELOG.md"><img alt="نسخهٔ مخزن 0.3.0" src="https://img.shields.io/badge/version-0.3.0-C64F2A"></a>
    <a href="https://pypi.org/project/papilio-tools/"><img alt="نسخهٔ منتشرشده در PyPI" src="https://img.shields.io/pypi/v/papilio-tools?color=C64F2A"></a>
    <a href="https://github.com/amupouya/papilio-tools/actions/workflows/ci.yml"><img alt="وضعیت CI روی main" src="https://github.com/amupouya/papilio-tools/actions/workflows/ci.yml/badge.svg?branch=main&amp;event=push"></a>
    <a href="https://t.me/papilio_framework"><img alt="کانال تلگرام Papilio" src="https://img.shields.io/badge/Telegram-Papilio-26A5E4?logo=telegram&amp;logoColor=white"></a>
    <a href="https://pypi.org/project/papilio-tools/"><img alt="پایتون 3.11–3.14" src="https://img.shields.io/badge/Python-3.11%E2%80%933.14-3776AB?logo=python&amp;logoColor=white"></a>
    <a href="https://github.com/amupouya/papilio-tools/blob/main/LICENSE"><img alt="مجوز MIT" src="https://img.shields.io/badge/license-MIT-7C3AED"></a>
  </p>
  <p>
    <a href="https://github.com/amupouya/papilio-tools/blob/main/docs/README.md">مستندات</a> ·
    <a href="https://github.com/amupouya/papilio-tools/releases">انتشارها</a> ·
    <a href="https://github.com/amupouya/papilio-tools/blob/main/CHANGELOG.md">تغییرات</a> ·
    <a href="https://github.com/amupouya/papilio-tools/blob/main/README.md">English</a>
  </p>
</div>

Papilio Tools جعبه‌ابزار عمومی خانوادهٔ Papilio است. ابزارهایش را می‌شود
مستقل در کتابخانه‌ها، workerها، ابزارهای خط فرمان و پروژه‌های ماژولار استفاده کرد.

## قابلیت‌های اصلی

| ابزار | کاربرد |
| --- | --- |
| [**Discovery**][discovery] | فایل‌ها و پکیج‌های چند ماژول را پیدا کنید و اعضای تایپ‌دار را در startup بار بگیرید. |
| [**Settings**][settings] | یک فایل تنظیمات را بخوانید، مقادیر محیط و سازنده را روی آن اعمال کنید و خروجی را اعتبارسنجی کنید. |
| [**Asyncio workers**][asyncio] | کد sync را از مسیر async در thread pool یا process pool اجرا کنید. |
| [**Dishka**][dishka] | یک نمونهٔ اعتبارسنجی‌شده از تنظیمات را در scope برنامه ثبت کنید. |
| [**Seq**][seq] | iterableها را تبدیل، پنجره‌بندی و دسته‌بندی کنید. |
| [**Numeric**][numeric] | روی بافرهای تایپ‌دار محاسبات عددی بومی انجام دهید. |
| [**Wings**][wings] | روی مدل‌های معمولی یا کلیدهای آماده کوئری تایپ‌دار درون حافظه بنویسید. |
| [**Mapper**][mapper] | تبدیل قابل استفادهٔ مجدد از رکورد به مدل یا تابع سازنده آماده کنید. |

## نصب

بستهٔ پایه از کتابخانهٔ استاندارد پایتون استفاده می‌کند. فقط افزونه‌های موردنیاز
را نصب کنید.

```sh
python -m pip install papilio-tools
```

## اجرای یک دسته با هم‌زمانی محدود

نمونه را با نام `example.py` ذخیره کنید و `python example.py` را اجرا کنید.
بدون نصب افزونه، `[7, 5]` را به ترتیب ورودی چاپ می‌کند.

```python
import asyncio

from papilio_tools.asyncio import thread


async def main() -> None:
    lengths = await thread.map(len, ("billing", "users"), limit=2)
    print(lengths)


asyncio.run(main())
```

قابلیت‌های کش، Locale و فایل‌های جدولی به بسته‌های جدا منتقل شده‌اند.
[راهنمای مهاجرت][migration] مسیرهای نصب و import جدید را نشان می‌دهد.

## مجموعهٔ Papilio

| پروژه | کاربرد |
| --- | --- |
| [Papilio API](https://github.com/amupouya/papilio-api/blob/main/README.fa.md) | ساخت API با FastAPI و Litestar، کنترلرها، اعتبارسنجی و پاسخ‌های استاندارد |
| [Papilio DB](https://github.com/amupouya/papilio-db/blob/main/README.fa.md) | دسترسی به دیتابیس رابطه‌ای، repository، مهاجرت و مدیریت سشن |
| [Papilio Tasks](https://github.com/amupouya/papilio-tasks/blob/main/README.fa.md) | تسک‌های پس‌زمینه، زمان‌بندی و مصرف رویدادها |
| [Papilio Cache](https://github.com/amupouya/papilio-cache) | کش حافظه‌ای، Redis و کش چندلایه |
| [Papilio Locale](https://github.com/amupouya/papilio-locale) | قالب‌بندی محلی، ابزارهای زبان، تاریخ و تقویم |
| [Papilio Tabular](https://github.com/amupouya/papilio-tabular) | فایل‌های تایپ‌دار Excel، CSV/TSV و JSON Lines |

[اطلاعیهٔ نسخه‌ها در تلگرام](https://t.me/papilio_framework)

## مجوز

Papilio Tools با [مجوز MIT](https://github.com/amupouya/papilio-tools/blob/main/LICENSE) منتشر می‌شود.

[discovery]: https://github.com/amupouya/papilio-tools/blob/main/docs/discovery.md
[settings]: https://github.com/amupouya/papilio-tools/blob/main/docs/settings.md
[asyncio]: https://github.com/amupouya/papilio-tools/blob/main/docs/asyncio.md
[dishka]: https://github.com/amupouya/papilio-tools/blob/main/docs/dishka.md
[contributing]: https://github.com/amupouya/papilio-tools/blob/main/CONTRIBUTING.md
[migration]: https://github.com/amupouya/papilio-tools/blob/main/docs/migration.md

[seq]: https://github.com/amupouya/papilio-tools/blob/main/docs/seq.md
[numeric]: https://github.com/amupouya/papilio-tools/blob/main/docs/numeric.md
[wings]: https://github.com/amupouya/papilio-tools/blob/main/docs/wings.md
[mapper]: https://github.com/amupouya/papilio-tools/blob/main/docs/mapper.md
