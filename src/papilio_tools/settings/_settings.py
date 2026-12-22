from pathlib import Path
from typing import cast

from pydantic_settings import BaseSettings, PydanticBaseSettingsSource
from pydantic_settings import SettingsConfigDict as PydanticSettingsConfigDict

from ._files import file_source


class SettingsConfigDict(PydanticSettingsConfigDict, total=False):
    """Native settings options with a path to one configuration file."""

    config_file: str | Path | None


class Settings(BaseSettings):
    """Read one configuration file alongside native Pydantic sources."""

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        sources = super().settings_customise_sources(
            settings_cls,
            init_settings,
            env_settings,
            dotenv_settings,
            file_secret_settings,
        )
        config = cast(SettingsConfigDict, settings_cls.model_config)
        file = config.get("config_file")
        if file is None:
            return sources

        path = Path(file).expanduser()
        source = file_source(settings_cls, path)
        return (*sources, source)
