from dishka import Provider, Scope

from .._excel import Excel


class ExcelProvider(Provider):
    """Provide one stateless Excel instance per application."""

    scope = Scope.APP

    def __init__(self) -> None:
        super().__init__()
        self.provide(Excel)
