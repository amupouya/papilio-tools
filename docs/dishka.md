# Dishka

Register toolbox providers at application setup. The same providers work
with sync and async Dishka containers.

| Capability | Provider | Application-scope dependency |
| --- | --- | --- |
| [Excel](excel.md#dishka) | `ExcelProvider()` | One workbook handler |
| [CSV and TSV](delimited.md#dishka) | `DelimitedProvider(delimiter=",")` | One configured handler per model |
| [JSON Lines](jsonl.md#dishka) | `JsonlProvider()` | One handler per model |
| [Settings](settings.md#dishka) | `SettingsProvider(settings)` | An application-owned, validated settings instance |
| [Cache](cache.md#dishka) | `CacheProvider(cache, provides=...)` | A cache instance with an explicit injection key |

File handlers open files for individual calls. Use Dishka components for
independently configured handlers of the same model. Keep creation and cleanup
of clients and worker pools in the application provider that owns their scope.
[Dishka components](https://dishka.readthedocs.io/en/stable/advanced/components.html)

Run discovery at setup and register the resulting instances or factories.
Call formatting, date, and worker functions directly. Inject application
configuration such as a selected locale or an executor when services share it.
