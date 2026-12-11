# Papilio Tools documentation

Use the [installation guide](../README.md#installation) to install
and check the typed package. It runs on Python 3.11 through 3.14 and its base
import uses the standard library.

Papilio Tools is the general-purpose library in the Papilio family. Web
integration belongs to Papilio API, relational data access belongs to Papilio
DB, and brokers and background jobs belong to Papilio Tasks.

Use [asyncio worker helpers](asyncio.md) to run synchronous work in a thread
or process pool from async code.

Use [Discovery](discovery.md) to select files from one or more roots.

Use [Settings](settings.md) to load and validate application configuration.

Use [Seq](seq.md) to compose and batch ordinary Python iterables lazily.

Use [Wings](wings.md) for typed in-memory queries, grouping, and joins.

Use the [Mapper](mapper.md) to prepare reusable conversions to models or
named factories.

Use [Validators](validators.md) to apply value checks, validate rows, and
match batches with application-defined errors.

Use [Numeric](numeric.md) for typed buffers and native math. Its optional
wheel is separate from the base Tools install.

Use [Dishka](dishka.md) to register a validated settings snapshot.

The [migration guide](migration.md) maps the previous cache, locale, and
tabular imports and extras to their standalone packages.

See the [changelog](../CHANGELOG.md) for available capabilities and the
[contributor guide](../CONTRIBUTING.md) for testing installed distributions.
