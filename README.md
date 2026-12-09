<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/amupouya/papilio-tools/main/assets/logo-dark.webp">
    <img src="https://raw.githubusercontent.com/amupouya/papilio-tools/main/assets/logo-light.webp" width="540" alt="Papilio Tools">
  </picture>
  <h1>Papilio Tools</h1>
  <p>Typed tools for modular Python applications, including discovery, settings, iterators, numeric operations, queries, and mapping.</p>
  <p>Built on the Python standard library, with optional integrations including <a href="https://docs.pydantic.dev/">Pydantic</a> and <a href="https://dishka.readthedocs.io/">Dishka</a></p>
  <p>
    <a href="https://github.com/amupouya/papilio-tools/blob/main/CHANGELOG.md"><img alt="Repository version 0.3.0" src="https://img.shields.io/badge/version-0.3.0-C64F2A"></a>
    <a href="https://pypi.org/project/papilio-tools/"><img alt="Published version on PyPI" src="https://img.shields.io/pypi/v/papilio-tools?color=C64F2A"></a>
    <a href="https://github.com/amupouya/papilio-tools/actions/workflows/ci.yml"><img alt="CI status on main" src="https://github.com/amupouya/papilio-tools/actions/workflows/ci.yml/badge.svg?branch=main&amp;event=push"></a>
    <a href="https://t.me/papilio_framework"><img alt="Papilio Telegram channel" src="https://img.shields.io/badge/Telegram-Papilio-26A5E4?logo=telegram&amp;logoColor=white"></a>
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

Papilio Tools is the general-purpose toolbox in the Papilio family.
Use its independent helpers from libraries, workers, CLI programs, and
modular applications.

## What you can build

| Tool | What you can do |
| --- | --- |
| [**Discovery**][discovery] | Select files and packages across features and load typed exports at startup. |
| [**Settings**][settings] | Validate one configuration file with environment and constructor overrides. |
| [**Asyncio workers**][asyncio] | Run synchronous work in thread and process pools from async code. |
| [**Dishka**][dishka] | Register a validated settings snapshot at application scope. |
| [**Seq**][seq] | Transform, window and batch ordinary iterables. |
| [**Numeric**][numeric] | Work with typed buffers and native numeric operations. |
| [**Wings**][wings] | Compose typed, in-memory queries over ordinary models or prepared keys. |
| [**Mapper**][mapper] | Prepare a reusable conversion from records to a model or factory. |

## Installation

The base package uses the Python standard library. Install only the extras
you need.

```sh
python -m pip install papilio-tools
```

## Run a bounded batch

Save this as `example.py` and run `python example.py`. It prints `[7, 5]`
in input order, without installing any extras.

```python
import asyncio

from papilio_tools.asyncio import thread


async def main() -> None:
    lengths = await thread.map(len, ("billing", "users"), limit=2)
    print(lengths)


asyncio.run(main())
```

Cache, locale, and tabular features have moved to separate packages. Use
the [migration guide][migration] to update existing imports and extras.

## Papilio ecosystem

| Project | Use it for |
| --- | --- |
| [Papilio API](https://github.com/amupouya/papilio-api) | HTTP APIs, controllers, validation, and responses for FastAPI and Litestar. |
| [Papilio DB](https://github.com/amupouya/papilio-db) | Relational database access, repositories, migrations, and scoped sessions. |
| [Papilio Tasks](https://github.com/amupouya/papilio-tasks) | Background jobs, scheduled work, and event consumers. |
| [Papilio Cache](https://github.com/amupouya/papilio-cache) | Memory, Redis, and layered caching. |
| [Papilio Locale](https://github.com/amupouya/papilio-locale) | Locale formatting, language utilities, dates, and calendars. |
| [Papilio Tabular](https://github.com/amupouya/papilio-tabular) | Typed Excel, CSV/TSV, and JSON Lines files. |

[Release announcements on Telegram](https://t.me/papilio_framework)

## License

Papilio Tools is released under the [MIT license](https://github.com/amupouya/papilio-tools/blob/main/LICENSE).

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
