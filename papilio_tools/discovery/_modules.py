from importlib import import_module as load_module
from types import ModuleType


def load_modules(*names: str) -> list[ModuleType]:
    """Load each dotted module name once, in first-seen order."""
    return [load_module(name) for name in dict.fromkeys(names)]
