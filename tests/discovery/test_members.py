import sys
from pathlib import Path
from typing import assert_type

import pytest

from papilio_tools import discovery


def test_discover_classes_and_objects_from_a_module(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "path", [str(tmp_path), *sys.path])
    file = tmp_path / "papilio_test_members.py"
    file.write_text(
        """from builtins import DeprecationWarning as Imported

Base = Warning

class Handler(Warning):
    pass

class _Private(Warning):
    pass

Alias = Handler
primary = Handler("primary")
same = primary
other = Handler("other")
count = 0

def __getattr__(name):
    raise AssertionError("discovery used dynamic lookup")
""",
        encoding="utf-8",
    )
    module = discovery.load_module(file.stem)
    handler = discovery.get(module, "Handler", kind=type)
    assert assert_type(discovery.classes(module, Warning), list[type[Warning]]) == [
        handler
    ]
    assert discovery.classes(module, Warning, include_imported=True) == [
        handler,
        DeprecationWarning,
    ]

    primary = discovery.get(module, "primary", kind=Warning)
    other = discovery.get(module, "other", kind=Warning)
    assert assert_type(discovery.objects(module, Warning), list[Warning]) == [
        other,
        primary,
    ]
    assert assert_type(discovery.get(module, "count", kind=int), int) == 0
    with pytest.raises(AttributeError, match="missing"):
        discovery.get(module, "missing")
    with pytest.raises(TypeError, match="must be an instance of str"):
        discovery.get(module, "count", kind=str)


def test_dotted_module_loading_preserves_package_imports(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    package = tmp_path / "papilio_discovery_test_package"
    package.mkdir()
    (package / "__init__.py").touch()
    (package / "base.py").write_text("class Base:\n    pass\n", encoding="utf-8")
    (package / "providers.py").write_text(
        "from .base import Base\n\nclass Provider(Base):\n    pass\n", encoding="utf-8"
    )
    monkeypatch.setattr(sys, "path", [str(tmp_path), *sys.path])

    module = discovery.load_module("papilio_discovery_test_package.providers")

    base = discovery.get(module, "Base", kind=type)
    provider = discovery.get(module, "Provider", kind=type)
    assert discovery.classes(module, base) == [provider]
    assert discovery.load_module(module.__name__) is module
