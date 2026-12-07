# Papilio Tools

Typed, framework-independent tools for Python libraries, workers, CLI programs,
and modular applications.

[فارسی](README.fa.md) · [Documentation](docs/README.md) · [Releases](https://github.com/amupouya/papilio-tools/releases) · [Contributing](CONTRIBUTING.md) · [License](LICENSE)

## Installation

Papilio Tools 0.1.0 supports Python 3.11 through 3.14. The base import uses only
the standard library. Install extras for the tools you use.

```sh
python -m pip install papilio-tools
python -m pip install 'papilio-tools[settings,delimited,jsonl]'
```

| Use | Guide |
| --- | --- |
| Discover files, modules, and typed exports | [Discovery](docs/discovery.md) |
| Load one validated configuration file with environment overrides | [Settings](docs/settings.md) |
| Work with typed Excel, CSV, TSV, and JSON Lines files | [Excel](docs/excel.md) · [CSV and TSV](docs/delimited.md) · [JSON Lines](docs/jsonl.md) |
| Use memory, Redis, or layered caches | [Cache](docs/cache.md) |
| Format localized values and work across calendars | [Locale](docs/locale.md) · [Dates](docs/dates.md) |
| Move synchronous work off the event loop | [Asyncio workers](docs/asyncio.md) |
| Register application-scoped tools and resources | [Dishka](docs/dishka.md) |
