from typing import get_args

from papilio_tools.search import SortDirection


def test_sort_directions() -> None:
    assert get_args(SortDirection) == ("asc", "desc")
