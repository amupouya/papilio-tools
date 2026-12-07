from pathlib import Path
from typing import assert_type

import pytest


def test_native_sources_keep_priority(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pytest.importorskip("pydantic_settings")
    from papilio_tools.settings import Settings, SettingsConfigDict

    file = tmp_path / "app.toml"
    file.write_text("workers = 2\n", encoding="utf-8")
    dotenv = tmp_path / ".env"
    dotenv.write_text("PAPILIO_TEST_WORKERS=4\n", encoding="utf-8")
    secret_dir = tmp_path / "secrets"
    secret_dir.mkdir()
    secret = secret_dir / "PAPILIO_TEST_WORKERS"
    secret.write_text("7\n", encoding="utf-8")
    monkeypatch.setenv("PAPILIO_TEST_WORKERS", "5")

    class AppSettings(Settings):
        model_config = SettingsConfigDict(
            config_file=file,
            env_prefix="PAPILIO_TEST_",
            env_file=dotenv,
            secrets_dir=secret_dir,
        )

        workers: int = 1

    settings = AppSettings()
    assert assert_type(settings.workers, int) == 5
    assert AppSettings(workers=6).workers == 6
    monkeypatch.delenv("PAPILIO_TEST_WORKERS")
    assert AppSettings().workers == 4
    dotenv.unlink()
    assert AppSettings().workers == 7
    secret.unlink()
    assert AppSettings().workers == 2
    file.unlink()
    assert AppSettings().workers == 1


@pytest.mark.parametrize(
    ("name", "content"),
    [
        ("app.toml", "[database.pool]\nsize = 10\ntimeout = 20\n"),
        ("app.json", '{"database": {"pool": {"size": 10, "timeout": 20}}}'),
        ("app.yml", "database:\n  pool:\n    size: 10\n    timeout: 20\n"),
    ],
)
def test_single_file_reads_nested_settings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str, content: str
) -> None:
    pytest.importorskip("pydantic_settings")
    if name.endswith(".yml"):
        pytest.importorskip("yaml")
    from pydantic import BaseModel, Field

    from papilio_tools.settings import Settings, SettingsConfigDict

    file = tmp_path / name
    file.write_text(content, encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    class Pool(BaseModel):
        size: int
        timeout: int

    class Database(BaseModel):
        pool: Pool

    class AppSettings(Settings):
        model_config = SettingsConfigDict(
            config_file=name, env_prefix="PAPILIO_TEST_", env_nested_delimiter="__"
        )
        database: Database = Field(default=...)

    assert AppSettings().database.pool.size == 10
    monkeypatch.setenv("PAPILIO_TEST_DATABASE__POOL__SIZE", "24")
    settings = AppSettings()
    assert settings.database.pool.size == 24
    assert settings.database.pool.timeout == 20


def test_ini_uses_configparser_and_pydantic_types(tmp_path: Path) -> None:
    pytest.importorskip("pydantic_settings")
    from pydantic import BaseModel

    from papilio_tools.settings import Settings, SettingsConfigDict

    ini = tmp_path / "app.ini"
    ini.write_text("[database]\nport = 5432\nurl = sqlite:///a%20b\n", encoding="utf-8")

    class Database(BaseModel):
        port: int
        url: str

    class AppSettings(Settings):
        model_config = SettingsConfigDict(config_file=ini)
        database: Database = Database(port=0, url="")

    settings = AppSettings()
    assert settings.database.port == 5432
    assert settings.database.url == "sqlite:///a%20b"


def test_invalid_file_values_raise_native_validation_error(tmp_path: Path) -> None:
    pytest.importorskip("pydantic_settings")
    from pydantic import ValidationError

    from papilio_tools.settings import Settings, SettingsConfigDict

    file = tmp_path / "app.json"
    file.write_text('{"workers": "invalid"}', encoding="utf-8")

    class AppSettings(Settings):
        model_config = SettingsConfigDict(config_file=file)
        workers: int = 1

    with pytest.raises(ValidationError) as error:
        AppSettings()
    assert error.value.errors()[0]["loc"] == ("workers",)


def test_dotenv_file_reads_nested_settings(tmp_path: Path) -> None:
    pytest.importorskip("pydantic_settings")
    from pydantic import BaseModel, Field

    from papilio_tools.settings import Settings, SettingsConfigDict

    file = tmp_path / ".env"
    file.write_text("PAPILIO_TEST_DATABASE__POOL__SIZE=10\n", encoding="utf-8")

    class Pool(BaseModel):
        size: int

    class Database(BaseModel):
        pool: Pool

    class AppSettings(Settings):
        model_config = SettingsConfigDict(
            env_file=file, env_prefix="PAPILIO_TEST_", env_nested_delimiter="__"
        )
        database: Database = Field(default=...)

    assert AppSettings().database.pool.size == 10


def test_refresh_validates_a_new_snapshot_before_replacing_the_old_one(
    tmp_path: Path,
) -> None:
    pytest.importorskip("pydantic_settings")
    from pydantic import ValidationError

    from papilio_tools.settings import Settings, SettingsConfigDict

    file = tmp_path / "app.toml"
    file.write_text("workers = 2\n", encoding="utf-8")

    class AppSettings(Settings):
        model_config = SettingsConfigDict(config_file=file)
        workers: int = 1

    settings = AppSettings()
    file.write_text('workers = "invalid"\n', encoding="utf-8")
    with pytest.raises(ValidationError):
        settings = AppSettings()
    assert settings.workers == 2

    file.write_text("workers = 4\n", encoding="utf-8")
    refreshed = AppSettings()
    assert refreshed.workers == 4
    assert settings.workers == 2
