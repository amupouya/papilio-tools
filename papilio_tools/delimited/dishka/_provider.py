from typing import TypeVar

from dishka import Provider, Scope
from pydantic import BaseModel

from .. import Delimited

T = TypeVar("T", bound=BaseModel)


class DelimitedProvider(Provider):
    """Provide one configured delimited file handler per model."""

    scope = Scope.APP

    def __init__(self, *, delimiter: str = ",", encoding: str = "utf-8") -> None:
        super().__init__()
        self._delimiter = delimiter
        self._encoding = encoding

        self.provide(self._delimited)

    def _delimited(self, model: type[T]) -> Delimited[T]:
        return Delimited(model, delimiter=self._delimiter, encoding=self._encoding)
