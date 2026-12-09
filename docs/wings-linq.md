# LINQ operator map

Wings covers the operator families of
[.NET 10 Enumerable](https://github.com/dotnet/runtime/blob/v10.0.0/src/libraries/System.Linq/ref/System.Linq.cs)
for in-memory Python values. It doesn't reproduce the .NET overload list,
its type system, or SQL providers. Python controls equality, errors,
numeric types and the lifetime of Python iterators.

| .NET Enumerable | Wings or Python expression |
| --- | --- |
| Aggregate, AggregateBy | `aggregate(seed, add)`, `reduce(add)` without a seed, `aggregate_by(key, seed, add)` for grouped state. Apply an optional result selector to the resulting value. |
| All, Any, Contains, SequenceEqual | `all`, `any`, `contains`, `sequence_equal`. |
| Append, Prepend, Concat | `append`, `prepend`, `concat`. |
| AsEnumerable | Use the query as an iterable or call `iter(query)` for a single traversal. |
| Average, Sum, Min, Max, MinBy, MaxBy | `average`, `sum`, `min`, `max`, `min_by`, `max_by`. Use `select` to reduce a projected value or `where` to exclude missing values explicitly. |
| Cast, OfType | `cast(type)` to check and reject incompatible values, `of_type(type)` to filter them. |
| Chunk, Skip, SkipLast, SkipWhile, Take, TakeLast, TakeWhile | `chunk`, `skip`, `skip_last`, `skip_while`, `take`, `take_last`, `take_while`. Use `skip(start).take(length)` for a range. |
| Count, CountBy, LongCount, TryGetNonEnumeratedCount | `count` returns an unbounded Python integer, `count_by` groups by key, and `try_count` returns a known size or `None` without enumeration. |
| DefaultIfEmpty | `default_if_empty(default)`. Optional defaults use `None` when omitted. |
| Distinct, DistinctBy, Union, UnionBy | `distinct` and `union`, with optional `key=` for key-based equality. |
| Except, ExceptBy, Intersect, IntersectBy | `except_` and `intersect` apply an optional selector to both input streams. `except_by` and `intersect_by` accept an already selected stream of right-side keys. |
| ElementAt, ElementAtOrDefault | `element_at`, `element_at_or_default`. Use `take_last` for end-relative access. |
| Empty, InfiniteSequence, Range, Repeat, Sequence | `wings.empty`, `infinite_sequence`, `range`, `repeat`, `sequence`. The finite `sequence` end is inclusive if reached exactly. |
| First, FirstOrDefault, Last, LastOrDefault, Single, SingleOrDefault | `first`, `first_or_default`, `last`, `last_or_default`, `single`, `single_or_default`. Apply a predicate with `where` first. |
| GroupBy, GroupJoin, Join, LeftJoin, RightJoin | `group_by`, `group_join` and `join` with `how="inner"`, `"left"` or `"right"`. A full outer join is also available. Apply `select` if a projection of the joined rows is needed. |
| Index | `index` yields positions and values. |
| Order, OrderBy, OrderByDescending, OrderDescending, ThenBy, ThenByDescending | `order_by` and `then_by` use a key selector or natural ordering where applicable. Set `descending=True` for descending order. |
| Reverse, Shuffle | `reverse`, `shuffle`. An optional `random.Random` instance makes shuffle reproducible. |
| Select, SelectMany, Where | `select`, `select_many`, `where`. Compose with `index` for position-aware callbacks. |
| ToArray, ToList, ToHashSet, ToDictionary, ToLookup | `to_list` for a mutable sequence, `to_tuple` for a fixed sequence, `to_set`, `to_dict`, `to_lookup`. |
| Zip | `zip` with two or three total inputs. Optional `strict=True` rejects unequal lengths. |

Keys can normalize comparison and equality explicitly. A custom Python key
type can define its own hashing and equality. Prepared native keys use the
same Python behavior for supported layouts and fall back when a layout
can't preserve it.

See the [Wings guide](wings.md) for a runnable model example and native
wheel installation.
