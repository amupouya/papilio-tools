<div align="center" dir="rtl">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/amupouya/papilio-tools/main/assets/logo-dark.webp">
    <img src="https://raw.githubusercontent.com/amupouya/papilio-tools/main/assets/logo-light.webp" width="540" alt="Papilio Tools">
  </picture>
  <h1>Papilio Tools</h1>
  <p>جعبه‌ابزار تایپ‌دار و مستقل از فریم‌ورک برای کتابخانه‌ها، workerها، ابزارهای خط فرمان و برنامه‌های ماژولار پایتون</p>
  <p>بر پایهٔ کتابخانهٔ استاندارد پایتون، با افزونه‌های اختیاری از جمله <a href="https://docs.pydantic.dev/">Pydantic</a> و <a href="https://dishka.readthedocs.io/">Dishka</a></p>
  <p>
    <a href="https://github.com/amupouya/papilio-tools/blob/main/CHANGELOG.md#010"><img alt="نسخهٔ مخزن 0.1.0" src="https://img.shields.io/badge/version-0.1.0-C64F2A"></a>
    <a href="https://github.com/amupouya/papilio-tools/actions/workflows/ci.yml"><img alt="وضعیت CI روی main" src="https://github.com/amupouya/papilio-tools/actions/workflows/ci.yml/badge.svg?branch=main&amp;event=push"></a>
    <a href="https://pypi.org/project/papilio-tools/"><img alt="پایتون ۳.۱۱ تا ۳.۱۴" src="https://img.shields.io/badge/Python-3.11%E2%80%933.14-3776AB?logo=python&amp;logoColor=white"></a>
    <a href="https://github.com/amupouya/papilio-tools/blob/main/LICENSE"><img alt="مجوز MIT" src="https://img.shields.io/badge/license-MIT-7C3AED"></a>
  </p>
  <p>
    <a href="https://github.com/amupouya/papilio-tools/blob/main/docs/README.md">مستندات</a> ·
    <a href="https://github.com/amupouya/papilio-tools/releases">نسخه‌ها</a> ·
    <a href="https://github.com/amupouya/papilio-tools/blob/main/CHANGELOG.md">تغییرات</a> ·
    <a href="https://github.com/amupouya/papilio-tools/blob/main/README.md">English</a>
  </p>
</div>

افزونه‌ای را نصب کنید که برنامه‌تان استفاده می‌کند. خواندن فایل، تنظیمات، قالب‌بندی محلی و کش را می‌توانید مستقل نصب کنید.

## قابلیت‌های اصلی

| ابزار | کاربرد |
| --- | --- |
| [**Discovery**][discovery] | فایل‌ها و پکیج‌های چند feature را پیدا کنید و اعضای تایپ‌دار را در startup بار بگیرید. |
| [**Settings**][settings] | یک فایل تنظیمات را بخوانید، مقادیر محیط و سازنده را روی آن اعمال کنید و خروجی را اعتبارسنجی کنید. |
| [**Excel**][excel] | شیت‌های تایپ‌دار را بخوانید و بنویسید و قالب‌های اکسل را پر کنید. |
| [**CSV و TSV**][delimited] · [**JSON Lines**][jsonl] | فایل‌های تایپ‌دار را از کد sync و async بخوانید و بنویسید. |
| [**Cache**][cache] | نتیجهٔ توابع را کش کنید و از کش حافظه، Redis یا کش لایه‌ای استفاده کنید. |
| [**Locale و تاریخ**][locale] · [**تقویم‌ها**][dates] | مقادیر محلی را قالب‌بندی کنید و با تقویم شمسی و سایر تقویم‌ها کار کنید. |
| [**Asyncio workers**][asyncio] | کد sync را از مسیر async در thread pool یا process pool اجرا کنید. |
| [**Dishka**][dishka] | ابزارهای فایل، تنظیمات و کش‌ها را در scope برنامه ثبت کنید. |

## نصب

بستهٔ پایه از کتابخانهٔ استاندارد پایتون استفاده می‌کند. برای اجرای مثال زیر در پایتون ۳.۱۱ تا ۳.۱۴ افزونهٔ `delimited` را نصب کنید.

```bash
python -m pip install papilio-tools
python -m pip install 'papilio-tools[delimited]'
```

## خواندن و نوشتن اولین فایل CSV

مثال را با نام `orders.py` ذخیره کنید.

```python
from decimal import Decimal

from pydantic import BaseModel

from papilio_tools.delimited import Delimited


class Order(BaseModel):
    code: str
    amount: Decimal


orders = Delimited(Order)
orders.write("orders.csv", [Order(code="0012", amount=Decimal("125.00"))])
order = orders.read("orders.csv")[0]
print(order.code, order.amount)
```

```console
$ python orders.py
0012 125.00
```

[استفاده از TSV و فایل async][delimited] · [خواندن جریانی JSON Lines][jsonl] · [ثبت ابزارها در Dishka][dishka] · [مشارکت][contributing]

## مجموعهٔ Papilio

| پروژه | کاربرد |
| --- | --- |
| [Papilio API](https://github.com/amupouya/papilio-api/blob/main/README.fa.md) | ساخت API با FastAPI و Litestar، کنترلرها، اعتبارسنجی و پاسخ‌های استاندارد |
| [Papilio DB](https://github.com/amupouya/papilio-db/blob/main/README.fa.md) | دسترسی به دیتابیس رابطه‌ای، repository، مهاجرت و مدیریت سشن |
| [Papilio Tasks](https://github.com/amupouya/papilio-tasks/blob/main/README.fa.md) | تسک‌های پس‌زمینه، زمان‌بندی و مصرف رویدادها |

[اطلاعیهٔ نسخه‌ها در تلگرام](https://t.me/papilio_framework)

## مجوز

Papilio Tools با [مجوز MIT](https://github.com/amupouya/papilio-tools/blob/main/LICENSE) منتشر می‌شود.

[discovery]: https://github.com/amupouya/papilio-tools/blob/main/docs/discovery.md
[settings]: https://github.com/amupouya/papilio-tools/blob/main/docs/settings.md
[excel]: https://github.com/amupouya/papilio-tools/blob/main/docs/excel.md
[delimited]: https://github.com/amupouya/papilio-tools/blob/main/docs/delimited.md
[jsonl]: https://github.com/amupouya/papilio-tools/blob/main/docs/jsonl.md
[cache]: https://github.com/amupouya/papilio-tools/blob/main/docs/cache.md
[locale]: https://github.com/amupouya/papilio-tools/blob/main/docs/locale.md
[dates]: https://github.com/amupouya/papilio-tools/blob/main/docs/dates.md
[asyncio]: https://github.com/amupouya/papilio-tools/blob/main/docs/asyncio.md
[dishka]: https://github.com/amupouya/papilio-tools/blob/main/docs/dishka.md
[contributing]: https://github.com/amupouya/papilio-tools/blob/main/CONTRIBUTING.md
