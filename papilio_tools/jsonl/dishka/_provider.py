from typing import TypeVar

from dishka import Provider, Scope
from pydantic import BaseModel

from .. import Jsonl

T = TypeVar("T", bound=BaseModel)


class JsonlProvider(Provider):
    """Provide one JSON Lines handler per model."""

    scope = Scope.APP

    def __init__(self) -> None:
        super().__init__()
        self.provide(self._jsonl)

    def _jsonl(self, model: type[T]) -> Jsonl[T]:
        return Jsonl(model)
