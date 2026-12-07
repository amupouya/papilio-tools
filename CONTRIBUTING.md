# Contributing to Papilio Tools

Use Python 3.11 through 3.14 and pip 25.1 or later. Set up an isolated
contributor environment from the repository root.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade 'pip>=25.1'
python -m pip install --group dev -e '.[cache-dishka,cache-layered,cache-redis-json,delimited-dishka,excel-dishka,jsonl-dishka,locale-all,process,settings-dishka,settings-yaml]'
python -m ruff check .
python -m ruff format --check .
python -m pyright --pythonpath "$(command -v python)"
python -m pytest
```

Start a capability change with a caller example, the native behavior it uses,
and the outputs and failures to verify. Keep optional backends independently
installable and verify their resource behavior against disposable services.
Use local `redis-server` and `redis-cli` binaries for live Redis Cluster tests.

Build both distributions before delivery.

```sh
python -m build
python -m twine check --strict dist/*
```

CI builds the wheel from the source distribution and installs it outside the
checkout on Python 3.11, 3.12, 3.13, and 3.14. Update the version in the manifest,
both READMEs, and the changelog together when preparing an approved release.
