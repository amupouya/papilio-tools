from __future__ import annotations

from array import array as pack
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, Generic, Literal, TypeAlias, TypeVar, cast

T = TypeVar("T", bool, int, float)
_IntFormat = Literal["b", "h", "i", "q", "B", "H", "I", "Q"]
_Format = _IntFormat | Literal["?", "f", "d"]
if TYPE_CHECKING:
    View: TypeAlias = memoryview[bool] | memoryview[int] | memoryview[float]
else:
    View = memoryview


@dataclass(frozen=True, slots=True, eq=False)
class DType(Generic[T]):
    """The native storage format of an array."""

    name: str
    format: _Format
    itemsize: int
    pack: Callable[[Iterable[T]], View]


class Array(Generic[T]):
    """A read-only numeric view that keeps the buffer exporter alive."""

    __slots__ = ("_dtype", "_view")

    def __init__(self, view: View, dtype: DType[T], /) -> None:
        require_dtype(dtype)
        if view.ndim != 1:
            raise ValueError("Numeric requires a one-dimensional buffer")
        native_long = (view.format == "l" and dtype.format in ("i", "q")) or (
            view.format == "L" and dtype.format in ("I", "Q")
        )
        if (
            view.format != dtype.format and not native_long
        ) or view.itemsize != dtype.itemsize:
            raise TypeError(f"Expected a native {dtype.name} buffer")
        if view.suboffsets:
            raise TypeError("Numeric does not support indirect buffers")
        self._dtype = dtype
        self._view = view.toreadonly()

    @property
    def dtype(self) -> DType[T]:
        return self._dtype

    def __len__(self) -> int:
        return len(self._view)

    def view(self) -> View:
        """Borrow an independent read-only view without copying."""
        return memoryview(self._view)

    def tolist(self) -> list[T]:
        """Copy the array into a list of Python values."""
        items = self._view.tolist()
        return cast("list[T]", items)


def _bool_byte(value: bool, /) -> int:
    if type(value) is not bool:
        raise TypeError("A bool array requires bool values")
    return int(value)


def _pack_bool(values: Iterable[bool], /) -> View:
    mapped = map(_bool_byte, values)
    storage = bytes(mapped)
    return memoryview(storage).cast("?")


def _integer(name: str, kind: _IntFormat, width: int, /) -> DType[int]:
    def pack_values(values: Iterable[int], /) -> View:
        packed = pack(kind, values)
        return memoryview(packed)

    return DType(name, kind, width, pack_values)


def _pack_f32(values: Iterable[float], /) -> View:
    packed = pack("f", values)
    return memoryview(packed)


def _pack_f64(values: Iterable[float], /) -> View:
    packed = pack("d", values)
    return memoryview(packed)


bool_: Final[DType[bool]] = DType("bool", "?", 1, _pack_bool)
i8: Final = _integer("int8", "b", 1)
i16: Final = _integer("int16", "h", 2)
i32: Final = _integer("int32", "i", 4)
i64: Final = _integer("int64", "q", 8)
u8: Final = _integer("uint8", "B", 1)
u16: Final = _integer("uint16", "H", 2)
u32: Final = _integer("uint32", "I", 4)
u64: Final = _integer("uint64", "Q", 8)
f32: Final[DType[float]] = DType("float32", "f", 4, _pack_f32)
f64: Final[DType[float]] = DType("float64", "d", 8, _pack_f64)
_SUPPORTED = (bool_, i8, i16, i32, i64, u8, u16, u32, u64, f32, f64)


def require_dtype(dtype: DType[T], /) -> None:
    if dtype not in _SUPPORTED:
        raise TypeError("Expected a Numeric dtype")


def array(values: Iterable[T], /, *, dtype: DType[T]) -> Array[T]:
    """Pack Python values into an owned numeric buffer."""
    require_dtype(dtype)
    view = dtype.pack(values)
    return Array(view, dtype)


def from_buffer(view: View, /, *, dtype: DType[T]) -> Array[T]:
    """Borrow a matching native buffer without reinterpreting or copying it."""
    return Array(view, dtype)
