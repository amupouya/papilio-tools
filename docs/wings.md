# Wings

Wings composes typed in-memory queries over ordinary Python values. Object
queries use the base package. They need no schema, record conversion,
database connection, or ORM integration.

Install the base package:

```sh
python -m pip install 'papilio-tools>=0.2.1'
```

## Query models

Save this as `orders.py` and run `python orders.py` from outside the checkout.

```python
from dataclasses import dataclass

from papilio_tools import wings


@dataclass(frozen=True)
class Order:
    id: int
    customer: str
    total: int


orders = [Order(1, "Ada", 510), Order(2, "Leo", 200), Order(3, "Ada", 700)]
large = wings.query(orders).where(lambda order: order.total >= 500)
ids = large.select(lambda order: order.id)
groups = large.group_by(lambda order: order.customer)
print(ids.to_list())
print([(group.key, len(group)) for group in groups])
```

```text
[1, 3]
[('Ada', 2)]
```

A selector can read a dataclass, a Pydantic instance, or ordinary attributes
on a loaded ORM instance. Wings does not generate SQL or load relationships.
If a caller reads a property with side effects, normal Python behavior applies.

Queries do not consume their inputs until iteration or a terminal method.
A list can replay a query; a generator cannot. Ordering buffers the input,
grouping buffers group members, and joins build a lookup on one side before
streaming matches. Keep those inputs bounded.

## Prepare keys once

Use `prepare` when you will query the same finite collection by the same
keys more than once. Pass the selectors when preparing, then reuse those
same function objects in the query. A selector may return one value or a
flat tuple of values.

Using the `orders` list above:

```python
def customer(order: Order) -> str:
    return order.customer


def total(order: Order) -> int:
    return order.total


ready = wings.prepare(orders, customer, total)
ranked = wings.query(ready).order_by(customer).then_by(total, descending=True)
print([order.id for order in ranked])
print(ranked.count_by(customer).to_list())
```

```text
[3, 1, 2]
[('Ada', 2), ('Leo', 1)]
```

Preparation consumes the source once and calls each registered selector
once per row. It keeps references to the original models and saves the
selector results. Rebuild the prepared collection to pick up changed keys.
If a selector returns a mutable object, keep that object unchanged while
reusing the preparation. Newly supplied callbacks still run as normal.

With the matching `wings` companion, compatible columns can run stable
sorting, grouping, grouped counts, keyed distinct and equijoins in C.
There is no implicit preparation for a model list. Signed and unsigned
64-bit integers, non-NaN floats, text and bytes can be packed independently
for each component of a key. Unsupported or mixed types use the saved
Python values. Sort keys containing `None` also keep Python ordering
semantics. A join can use C when both inputs have compatible prepared key
layouts; otherwise it uses the saved keys in Python.

A prepared query still returns the original model instances. Filtering, slicing or reordering a prepared input keeps its saved values.
Keyed intersection and difference preserve the left preparation; a union
can span two different prepared sources and returns an ordinary query. Projecting different result objects with `select` starts a new
stream, so prepare that new stream separately if needed.


## Pick an operation

| Use | Operations |
| --- | --- |
| Filter and project | `where`, `of_type`, `cast`, `select`, `select_many`, `index` |
| Slice and compose | `take`, `skip`, `take_while`, `skip_while`, `chunk`, `reverse`, `concat`, `zip`, `append`, `prepend`, `take_last`, `skip_last`, `shuffle`, `default_if_empty` |
| Order and group | `order_by`, `then_by`, `group_by`, `count_by`, `aggregate_by` |
| Join | `join` with `inner`, `left`, `right`, or `full`; `group_join` |
| Compare and combine sets | `distinct`, `union`, `intersect`, `except_`, `intersect_by`, `except_by`, `contains`, `sequence_equal` |
| Inspect or reduce | `any`, `all`, `count`, `try_count`, `first`, `last`, `single`, `element_at`, their default variants, `aggregate`, `reduce`, `sum`, `min`, `max`, `min_by`, `max_by`, `average` |
| Collect | `to_list`, `to_tuple`, `to_set`, `to_dict`, `to_lookup` |

Use `wings.range`, `repeat`, `sequence`, `infinite_sequence`, or `empty` to
start a query without an existing collection. See the [LINQ operator map](wings-linq.md)
for correspondences and Python-specific behavior.

Grouping and joins use hashable keys. Groups keep the first encounter order
and include nonadjacent records with the same key. Joins preserve duplicate
matches and don't match a `None` key. Outer joins use `None` for the unmatched
side. Inner and left joins start from the left order, right joins start from
the right order, and full joins append unmatched right values in right order.
`single()` raises unless exactly one result exists. `to_dict()` rejects
duplicate selected keys. Use `count_by(key)` or `aggregate_by(key, seed, add)`
when you only need one result per key. They don't keep a list of the items
in each group. `seed(key)` runs once for each new key.

## Use an integer buffer

For an existing numeric column, pass a `memoryview` explicitly. When the
companion is installed, an aligned, contiguous one-dimensional native
signed or unsigned 64-bit integer view can use C for identity sorting,
grouping, sums, set operations and equijoins. For binary operations,
both sides must be queries over compatible views. A supplied Python key or
predicate still runs in Python. Other views, ordinary models, and environments
without the companion use the base implementation.

The view borrows the input. Don't mutate the buffer while traversing a query.
Native integer sums fall back to Python if they overflow their native width.

```python
from array import array

from papilio_tools import wings

values = memoryview(array("q", [3, 1, 3, 2]))
query = wings.query(values)
print(query.distinct().order_by().to_list())
```

It prints `[1, 2, 3]`. Install the optional companion from a compatible wheel:

```sh
python -m pip install --only-binary=:all: 'papilio-tools[wings]>=0.2.1'
```

The optional companion has no OpenBLAS dependency. The base package needs
neither this companion nor a compiler.

The release matrix covers Linux and Alpine, macOS, and Windows on x86-64 and
ARM64. Binary installs target regular CPython 3.11 or newer. Check the
[release files](https://pypi.org/project/papilio-tools-wings/#files) for the
wheels available now. The companion can also build from source with CMake
and a C compiler.
