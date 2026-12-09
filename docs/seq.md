# Seq

Seq builds lazy pipelines over ordinary Python iterables. It's part of the
base Tools wheel and doesn't require the Numeric extra.

Install the base package:

```sh
python -m pip install 'papilio-tools>=0.2.0'
```

## Build a pipeline

Save as `batch.py` and run `python batch.py` from outside the checkout.

```python
from papilio_tools import seq

orders = [
    ("ord-01", True),
    ("ord-02", False),
    ("ord-03", True),
    ("ord-04", True),
]
ready = seq.iter(orders).filter(lambda order: order[1])
ids = ready.map(lambda order: order[0])
batches = ids.chunk(2)
for batch in batches:
    print(batch)
```

```text
('ord-01', 'ord-03')
('ord-04',)
```

The same pattern works with generators, files, or model objects. Your
code still owns opening and closing files or connections. Seq doesn't
inspect the element type or convert objects to another representation.

## Operations

| Use | Methods |
| --- | --- |
| Transform items | `map`, `flat_map`, `flatten`, `scan` |
| Filter or bound the stream | `filter`, `reject`, `compact`, `take`, `skip`, `take_while`, `skip_while` |
| Combine or index | `concat`, `zip`, `enumerate` |
| Batch or deduplicate | `chunk`, `windowed`, `unique` |
| Consume | `first`, `last`, `count`, `any`, `all`, `reduce`, `to_list`, `to_tuple` |

`compact()` drops only `None`. `flatten()` flattens one iterable level.
`scan(fn)` emits the first item, then each accumulated value. `reduce(fn,
initial)` returns one value, equal to `initial` on empty input.
`zip(strict=True)` raises if the input lengths differ.

`chunk(n)` keeps an incomplete last batch. `windowed(n)` keeps only complete
windows and advances by one element. Both return tuples and require a positive
size. `take(n)` and `skip(n)` accept nonnegative counts. `unique(key=...)`
keeps the first item for each hashable key and retains the distinct keys
it has seen. It does not sort.

`first(default=...)` and `last(default=...)` return the caller's default on
empty input, or `None` if no default was supplied. `first`, `any`, and `all`
can stop early. Operations such as `last` and `count` consume the entire
input, so bound an infinite stream with `take` first.

A list can be traversed again. A generator or another one-pass iterator
resumes from where it was left. Seq doesn't cache items to make a one-pass
source replayable.

## Use standalone helpers

`chunk`, `windowed`, and `unique` are also available directly under
`papilio_tools.seq`. `merge_sorted` uses Python's heap-based merge to combine
already sorted streams without reading all of them into memory first.
It keeps duplicates and prefers earlier inputs when keys tie. An input
must already be ordered in the requested direction.

```python
from papilio_tools import seq

merged = seq.merge_sorted([1, 4], [1, 2, 5])
assert list(merged) == [1, 1, 2, 4, 5]
```
