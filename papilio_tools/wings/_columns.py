from __future__ import annotations

from array import array
from dataclasses import dataclass
from enum import IntEnum
from math import isnan
from typing import TypeGuard

from ._packed import ROW_FORMAT, ColumnSpec


class Kind(IntEnum):
    I64 = 0
    U64 = 1
    F64 = 2
    BYTES = 3


@dataclass(frozen=True, slots=True)
class Encoding:
    columns: tuple[ColumnSpec, ...]
    sortable: bool
    domains: tuple[tuple[int, bool], ...]
    composite: bool


def _validity(values: tuple[object, ...], /) -> bytes | None:
    if None not in values:
        return None
    bits = bytearray((len(values) + 7) // 8)
    for i, value in enumerate(values):
        if value is not None:
            bits[i // 8] |= 1 << (i % 8)
    return bytes(bits)


def _integers(values: tuple[object, ...], /) -> ColumnSpec | None:
    lo = hi = 0
    for value in values:
        if isinstance(value, int):
            lo = min(lo, value)
            hi = max(hi, value)
    if lo < -(2**63) or hi >= 2**64 or (lo < 0 and hi >= 2**63):
        return None
    unsigned = hi >= 2**63
    data = array(
        "Q" if unsigned else "q",
        (value if isinstance(value, int) else 0 for value in values),
    )
    return Kind.U64 if unsigned else Kind.I64, data.tobytes(), _validity(values), None


def _floats(values: tuple[object, ...], /) -> ColumnSpec | None:
    data = array("d")
    for value in values:
        if isinstance(value, float):
            # Python's NaN equality is not the native total-order semantics.
            if isnan(value):
                return None
            data.append(value)
        else:
            data.append(0.0)
    return Kind.F64, data.tobytes(), _validity(values), None


def _bytes(values: tuple[object, ...], /) -> ColumnSpec:
    offsets = array(ROW_FORMAT, [0])
    data = bytearray()
    for value in values:
        if isinstance(value, str):
            encoded = value.encode("utf-8", "surrogatepass")
            data.extend(encoded)
        elif isinstance(value, bytes):
            data.extend(value)
        data_count = len(data)
        offsets.append(data_count)
    return Kind.BYTES, bytes(data), _validity(values), offsets.tobytes()


def _column(values: tuple[object, ...], /) -> ColumnSpec | None:
    kinds = {type(value) for value in values if value is not None}
    if kinds <= {int, bool}:
        return _integers(values)
    if kinds == {float}:
        return _floats(values)
    # Mixing text and bytes would change Python equality after encoding.
    if kinds == {str} or kinds == {bytes}:
        return _bytes(values)
    return None


def _plain_tuple(value: object, /) -> TypeGuard[tuple[object, ...]]:
    return type(value) is tuple


def _is_text(values: tuple[object, ...], /) -> bool:
    return any(type(value) is str for value in values)


def encode(values: tuple[object, ...], /) -> Encoding | None:
    first = values[0] if values else None
    if _plain_tuple(first):
        tuples: list[tuple[object, ...]] = []
        width = len(first)
        if not width:
            return None
        for value in values:
            if not _plain_tuple(value) or len(value) != width:
                return None
            tuples.append(value)
        columns: list[ColumnSpec] = []
        domains: list[tuple[int, bool]] = []
        for i in range(width):
            field = tuple(row[i] for row in tuples)
            column = _column(field)
            if column is None:
                return None
            columns.append(column)
            domains.append((column[0], _is_text(field)))
        columns_tuple = tuple(columns)
        domains_tuple = tuple(domains)
        complete = all((spec[2] is None for spec in columns))
        return Encoding(columns_tuple, complete, domains_tuple, True)
    column = _column(values)
    return (
        None
        if column is None
        else Encoding(
            (column,), column[2] is None, ((column[0], _is_text(values)),), False
        )
    )
