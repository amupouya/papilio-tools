# Changelog

## 0.4.1

- Share the ascending and descending sort directions with `from papilio_tools.search import SortDirection`.

## 0.4.0

- Add [Validators](docs/validators.md) for value checks, custom predicates and
  exceptions, and ordered batch matching with per-key errors.
- Add `validate_each` to collect accepted rows and per-position errors in a
  typed `BatchResult` without stopping at the first rejection.

## 0.3.1

- Build and test Numeric and Wings wheels for Linux, Alpine, macOS, and
  Windows on x86-64 and ARM64. Bundle OpenBLAS with each Numeric wheel.
- Keep Numeric variance and standard deviation stable with extreme inputs,
  even on platforms without an extended-precision long double.

## 0.3.0

- Add `mapper.to()` for reusable conversions from mappings, objects, or
  arbitrary inputs to named factories. Dataclass and dictionary outputs need
  no extra dependency, and Pydantic and msgspec destinations validate natively.

## 0.2.1

- Keep asyncio workers, discovery, and settings in Papilio Tools. Remove the
  cache, locale, and tabular modules and their installation extras now that
  their standalone packages are available. See the [migration guide](docs/migration.md).
- Separate native Numeric from the Seq iterator helpers. Build its native
  companion with scikit-build-core and bundle OpenBLAS in repaired wheels.
- Support signed and unsigned 8-, 16-, 32-, and 64-bit integers, float32,
  float64, and boolean masks. Add median, quantile, percentile, and Euclidean
  norm to the typed numeric operations.
- Add lazy Seq pipelines for transformation, filtering, batches, windows,
  stable uniqueness, and sorted merging. Seq runs without optional dependencies.
- Add [LINQ-style Wings queries](docs/wings-linq.md) for in-memory Python
  objects, with optional native operations on prepared integer buffers and
  reusable multicolumn model keys.
- Keep both binary companions optional. Install `papilio-tools[numeric]` or
  `papilio-tools[wings]` on Linux x86-64 to select the corresponding wheel.

## 0.1.1

- Type the XlsxWriter option mapping used by the Excel helper. Its public API and workbook output are unchanged.

## 0.1.0

- Add the independently installable `papilio-tools` distribution and typed
  `papilio_tools` package for Python 3.11 through 3.14.
- Add strict typing, package builds, and isolated installed-wheel checks.
- Add asyncio thread and process helpers for single calls, managed pools,
  bounded batches, and optional cancellable process workers.
- Add discovery selectors for a single file, a directory tree, or an exact
  filename across multiple roots.
- Add native package discovery and typed selection of subclasses, objects,
  and named members from Python modules.
- Add typed application settings with native Pydantic Settings sources,
  standard-library INI parsing, and optional YAML support.
- Add typed Excel imports, streamed exports, template filling, and an optional
  Dishka provider.
- Add a typed, bounded memory cache and synchronous and asynchronous
  function memoization.
- Add an independently installable async Redis cache with namespaced binary
  values, per-key TTL, and atomic conditional insertion.
- Add batch reads, writes, and deletes to the memory and Redis caches.
- Add explicit-key loading, single and batch cache decorators, and local
  invalidation for application-owned subscribers.
- Add optional typed Redis JSON serialization with orjson and application-scoped
  cache binding with Dishka.
- Add Redis Cluster support and an optional layered Memory and Redis cache.
- Add locale-aware formatting, gettext catalogs, and independently installable
  tools for twelve languages.
- Add ISO and localized date parsing, date ranges, timezone validation,
  Jalali timestamps, and optional calendar conversions.
- Add typed CSV, TSV, and streaming JSON Lines file tools.
- Add optional Dishka providers for delimited files, JSON Lines, and settings.
- Add ordered composition of discovery paths and Python modules and
  selection of files relative to feature roots.
- Document settings refresh through native, validated snapshots.
