from configparser import ConfigParser
from pathlib import Path

from pydantic_settings import (
    BaseSettings,
    InitSettingsSource,
    JsonConfigSettingsSource,
    PydanticBaseSettingsSource,
    TomlConfigSettingsSource,
    YamlConfigSettingsSource,
)

_SOURCES = {
    ".json": JsonConfigSettingsSource,
    ".toml": TomlConfigSettingsSource,
    ".yaml": YamlConfigSettingsSource,
    ".yml": YamlConfigSettingsSource,
}


def file_source(
    settings_cls: type[BaseSettings], path: Path
) -> PydanticBaseSettingsSource:
    suffix = path.suffix.lower()
    if suffix == ".ini":
        values = _read_ini(path)
        return InitSettingsSource(settings_cls, values)

    source = _SOURCES.get(suffix)
    if source is None:
        raise ValueError(f"Unsupported settings file format: {path}")
    return source(settings_cls, path)


def _read_ini(path: Path) -> dict[str, object]:
    parser = ConfigParser(interpolation=None)
    parser.read(path, encoding="utf-8")
    defaults = parser.defaults()
    values: dict[str, object] = dict(defaults)
    values.update((name, dict(parser[name])) for name in parser.sections())
    return values
