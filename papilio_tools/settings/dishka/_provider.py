from dishka import Provider, Scope
from pydantic_settings import BaseSettings


class SettingsProvider(Provider):
    """Provide a validated settings instance under its concrete type."""

    def __init__(self, settings: BaseSettings, /) -> None:
        super().__init__(scope=Scope.APP)
        self.provide(lambda: settings, provides=type(settings))
