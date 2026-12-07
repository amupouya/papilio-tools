# Papilio Tools

جعبه‌ابزار تایپ‌دار و مستقل از فریم‌ورک برای کتابخانه‌ها، workerها، ابزارهای خط فرمان و برنامه‌های ماژولار پایتون.

[English](README.md) · [مستندات](docs/README.md) · [انتشارها](https://github.com/amupouya/papilio-tools/releases) · [مشارکت](CONTRIBUTING.md) · [مجوز](LICENSE)

## نصب

نسخهٔ 0.1.0 از Python 3.11 تا 3.14 پشتیبانی می‌کند. ایمپورت پایه فقط از کتابخانهٔ استاندارد استفاده می‌کند. افزونه‌های موردنیازتان را جداگانه نصب کنید.

```sh
python -m pip install papilio-tools
python -m pip install 'papilio-tools[settings,delimited,jsonl]'
```

| کاربرد | راهنما |
| --- | --- |
| کشف فایل، ماژول و اعضای تایپ‌دار | [Discovery](docs/discovery.md) |
| خواندن یک فایل تنظیمات با اعتبارسنجی و override از محیط | [Settings](docs/settings.md) |
| خواندن و نوشتن فایل‌های تایپ‌دار | [Excel](docs/excel.md) · [CSV و TSV](docs/delimited.md) · [JSON Lines](docs/jsonl.md) |
| کش حافظه، Redis و کش لایه‌ای | [Cache](docs/cache.md) |
| قالب‌بندی محلی، تاریخ و تقویم | [Locale](docs/locale.md) · [تاریخ‌ها](docs/dates.md) |
| اجرای کد سینک خارج از event loop | [Asyncio workers](docs/asyncio.md) |
| تزریق ابزارها و منابع برنامه | [Dishka](docs/dishka.md) |
