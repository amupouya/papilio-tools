import sys
from pathlib import Path
from typing import assert_type

import pytest

from papilio_tools import discovery


def test_from_file_returns_an_absolute_path_for_a_regular_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = tmp_path / "settings.toml"
    config.touch()
    monkeypatch.chdir(tmp_path)

    assert assert_type(discovery.from_file("settings.toml"), Path) == config
    with pytest.raises(FileNotFoundError):
        discovery.from_file("missing.toml")
    with pytest.raises(IsADirectoryError):
        discovery.from_file(tmp_path)


def test_from_path_selects_files_at_the_requested_depth(tmp_path: Path) -> None:
    nested = tmp_path / "feature"
    nested.mkdir()
    module = nested / "db.py"
    module.write_text("raise RuntimeError('imported')\n", encoding="utf-8")
    config = tmp_path / "settings.toml"
    config.touch()
    empty = tmp_path / "empty"
    empty.mkdir()

    assert assert_type(discovery.from_path(tmp_path), list[Path]) == [module, config]
    assert discovery.from_path(tmp_path, recursive=False) == [config]
    assert discovery.from_path(empty) == []
    with pytest.raises(FileNotFoundError):
        discovery.from_path(tmp_path / "missing")
    with pytest.raises(NotADirectoryError):
        discovery.from_path(config)


def test_find_named_matches_exact_names_in_root_order_without_duplicates(
    tmp_path: Path,
) -> None:
    features = tmp_path / "features"
    billing = features / "billing"
    accounts = features / "accounts"
    plugins = tmp_path / "plugins"
    for directory in (billing, accounts, plugins):
        directory.mkdir(parents=True)
    (accounts / "DB.py").touch()
    (accounts / "other-db.py").touch()
    first = billing / "db.py"
    first.touch()
    second = plugins / "db.py"
    second.touch()
    third = features / "db.py"
    third.touch()

    matches = discovery.find_named(plugins, billing, features, filename="db.py")
    assert assert_type(matches, list[Path]) == [second, first, third]
    assert discovery.find_named(features, filename="db.py", recursive=False) == [third]


def test_find_named_treats_search_text_as_a_literal_and_rescans(tmp_path: Path) -> None:
    name = "db[1].py"
    assert discovery.find_named(tmp_path, filename=name) == []
    (tmp_path / "db1.py").touch()
    literal = tmp_path / name
    literal.touch()

    assert discovery.find_named(tmp_path, filename=name) == [literal]
    assert discovery.find_named(filename=name) == []
    with pytest.raises(ValueError, match="filename"):
        discovery.find_named(tmp_path, filename="feature/db.py")


def test_file_links_keep_the_first_path_and_directory_links_are_not_scanned(
    tmp_path: Path,
) -> None:
    original = tmp_path / "original"
    original.mkdir()
    target = original / "db.py"
    target.touch()
    external = tmp_path / "external"
    external.mkdir()
    (external / "db.py").touch()
    project = tmp_path / "project"
    project.mkdir()
    file_link = project / "db.py"
    directory_link = project / "external"

    try:
        file_link.symlink_to(target)
        directory_link.symlink_to(external, target_is_directory=True)
    except (NotImplementedError, OSError):
        pytest.skip("File and directory symlinks are unavailable")

    assert discovery.from_file(file_link) == file_link
    assert discovery.from_path(project) == [file_link]
    assert discovery.find_named(project, original, filename="db.py") == [file_link]


def test_from_path_accepts_python_packages_and_modules(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    name = "papilio_discovery_path_test"
    package = tmp_path / name
    nested = package / "features"
    nested.mkdir(parents=True)
    (package / "__init__.py").touch()
    (nested / "__init__.py").touch()
    (nested / "models.py").write_text("raise AssertionError('unexpected import')\n")
    (package / "providers.py").touch()
    monkeypatch.setattr(sys, "path", [str(tmp_path), *sys.path])

    root = discovery.load_module(name)
    assert assert_type(discovery.from_path(root), list[str]) == [
        name,
        f"{name}.features",
        f"{name}.features.models",
        f"{name}.providers",
    ]
    assert discovery.from_path(root, recursive=False) == [
        name,
        f"{name}.features",
        f"{name}.providers",
    ]
    providers = discovery.load_module(f"{name}.providers")
    assert discovery.from_path(providers) == [providers.__name__]


def test_find_relative_and_merge_preserve_selection_order(tmp_path: Path) -> None:
    billing = tmp_path / "billing"
    accounts = tmp_path / "accounts"
    plugin = tmp_path / "plugin"
    for root in (billing, accounts, plugin):
        (root / "domain").mkdir(parents=True)
    (accounts / "models.py").touch()
    (accounts / "domain" / "models.py").mkdir()
    first = billing / "domain" / "models.py"
    first.touch()
    second = plugin / "domain" / "models.py"
    second.touch()
    settings = tmp_path / "app.toml"
    settings.touch()

    matches = discovery.find_relative(
        plugin, accounts, billing, plugin, path="domain/models.py"
    )
    assert assert_type(matches, list[Path]) == [second, first]
    assert discovery.merge_paths(settings, *matches, settings, first) == [
        settings,
        second,
        first,
    ]
    with pytest.raises(ValueError, match="relative file path"):
        discovery.find_relative(billing, path="../outside.py")
    with pytest.raises(ValueError, match="relative file path"):
        discovery.find_relative(billing, path=first)
    with pytest.raises(FileNotFoundError):
        discovery.find_relative(tmp_path / "missing", path="domain/models.py")
