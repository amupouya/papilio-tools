# Excel

Install the Excel extra for typed workbook reads, exports, and templates.

```sh
python -m pip install 'papilio-tools[excel]'
```

Define a sheet once using a Pydantic model or dataclass. The same definition
reads the worksheet and supplies the titles and formats for an export.

```python
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel

from papilio_tools import excel


class Order(BaseModel):
    code: Annotated[str, excel.Col("Order ID")]
    paid: bool
    amount: Annotated[Decimal, excel.Col("Amount", number_format="0.00")]


orders_sheet = excel.Sheet("Orders", Order, header=3)
files = excel.Excel()
orders = files.read("orders.xlsx", sheet=orders_sheet)
files.write("report.xlsx", orders_sheet.data(orders))
```

On input, the title row is Excel row 3. Titles can appear in any order.
A field without `Col` uses its Python name as the title. A missing column can
use a model default. A present cell with an empty value is passed as `None`.
Rows with all mapped cells empty are skipped. A duplicate or invalid header,
a missing worksheet, or a missing required column raises `HeaderExc`.

For a large sheet, use the context-managed iterator. Exiting the block
closes the workbook even if processing stops early.

```python
with files.iter_read("orders.xlsx", sheet=orders_sheet) as orders:
    files.write("report.xlsx", orders_sheet.data(orders))
```

`read` and `iter_read` raise `RowExc` on invalid values. The exception's
`issues` include the sheet, Excel row, column when available, model field
path, and native validation message. Use `scan` to collect valid models and
row issues in separate lists.

Pass one bound dataset per sheet to `write`. A dataset bound to an iterator
is consumed once. Text stays text, including leading zeroes and strings
beginning with `=`. Use `excel.Formula("=SUM(A2:A8)", result=25)` to write a
formula and, optionally, its cached result. Reads use stored formula results.
Excel numbers have limited precision. Use text fields for exact identifiers.

## Templates

```python
class Invoice(BaseModel):
    reference: Annotated[str, excel.Cell("Summary", "B2")]
    total: Annotated[Decimal, excel.Cell("Summary", "E5")]


invoice_template = excel.Template(Invoice)
invoice = Invoice(reference="INV-42", total=Decimal("1250"))
files.fill("invoice.xlsx", "invoice-42.xlsx", invoice_template.data(invoice))
```

Fill targets the declared cells of an existing `.xlsx` template. The
workbook engine preserves supported formatting and formula expressions.
Saving a template can discard cached formula results and unsupported
objects such as shapes. Formula result calculation belongs to the
spreadsheet application.

Files can be paths or seekable binary streams. A path output is replaced
after a successful workbook save. A caller-owned output stream is written
from its start after workbook generation and remains open.

## Dishka

Install `papilio-tools[excel-dishka]` and register the provider at application
setup.

```python
from dishka import make_container

from papilio_tools.excel.dishka import ExcelProvider

container = make_container(ExcelProvider())
```

Declare `Excel` as a dependency in your service constructor. The provider
supplies one stateless instance at application scope. Workbook handles
belong to individual operations. From async code, run synchronous Excel
work with the [thread helpers](asyncio.md#threads).
