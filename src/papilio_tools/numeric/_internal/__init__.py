"""Private interfaces to the Numeric native wheel."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from . import _core  # pyright: ignore[reportMissingModuleSource]
else:
    try:
        from _papilio_tools_native import _core
    except ModuleNotFoundError as error:
        if error.name != "_papilio_tools_native":
            raise
        raise ModuleNotFoundError(
            "Numeric needs its native wheel. Install 'papilio-tools[numeric]'.",
            name=error.name,
        ) from None

__all__ = ["_core"]
