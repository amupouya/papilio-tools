from collections.abc import Iterator
from types import ModuleType
from typing import TypeVar, overload

T = TypeVar("T")


def classes(
    module: ModuleType, base: type[T], /, *, include_imported: bool = False
) -> list[type[T]]:
    """Select public subclasses, excluding the base and collapsing aliases."""
    matches = {
        id(value): value
        for value in _public_values(module)
        if isinstance(value, type)
        and value is not base
        and issubclass(value, base)
        and (include_imported or value.__module__ == module.__name__)
    }
    values = matches.values()
    return list(values)


def objects(module: ModuleType, kind: type[T], /) -> list[T]:
    """Select public instances of a type, keeping each object once."""
    matches = {
        id(value): value for value in _public_values(module) if isinstance(value, kind)
    }
    values = matches.values()
    return list(values)


@overload
def get(module: ModuleType, name: str, /) -> object: ...


@overload
def get(module: ModuleType, name: str, /, *, kind: type[T]) -> T: ...


def get(module: ModuleType, name: str, /, *, kind: type[T] | None = None) -> object:
    """Get one declared member by name, optionally checking its type."""
    namespace: dict[str, object] = vars(module)
    try:
        value = namespace[name]
    except KeyError:
        raise AttributeError(
            f"Module {module.__name__!r} has no member {name!r}"
        ) from None
    if kind is not None and not isinstance(value, kind):
        raise TypeError(
            f"{module.__name__}.{name} must be an instance of {kind.__name__}"
        )
    return value


def _public_values(module: ModuleType) -> Iterator[object]:
    namespace: dict[str, object] = vars(module)
    for name in sorted(namespace):
        if not name.startswith("_"):
            yield namespace[name]
