# CSV and TSV

Install `papilio-tools[delimited]` to read and write typed rows.

```python
from decimal import Decimal

from pydantic import BaseModel, Field

from papilio_tools.delimited import Delimited


class Order(BaseModel):
    code: str = Field(alias="Order ID")
    amount: Decimal


csv = Delimited(Order)
orders = csv.read("orders.csv")
csv.write("copy.csv", orders)
```

Use scalar model fields. The model's field names become file headers.
Use Pydantic's `Field(alias=...)` to specify another name. Invalid values raise
Pydantic's `ValidationError`. Reads return a list of models. The default encoding
is UTF-8. Set `encoding="utf-8-sig"` to work with files that include a UTF-8 BOM.

Use a tab delimiter for TSV. The same object offers async reads and writes
through aiocsv and AnyIO.

```python
tsv = Delimited(Order, delimiter="\t")
orders = await tsv.read_async("orders.tsv")
await tsv.write_async("copy.tsv", orders)
```

## Dishka

Install `papilio-tools[delimited-dishka]` and register `DelimitedProvider()`.
Declare `Delimited[Order]` in a service constructor. Dishka keeps one handler
per model at application scope.

```python
from dishka import make_container

from papilio_tools.delimited.dishka import DelimitedProvider

container = make_container(DelimitedProvider(delimiter="\t"))
try:
    orders = container.get(Delimited[Order]).read("orders.tsv")
finally:
    container.close()
```
