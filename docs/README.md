# Papilio Tools documentation

Use the [development quickstart](../README.md#development-preview) to install
and check the typed package. It runs on Python 3.11 through 3.14 and its base
import uses the standard library.

Papilio Tools is the general-purpose library in the Papilio family. Web
integration belongs to Papilio API, relational data access belongs to Papilio
DB, and brokers and background jobs belong to Papilio Tasks.

Use [asyncio worker helpers](asyncio.md) to run synchronous work in a thread
or process pool from async code.

Use [Discovery](discovery.md) to select files from one or more roots.

Use [Settings](settings.md) to load and validate application configuration.

Use [Excel](excel.md) for typed workbook imports, exports, and templates.

Use [CSV and TSV](delimited.md) for typed delimited files.

Use [JSON Lines](jsonl.md) to stream typed records.

Use [Dishka](dishka.md) to register toolbox services and application-owned objects.

Use [Cache](cache.md) to choose between local memory, function memoization,
and Redis entries shared across workers.

Use [Locale](locale.md) for localized formatting, translations, and
language-specific tools.

See the [changelog](../CHANGELOG.md) for available capabilities and the
[contributor guide](../CONTRIBUTING.md) for testing installed distributions.
