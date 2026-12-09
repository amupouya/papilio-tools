# Mapper

Prepare one conversion per use case with `mapper.to()`. Import the resulting
callable from any module that needs it. There is no global registry, runtime
setup, or dependency on an ORM or an application framework.

Mapper is not yet on PyPI. From the project checkout, install it with
`python -m pip install .`. No extra is needed for the example below.

Save as `users.py` and run `python users.py` outside the checkout:

```python
from dataclasses import dataclass

from papilio_tools import mapper, wings


@dataclass(frozen=True)
class User:
    id: int
    name: str


@dataclass(frozen=True)
class UserView:
    id: int
    name: str
    active: bool = True


to_view = mapper.to(UserView)
print(to_view({"id": 7, "name": "Ada", "active": False}))


def display_name(user: User) -> str:
    return user.name.strip().upper()


to_display = mapper.to(UserView, name=display_name)
users = [User(7, " Ada "), User(9, "Leo")]
print(wings.query(users).select(to_display).to_list())
```

```text
UserView(id=7, name='Ada', active=False)
[UserView(id=7, name='ADA', active=True), UserView(id=9, name='LEO', active=True)]
```

## Inputs and outputs

- A mapping supplies keys. Other objects supply attributes, including
  dataclasses, models, and records whose needed attributes have been loaded
  by an ORM. Mapper does not run queries or manage sessions. An ORM property
  or a custom selector can still perform I/O if the application allows it.
  For SQLAlchemy, `result.mappings()` is a native mapping input.
- A named class constructor or function supplies the output fields. Wrap
  positional-only destinations in a named factory. A `TypedDict` supplies
  named keys and produces an ordinary dictionary. Use explicit selectors
  for a plain `dict` destination, such as `mapper.to(dict, id=user_id)`.
- Pydantic 2.11+ models and msgspec `Struct` destinations use their native
  validation when installed by the application. Match fields by Python name
  in the mapper, even if the destination has a separate serialized name.
  You can also supply your own factory if you need custom validation options.

The result is typed from the destination. A typed selector such as
`display_name` also gives the returned converter a typed source. Use a selector
to access a scalar, combine fields, or call another converter on a child value.
For example, `mapper.to(Amount, value=Decimal)` converts a decimal string to a
named `Amount` constructor. Use Python's `map` or Wings `select` for lazy batches.

## Missing values and failures

Explicit selectors take precedence over same-name reads. A genuinely absent
optional field is omitted so the destination can apply its default. `None`,
`False`, and `0` are values, not omissions. Unknown selector names fail at
preparation unless the factory accepts arbitrary keyword arguments. Required
fields missing from a source raise `KeyError` or `AttributeError`. Errors from
selectors, properties, and native validation are not wrapped.

Mapper does not mutate or deep-copy the input, implicitly coerce values, or
traverse nested models. Reference values pass through unless your selector or
destination changes them. The destination is inspected once during preparation.
