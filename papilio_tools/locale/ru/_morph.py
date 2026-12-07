from collections.abc import Sequence
from importlib import import_module
from typing import Protocol, Self, cast


class _Word(Protocol):
    @property
    def word(self) -> str: ...

    @property
    def normal_form(self) -> str: ...

    def inflect(self, grammemes: set[str], /) -> Self | None: ...


class _Analyzer(Protocol):
    def parse(self, word: str, /) -> Sequence[_Word]: ...


class _Native(Protocol):
    def MorphAnalyzer(self, *, lang: str) -> _Analyzer: ...


_native = cast(_Native, import_module("pymorphy3"))


class Analyzer:
    """Reuse a loaded Russian dictionary."""

    def __init__(self) -> None:
        self._analyzer = _native.MorphAnalyzer(lang="ru")

    def lemmas(self, word: str, /) -> tuple[str, ...]:
        """Return distinct dictionary forms in analyzer ranking order."""
        return tuple(
            dict.fromkeys(form.normal_form for form in self._analyzer.parse(word))
        )

    def inflect(self, word: str, /, *grammemes: str) -> str | None:
        """Return the first word form matching the requested grammatical tags."""
        tags = set(grammemes)
        for analysis in self._analyzer.parse(word):
            form = analysis.inflect(tags)
            if form is not None:
                return form.word
        return None
