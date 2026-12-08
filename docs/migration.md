# Move extracted capabilities out of Papilio Tools

The next Papilio Tools release removes the modules below and their optional
extras. The new packages are available on PyPI. No old import path redirects
to them. If you cannot migrate yet, pin the previous release of
`papilio-tools` while you update your imports.

| What moved | Old import | New import | Install |
| --- | --- | --- | --- |
| Memory cache and memoization | `papilio_tools.cache.memory` | `papilio_cache.memory` | `papilio-cache[memory]` |
| Redis and its JSON codec | `papilio_tools.cache.redis` and `papilio_tools.cache.redis.json` | `papilio_cache.redis` | `papilio-cache[redis-json]` |
| Layered cache, invalidation and cache provider | `papilio_tools.cache.layered`, `papilio_tools.cache.invalidation` and `papilio_tools.cache.dishka` | `papilio_cache.layered`, `papilio_cache.invalidation` and `papilio_cache.dishka` | `papilio-cache[layered,dishka]` |
| Formatting, locale, dates, calendars and language tools | `papilio_tools.locale` | `papilio_locale` | `papilio-locale`, with extras such as `[fa,dates]` |
| Excel, CSV/TSV and JSON Lines | `papilio_tools.excel`, `papilio_tools.delimited` and `papilio_tools.jsonl` | `papilio_tabular.excel`, `papilio_tabular.delimited` and `papilio_tabular.jsonl` | `papilio-tabular[excel,delimited,jsonl]` |

For file providers, also install the `dishka` extra from Tabular. For Redis
caching, pass a binary `papilio_redis.Client` or `ClusterClient` to
`RedisCache` instead of passing a `redis-py` client. The application still
opens and closes the client.

For example, install `papilio-tabular[excel]` and change the Excel import.
The worksheet model and scan call stay the same.

```diff
-from papilio_tools.excel import Excel, Sheet
+from papilio_tabular.excel import Excel, Sheet
```

See the standalone guides for [Cache](https://github.com/amupouya/papilio-cache/tree/main/docs),
[Locale](https://github.com/amupouya/papilio-locale/tree/main/docs), and
[Tabular](https://github.com/amupouya/papilio-tabular/tree/main/docs).
[Asyncio](asyncio.md), [discovery](discovery.md), and [settings](settings.md)
retain their imports and extras in Papilio Tools.
