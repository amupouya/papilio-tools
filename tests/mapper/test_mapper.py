from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal
from types import MappingProxyType
from typing import NotRequired, Required, TypedDict, assert_type

import pytest

from papilio_tools import mapper, wings


@dataclass(frozen=True, slots=True)
class Row:
    id: int
    name: str

    @property
    def unused(self) -> str:
        raise AssertionError("the source must not be dumped or scanned")


@dataclass(frozen=True, slots=True)
class View:
    id: int
    name: str
    active: bool = True
    tags: list[str] = field(default_factory=list[str])


def test_one_mapper_reads_keys_or_attributes_and_keeps_defaults() -> None:
    convert = mapper.to(View)
    first = assert_type(convert(Row(0, "")), View)
    second = convert(MappingProxyType({"id": 0, "name": "", "active": False}))
    assert first == View(0, "")
    assert second == View(0, "", active=False)
    assert first.tags is not second.tags


def test_selectors_receive_the_source_and_compose_with_lazy_wings() -> None:
    seen: list[Row] = []

    @dataclass(frozen=True)
    class Label:
        name: str

    label = mapper.to(Label)

    def name(row: Row) -> str:
        seen.append(row)
        return label(row).name.strip().upper()

    convert = mapper.to(View, name=name)
    first = Row(5, " Ada ")
    second = Row(6, " Leo ")
    query = wings.query(iter((first, second))).select(convert).take(1)
    assert seen == []
    assert query.to_list() == [View(5, "ADA")]
    assert seen == [first]


def test_factories_cover_scalar_inputs_and_non_model_outputs() -> None:
    @dataclass(frozen=True)
    class Amount:
        value: Decimal

    def value(text: str) -> Decimal:
        return Decimal(text)

    def pair(id: int, name: str) -> tuple[int, str]:
        return id, name

    convert = mapper.to(Amount, value=value)
    to_pair = mapper.to(pair)
    assert assert_type(convert("12.50"), Amount) == Amount(Decimal("12.50"))
    assert assert_type(to_pair(Row(7, "Ada")), tuple[int, str]) == (7, "Ada")
    assert to_pair({"id": 8, "name": "Leo"}) == (8, "Leo")
    mapped_input = MappingProxyType({"id": 9, "name": "Nia"})
    assert to_pair(mapped_input) == (9, "Nia")


class Output(TypedDict, total=False):
    id: Required[int]
    active: NotRequired[bool]


def test_dictionary_destinations_keep_only_declared_keys() -> None:
    def id_of(row: Row) -> int:
        return row.id

    to_output = mapper.to(Output)
    to_dict = mapper.to(dict, user_id=id_of)
    assert assert_type(to_output({"id": 9, "name": "Ada"}), Output) == {"id": 9}
    assert to_output({"id": 0, "active": False}) == {"id": 0, "active": False}
    assert to_dict(Row(9, "Ada")) == {"user_id": 9}
    with pytest.raises(KeyError, match="id"):
        to_output({"active": True})


def test_malformed_plans_and_missing_values_fail_at_the_right_time() -> None:
    def unchanged(row: Row) -> str:
        return row.name

    with pytest.raises(TypeError, match="nmae"):
        mapper.to(View, nmae=unchanged)
    with pytest.raises(TypeError, match="explicit selectors"):
        mapper.to(dict)
    missing: defaultdict[str, str] = defaultdict(str)
    convert = mapper.to(View)
    with pytest.raises(KeyError, match="id"):
        convert(missing)
    assert not missing


def test_preserves_none_and_does_not_hide_descriptor_or_selector_errors() -> None:
    @dataclass(frozen=True)
    class Nullable:
        label: str | None = "default"

    error = AttributeError("attribute provider failed")

    class Broken:
        @property
        def label(self) -> str:
            raise error

    def fail(_row: object) -> str:
        raise error

    convert = mapper.to(Nullable)
    assert convert({"label": None}).label is None
    assert convert(object()).label == "default"
    with pytest.raises(AttributeError) as raised:
        convert(Broken())
    assert raised.value is error
    explicit = mapper.to(Nullable, label=fail)
    with pytest.raises(AttributeError) as raised:
        explicit({})
    assert raised.value is error
