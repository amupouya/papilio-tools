from collections.abc import Callable, Mapping
from operator import attrgetter, itemgetter
from typing import TypeVar, cast, overload

from ._target import target_for

S = TypeVar("S")
T = TypeVar("T")
_MISSING = object()


def _mapping_values(
    source: Mapping[str, object], required: tuple[str, ...], optional: tuple[str, ...]
) -> dict[str, object]:
    values: dict[str, object] = {}
    for name in required:
        value = source.get(name, _MISSING)
        if value is _MISSING:
            raise KeyError(name)
        values[name] = value
    for name in optional:
        value = source.get(name, _MISSING)
        if value is not _MISSING:
            values[name] = value
    return values


def _attribute_values(
    source: object, required: tuple[str, ...], optional: tuple[str, ...]
) -> dict[str, object]:
    values: dict[str, object] = {name: getattr(source, name) for name in required}
    for name in optional:
        try:
            values[name] = getattr(source, name)
        except AttributeError:
            # A declared descriptor that failed is not an absent optional field.
            for kind in type(source).__mro__:
                if name in vars(kind):
                    raise
    return values


def _positional(
    factory: Callable[..., T], names: tuple[str, ...]
) -> Callable[[object], T]:
    attrs: Callable[[object], tuple[object, ...]] = attrgetter(*names)
    key_reader = cast(Callable[..., Callable[[object], tuple[object, ...]]], itemgetter)
    keys = key_reader(*names)

    def convert(source: object) -> T:
        value: object = source
        if type(value) is dict:
            values = keys(source)
            return factory(*values)
        if isinstance(value, Mapping):
            row = cast(Mapping[str, object], value)
            fields = _mapping_values(row, names, ())
            return factory(**fields)
        values = attrs(source)
        return factory(*values)

    return convert


@overload
def to(factory: Callable[..., T], /) -> Callable[[object], T]: ...


@overload
def to(
    factory: Callable[..., T], /, **fields: Callable[[S], object]
) -> Callable[[S], T]: ...


def to(
    factory: Callable[..., T], /, **fields: Callable[[S], object]
) -> Callable[[S], T]:
    """Prepare a destination once and return a callable that converts a source.

    Explicit selectors receive the complete source. Other destination fields
    read a same-named mapping key or attribute and preserve destination defaults.
    """
    target = target_for(factory)
    build = target.build
    if not target.accepts_extra:
        unknown = fields.keys() - {name for name, _ in target.fields}
        if unknown:
            ordered = sorted(unknown)
            names = ", ".join(ordered)
            raise TypeError(f"Unknown destination fields: {names}")
    if target.accepts_extra and not target.fields and not fields:
        raise TypeError("A destination without named fields needs explicit selectors")

    required = tuple(
        name for name, needed in target.fields if needed and name not in fields
    )
    optional = tuple(
        name for name, needed in target.fields if not needed and name not in fields
    )
    entries = fields.items()
    selectors = tuple(entries)

    if target.positional and not selectors and not optional and len(required) > 1:
        return _positional(factory, required)

    if not required and not optional:

        def explicit(source: S) -> T:
            values = {name: select(source) for name, select in selectors}
            return build(values)

        return explicit

    def convert(source: S) -> T:
        value: object = source
        if type(value) is dict or isinstance(value, Mapping):
            row = cast(Mapping[str, object], value)
            values = _mapping_values(row, required, optional)
        else:
            values = _attribute_values(value, required, optional)
        for name, select in selectors:
            values[name] = select(source)
        return build(values)

    return convert
