# Settings

Install the settings extra to load and validate application settings with
Pydantic Settings.

```sh
python -m pip install 'papilio-tools[settings]'
```

Put your application's settings in one file. For example, create `app.toml`
with a section for the database.

```toml
workers = 2

[database]
host = "localhost"
port = 5434
```

```python
from pydantic import BaseModel

from papilio_tools.settings import Settings, SettingsConfigDict


class Database(BaseModel):
    host: str = "localhost"
    port: int = 5432


class AppSettings(Settings):
    model_config = SettingsConfigDict(
        config_file="app.toml", env_prefix="APP_", env_nested_delimiter="__"
    )
    workers: int = 1
    database: Database = Database()


settings = AppSettings()
print(settings.database.port)
```

The example prints `5434`. Set `APP_DATABASE__PORT=5433` in the environment
to override the port while keeping the host from the file. Instantiate the
settings at application startup and pass them to the code that uses them.

## Choose a file format

- **TOML, JSON, YAML, and INI** use `config_file` with a single path. The file
  extension selects the reader. Install `papilio-tools[settings-yaml]` to
  read `.yml` or `.yaml` files.
- **Dotenv** uses Pydantic's native
  `SettingsConfigDict(env_file=".env", env_prefix="APP_", env_nested_delimiter="__")`.
  The example can then read `APP_WORKERS`, `APP_DATABASE__HOST`, and
  `APP_DATABASE__PORT` from `.env`.

TOML, JSON, YAML, and dotenv support multiple levels of nested settings. INI
maps each section to one nested model. Its `[DEFAULT]` also provides
top-level values. Pydantic converts INI strings according to the field types.

## Sources and priority

Pydantic Settings combines the sources. Explicit constructor arguments take
priority over environment variables, dotenv files, secret files, configuration
file values, and field defaults, in that order. Pydantic merges nested
mappings and raises a `ValidationError` when a field fails validation.

Relative configuration paths are relative to the process's current working
directory. Use absolute paths when an application has a different config
directory. Missing files are skipped and parser errors from existing files
reach the caller.

## Dishka

Install `papilio-tools[settings-dishka]` and register a validated instance
with `SettingsProvider`. Services declare the concrete settings type.

```python
from dishka import make_container

from papilio_tools.settings.dishka import SettingsProvider

settings = AppSettings()
container = make_container(SettingsProvider(settings))
try:
    assert container.get(AppSettings) is settings
finally:
    container.close()
```
