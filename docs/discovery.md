# Discovery

Use `papilio_tools.discovery` to select files at application setup. The
selectors return absolute `Path` values and can be used with Python modules,
configuration files, or other resources.

```python
from papilio_tools import discovery

config = discovery.from_file("settings.toml")
resources = discovery.from_path("features", recursive=False)
db_files = discovery.find_named("features", "plugins", filename="db.py")
```

- `from_file(file)` selects one existing regular file.
- `from_path(path)` selects files under a directory. Pass a Python module or
  package to get dotted module names instead. Use `recursive=False` for
  immediate children.
- `find_named(*roots, filename=...)` matches the entire filename with exact
  case. Each root's matches are sorted. Across roots, the first path to a
  resolved file wins. Use `recursive=False` to search immediate children.

You can pass strings or `Path` objects. A missing input path raises
`FileNotFoundError`. A directory supplied to `from_file` raises
`IsADirectoryError`. A file supplied as a search root raises
`NotADirectoryError`. An existing root with no matches yields an empty list.

Selectors read the current filesystem each time. Run the selector again to
discover changes. File symlinks keep their selected path. Recursive searches
skip traversal through directory symlinks encountered under a root. The
selectors inspect the filesystem and leave file contents untouched.

## Find classes and objects

Load the module once at application startup, then select what you need
from its namespace.

```python
from papilio_tools import discovery

module = discovery.load_module("app.plugins")
names = discovery.from_path(module)
plugin_classes = discovery.classes(module, Plugin)
plugin_objects = discovery.objects(module, Plugin)
default_plugin = discovery.get(module, "default_plugin", kind=Plugin)
```

`load_module` is Python's `importlib.import_module`. A package passed to
`from_path` is enumerated with `pkgutil`. Recursive enumeration may import
subpackages. A plain module returns its own name.

`classes` finds public subclasses declared in the selected module. Pass
`include_imported=True` to include re-exported classes. `objects` finds
public instances of the supplied type. Both keep one result per object
identity and visit public names in alphabetical order. `get` selects a
declared name and optionally validates its type.

## Combine selections

Use `find_relative` when each feature root has a known layout. Missing
candidate files are skipped. The roots themselves must exist. Use
`merge_paths` to combine the results of several file selectors.

```python
models = discovery.find_relative(
    "features/billing", "features/accounts", path="domain/models.py"
)
db_files = discovery.find_named("plugins", filename="db.py")
files = discovery.merge_paths(*models, *db_files)
```

File selections preserve input order and keep the first spelling of each
resolved path. For Python imports, pass dotted names to `load_modules`.
It imports each name once in input order and propagates native import errors.

```python
plugins = discovery.load_module("app.plugins")
modules = discovery.load_modules("app.providers", *discovery.from_path(plugins))
```
