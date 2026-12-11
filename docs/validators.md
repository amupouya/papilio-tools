# Validators

Use the base `papilio-tools` package to check values you already have. No
extras, schema models, clients, or database sessions are needed.

## Check a value or a condition

```python
from papilio_tools.validators import ensure, not_empty, not_none, validate


class InvalidPort(ValueError):
    pass


configured_port: int | None = 8080
port = not_none(configured_port, error="A port is required")
port = validate(
    port,
    lambda value: 1024 <= value <= 65535,
    error=lambda: InvalidPort(f"Port {port} is not allowed"),
)
changes = not_empty({"active": False}, error="No changes supplied")
start, end = 1, 5
ensure(start < end, error="Start must precede end")
```

The value checks return the original object without coercion. `not_none`
narrows an optional type and accepts falsey values such as `0` and `False`.
`ensure` returns `None` on success.

For scalar checks, pass a message for `ValueError`, an exception instance, or
a zero-argument factory returning an exception. Use a factory to create a
fresh domain error only on failure. Without `error`, the default is a
`ValueError` that does not include the input. `validate` calls its synchronous
predicate once and propagates any exception it raises.

| Check | What passes |
| --- | --- |
| `not_none(value)` | Anything other than `None`. |
| `not_empty(value)` | A sized value with a positive length, such as a list, string, or mapping. An unsized iterator is not consumed or accepted. |
| `not_blank(text)` | Text with a non-whitespace character. Leading and trailing whitespace is preserved. |
| `in_range(value, minimum, maximum)` | A comparable value between both bounds, inclusive, using Python's native ordering. |
| `one_of(value, choices)` | A value accepted by native container membership. Mappings test their keys. |
| `matches(text, pattern)` | A full-string match for a regex string or a compiled text pattern. |
| `validate(value, predicate)` | A value that passes a synchronous predicate returning `bool`. |
| `ensure(condition)` | A true condition, including a comparison across multiple values. |

Incorrect argument types, malformed regex patterns, and exceptions raised by
user code are not translated into configured validation errors.

For a file import that should stop at the first invalid record, capture its
position in the error factory. This example checks already-parsed CSV rows.

```python
from papilio_tools.validators import validate

records = [("editor", 10), ("viewer", 5)]
accepted = [
    validate(
        record,
        lambda value: value[1] > 0,
        error=lambda: ValueError(f"CSV line {line}: quantity must be positive"),
    )
    for line, record in enumerate(records, start=2)
]
```

## Collect validation errors for every row

Use `validate_each` to check a finite batch once and keep going after a row
fails its rule. A factory can use the zero-based index and the original row
to build a domain exception or a structured error. Here the index is
adjusted to the CSV line number to account for the header.

```python
from papilio_tools.validators import validate_each

records = [("editor", 10), ("viewer", -1), ("admin", 3), ("other", 0)]
result = validate_each(
    records,
    lambda row: row[1] > 0,
    error=lambda index, row: {"line": index + 2, "quantity": row[1]},
)

assert result.items == (("editor", 10), ("admin", 3))
assert result.errors == ({"line": 3, "quantity": -1}, {"line": 5, "quantity": 0})
```

`validate_each` and `match_batch` both return a typed `BatchResult` with
separate tuples for accepted items and errors, each in input order.
`validate_each` checks repeated rows at every position and accepts unhashable
rows. It creates errors only when the predicate returns false. Without a
factory, each rejection yields a `ValueError` that identifies the index and
does not include input data. Empty input and all-invalid batches are normal
results. Exceptions raised by the predicate or factory still propagate.

## Match a batch with custom errors

Fetch rows however your application needs, then match them in memory. An
error factory receives the zero-based request index and the missing key. It
can return an exception or an application-specific error payload.

```python
from dataclasses import dataclass

from papilio_tools.validators import match_batch


@dataclass(frozen=True)
class Role:
    slug: str


@dataclass(frozen=True)
class MissingRole:
    loc: tuple[str, int]
    key: str


result = match_batch(
    ["editor", "unknown", "viewer", "editor"],
    [Role("viewer"), Role("editor")],
    key=lambda role: role.slug,
    error=lambda index, slug: MissingRole(("roles", index), slug),
)

assert result.items == (Role("editor"), Role("viewer"))
assert result.errors == (MissingRole(("roles", 1), "unknown"),)
```

- Keys must be hashable. Pass finite iterables. Rows are indexed once,
  and the last row wins when more than one has the same key.
- Items and errors are separate tuples, each in request order. By default a
  repeated request key counts only at its first position. Use
  `deduplicate=False` to keep matches and errors for every request position.
- Without an error factory, each miss produces a `ValueError` that identifies
  the index. Misses are collected even if nothing matches. The application
  decides whether to accept a partial result or raise.
- Exceptions raised by the row key selector or error factory propagate.

Keys can be tuples such as `(tenant, slug)` when the slug alone is not unique.
Pass the same key shape in the request and in the selector.

When migrating from Papilio's original `Checks` and `IDChecks`, replace
empty-input and missing-object methods with `not_empty` and `not_none`.
Use `match_batch` in place of the batch methods and derive any needed row IDs
from `result.items`.
