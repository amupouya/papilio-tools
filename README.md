<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/amupouya/papilio-tools/main/assets/logo-dark.webp">
    <img src="https://raw.githubusercontent.com/amupouya/papilio-tools/main/assets/logo-light.webp" width="540" alt="Papilio Tools">
  </picture>
  <h1>Papilio Tools</h1>
  <p>Typed, framework-independent tools for Python libraries, workers, CLI programs, and modular applications.</p>
  <p>Built on the Python standard library, with optional integrations including <a href="https://docs.pydantic.dev/">Pydantic</a> and <a href="https://dishka.readthedocs.io/">Dishka</a></p>
  <p>
    <a href="https://github.com/amupouya/papilio-tools/blob/main/CHANGELOG.md#010"><img alt="Repository version 0.1.0" src="https://img.shields.io/badge/version-0.1.0-C64F2A"></a>
    <a href="https://github.com/amupouya/papilio-tools/actions/workflows/ci.yml"><img alt="CI status on main" src="https://github.com/amupouya/papilio-tools/actions/workflows/ci.yml/badge.svg?branch=main&amp;event=push"></a>
    <a href="https://pypi.org/project/papilio-tools/"><img alt="Python 3.11–3.14" src="https://img.shields.io/badge/Python-3.11%E2%80%933.14-3776AB?logo=python&amp;logoColor=white"></a>
    <a href="https://github.com/amupouya/papilio-tools/blob/main/LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-7C3AED"></a>
  </p>
  <p>
    <a href="https://github.com/amupouya/papilio-tools/blob/main/docs/README.md">Documentation</a> ·
    <a href="https://github.com/amupouya/papilio-tools/releases">Releases</a> ·
    <a href="https://github.com/amupouya/papilio-tools/blob/main/CHANGELOG.md">Changelog</a> ·
    <a href="https://github.com/amupouya/papilio-tools/blob/main/README.fa.md">فارسی</a>
  </p>
</div>

Install the extras your application uses. File import, configuration,
locale formatting, and caching are independently installable capabilities.

## What you can build

| Tool | What you can do |
| --- | --- |
| [**Discovery**][discovery] | Select files and packages across features and load typed exports at startup. |
| [**Settings**][settings] | Validate one configuration file with environment and constructor overrides. |
| [**Excel**][excel] | Import and export typed worksheets and fill workbook templates. |
| [**CSV and TSV**][delimited] · [**JSON Lines**][jsonl] | Read and write typed files from synchronous and asynchronous code. |
| [**Cache**][cache] | Memoize functions and share application data with memory, Redis, or layered caches. |
| [**Locale and dates**][locale] · [**Calendars**][dates] | Format localized values and work with Jalali and other calendars. |
| [**Asyncio workers**][asyncio] | Run synchronous work in thread and process pools from async code. |
| [**Dishka**][dishka] | Register file handlers, settings, and caches at application scope. |

## Installation

The base package uses the Python standard library. Install the `delimited`
extra to run the example below on Python 3.11–3.14.

```bash
python -m pip install papilio-tools
python -m pip install 'papilio-tools[delimited]'
```

## Read and write your first CSV file

Save this as `orders.py`.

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

[Use TSV or async file I/O][delimited] · [Stream JSON Lines][jsonl] · [Register tools with Dishka][dishka] · [Contribute][contributing]

## Papilio ecosystem

| Project | Use it for |
| --- | --- |
| [Papilio API](https://github.com/amupouya/papilio-api) | HTTP APIs, controllers, validation, and responses for FastAPI and Litestar. |
| [Papilio DB](https://github.com/amupouya/papilio-db) | Relational database access, repositories, migrations, and scoped sessions. |
| [Papilio Tasks](https://github.com/amupouya/papilio-tasks) | Background jobs, scheduled work, and event consumers. |

[Release announcements on Telegram](https://t.me/papilio_framework)

## License

Papilio Tools is released under the [MIT license](https://github.com/amupouya/papilio-tools/blob/main/LICENSE).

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
