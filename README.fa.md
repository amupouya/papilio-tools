# Papilio Tools

جعبه‌ابزار تایپ‌دار و مستقل از فریم‌ورک برای کتابخانه‌ها، workerها، ابزارهای خط فرمان و برنامه‌های ماژولار پایتون.

[English](README.md) · [مستندات](docs/README.md) · [مشارکت](CONTRIBUTING.md) · [مجوز](LICENSE)

## نسخهٔ توسعه

نسخهٔ فعلی `0.1.0.dev1` است. این نسخه زیرساخت پکیج تایپ‌دار را برای Python 3.11 تا 3.14 فراهم می‌کند. ایمپورت پایه فقط از کتابخانهٔ استاندارد استفاده می‌کند.

از داخل checkout، پکیج را در یک محیط مجازی نصب کنید.

```sh
python -m pip install .
python -I -c 'from importlib.metadata import version; import papilio_tools; print(version("papilio-tools"))'
```

خروجی `0.1.0.dev1` است.

برای اجرای توابع سینک در thread pool یا process pool از کد async، [راهنمای asyncio](docs/asyncio.md) را ببینید.
[راهنمای Discovery](docs/discovery.md) انتخاب فایل‌ها از چند مسیر را توضیح می‌دهد.
[راهنمای Settings](docs/settings.md) روش خواندن و اعتبارسنجی تنظیمات را نشان می‌دهد.
