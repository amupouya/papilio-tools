from collections.abc import Callable, Mapping
from inspect import signature
from sys import modules
from typing import Protocol, TypeVar, cast

T = TypeVar("T")


class _PydanticField(Protocol):
    def is_required(self) -> bool: ...


class _StructField(Protocol):
    @property
    def name(self) -> str: ...

    @property
    def encode_name(self) -> str: ...

    @property
    def required(self) -> bool: ...


_Schema = tuple[tuple[tuple[str, bool], ...], Callable[[dict[str, object]], T]]


def pydantic_schema(target: type[T]) -> _Schema[T] | None:
    module = modules.get("pydantic.main")
    base = getattr(module, "BaseModel", None)
    if not isinstance(base, type) or not issubclass(target, base):
        return None

    raw_model_fields = getattr(target, "model_fields")
    model_fields = cast(Mapping[str, _PydanticField], raw_model_fields)
    fields = tuple((name, info.is_required()) for name, info in model_fields.items())
    raw_model_validate = getattr(target, "model_validate")
    validate = cast(Callable[..., T], raw_model_validate)
    if getattr(target, "__pydantic_root_model__", False):

        def build_root(values: dict[str, object]) -> T:
            return validate(values["root"]) if "root" in values else target()

        return fields, build_root

    validator = getattr(base, "model_validate")
    base_validate = cast(Callable[..., object], validator)
    if not {"by_name", "by_alias"} <= signature(base_validate).parameters.keys():
        message = "Pydantic destinations need 2.11+; use a factory on older versions"
        raise TypeError(message)

    def build(values: dict[str, object]) -> T:
        return validate(values, by_name=True, by_alias=False)

    return fields, build


def msgspec_schema(target: type[T]) -> _Schema[T] | None:
    module = modules.get("msgspec")
    base = getattr(module, "Struct", None)
    if not isinstance(base, type) or not issubclass(target, base):
        return None

    structs = getattr(module, "structs")
    raw_fields = getattr(structs, "fields")
    describe = cast(Callable[[type[T]], tuple[_StructField, ...]], raw_fields)
    raw_convert = getattr(module, "convert")
    convert = cast(Callable[..., T], raw_convert)
    members = describe(target)
    fields = tuple((member.name, member.required) for member in members)
    aliases = {
        member.name: member.encode_name
        for member in members
        if member.name != member.encode_name
    }

    def build(values: dict[str, object]) -> T:
        if aliases:
            values = {aliases.get(name, name): value for name, value in values.items()}
        return convert(values, type=target)

    return fields, build
