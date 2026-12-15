from dishka import Provider, Scope
from pydantic_settings import BaseSettings


class SettingsProvider(Provider):
    """Provide a validated settings instance under its concrete type."""

    def __init__(self, settings: BaseSettings, /) -> None:
        super().__init__(scope=Scope.APP)
        settings_type = type(settings)
        self.provide(lambda: settings, provides=settings_type)
