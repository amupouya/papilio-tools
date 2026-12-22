from collections.abc import Callable, Mapping
from dataclasses import dataclass
from inspect import Parameter, signature
from sys import modules
from typing import (
    Generic,
    NotRequired,
    Required,
    TypeVar,
    cast,
    get_origin,
    get_type_hints,
)
from typing import is_typeddict as stdlib_is_typeddict

from ._native import msgspec_schema, pydantic_schema

T = TypeVar("T")
_NEEDS_FACTORY = (
    "Mapper destinations need named parameters; wrap the callable in a factory"
)


@dataclass(frozen=True, slots=True)
class Target(Generic[T]):
    fields: tuple[tuple[str, bool], ...]
    build: Callable[[dict[str, object]], T]
    accepts_extra: bool = False
    positional: bool = False


def _is_typed_dict(factory: object) -> bool:
    if stdlib_is_typeddict(factory):
        return True
    extensions = modules.get("typing_extensions")
    check = getattr(extensions, "is_typeddict", None)
    if callable(check):
        is_model = check(factory)
        return bool(is_model)
    return False


def _typed_dict_fields(factory: Callable[..., object]) -> tuple[tuple[str, bool], ...]:
    raw_required_keys = getattr(factory, "__required_keys__")
    required = cast(frozenset[str], raw_required_keys)
    annotations: object = get_type_hints(factory, include_extras=True)
    hints = cast(Mapping[str, object], annotations)
    fields: list[tuple[str, bool]] = []
    for name, hint in hints.items():
        origin = get_origin(hint)
        is_required = origin is Required or (
            origin is not NotRequired and name in required
        )
        fields.append((name, is_required))
    return tuple(fields)


def _factory_target(factory: Callable[..., T]) -> Target[T]:
    def build(values: dict[str, object]) -> T:
        return factory(**values)

    if factory is dict:
        return Target((), build, accepts_extra=True)
    if _is_typed_dict(factory):
        keys = _typed_dict_fields(factory)
        return Target(keys, build)

    try:
        parameters = signature(factory).parameters.values()
    except (TypeError, ValueError) as error:
        raise TypeError(_NEEDS_FACTORY) from error

    fields: list[tuple[str, bool]] = []
    accepts_extra = False
    positional = True
    for parameter in parameters:
        if parameter.kind is Parameter.POSITIONAL_ONLY:
            raise TypeError(_NEEDS_FACTORY)
        if parameter.kind is Parameter.VAR_KEYWORD:
            accepts_extra = True
        elif parameter.kind is not Parameter.VAR_POSITIONAL:
            required = parameter.default is Parameter.empty
            fields.append((parameter.name, required))
            positional &= parameter.kind is Parameter.POSITIONAL_OR_KEYWORD
    fields_tuple = tuple(fields)
    return Target(fields_tuple, build, accepts_extra, positional)


def target_for(factory: Callable[..., T]) -> Target[T]:
    schema = None
    if isinstance(factory, type):
        target_type = cast(type[T], factory)
        schema = pydantic_schema(target_type) or msgspec_schema(target_type)
    if schema is not None:
        fields, build = schema
        return Target(fields, build)
    return _factory_target(factory)
