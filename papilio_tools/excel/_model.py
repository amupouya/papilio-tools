from collections.abc import Callable
from dataclasses import MISSING, dataclass, fields, is_dataclass
from operator import attrgetter
from typing import cast, get_type_hints

from pydantic import BaseModel

from ._values import OutputValue


@dataclass(frozen=True, slots=True)
class ModelField:
    name: str
    required: bool
    metadata: tuple[object, ...]


def model_fields(model: type[object]) -> tuple[ModelField, ...]:
    if issubclass(model, BaseModel):
        return tuple(
            ModelField(name, field.is_required(), tuple(field.metadata))
            for name, field in model.model_fields.items()
        )

    if is_dataclass(model):
        declared = fields(model)
        hints = (
            get_type_hints(model, include_extras=True)
            if any(field.init and isinstance(field.type, str) for field in declared)
            else {}
        )
        return tuple(
            ModelField(
                field.name,
                field.default is MISSING and field.default_factory is MISSING,
                getattr(hints.get(field.name, field.type), "__metadata__", ()),
            )
            for field in declared
            if field.init
        )

    raise TypeError("An Excel model must be a Pydantic model or a dataclass.")


def projection(names: tuple[str, ...]) -> Callable[[object], tuple[OutputValue, ...]]:
    if len(names) == 1:
        getter = cast(Callable[[object], OutputValue], attrgetter(names[0]))
        return lambda model: (getter(model),)

    return cast(Callable[[object], tuple[OutputValue, ...]], attrgetter(*names))
