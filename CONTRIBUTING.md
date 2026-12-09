# Contributing to Papilio Tools

Use Python 3.11 through 3.14 and pip 25.1 or later. Set up an isolated
contributor environment from the repository root.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade 'pip>=25.1'
python -m pip install --group dev -e '.[process,settings-dishka,settings-yaml]'
python -m ruff check .
python -m ruff format --check .
python -m pyright --pythonpath "$(command -v python)"
python -m pytest
```

Start a capability change with a caller example, the native behavior it uses,
and the outputs and failures to verify. Keep optional backends independently
installable. Use temporary files and application-owned worker pools when
checking resource behavior.

Build both distributions before delivery.

```sh
python -m build
python -m twine check --strict dist/*
```

CI builds the wheel from the source distribution and installs it outside the
checkout on Python 3.11, 3.12, 3.13, and 3.14. Update the version in the manifest,
both READMEs, and the changelog together when preparing an approved release.

Use the [Numeric wheelhouse instructions](docs/numeric.md#install) to build
and test the optional native component. A Numeric release needs the
companion `papilio-tools-native` wheel published before the matching Tools
extra is published. The base release job does not upload the companion.

## Publishing

The release workflow uses the GitHub `pypi` environment and a PyPI Trusted
Publisher for `amupouya/papilio-tools`, workflow `ci.yml`. The first
publication uses a pending publisher in the maintainer's PyPI account.
[PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)

Push the release commit and verify CI on `main`. Create the matching
`vMAJOR.MINOR.PATCH` tag and verify its CI run. Then dispatch the same
workflow on that tag with publishing enabled.

```sh
gh workflow run ci.yml --ref v0.1.0 -f publish=true
```

The workflow checks the changelog notes in the source distribution, tests
the built wheel, and uploads the verified files to PyPI. It then uses
those same files and notes for the GitHub release.
