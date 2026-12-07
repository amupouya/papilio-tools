import pytest


def test_settings_provider_binds_the_startup_snapshot() -> None:
    pytest.importorskip("pydantic_settings")
    pytest.importorskip("dishka")
    from dishka import make_container

    from papilio_tools.settings import Settings
    from papilio_tools.settings.dishka import SettingsProvider

    class AppSettings(Settings):
        workers: int = 2

    settings = AppSettings(workers=4)
    container = make_container(SettingsProvider(settings))
    try:
        assert container.get(AppSettings) is settings
    finally:
        container.close()
