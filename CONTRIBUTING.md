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

## Native components

The public Python code lives in `src/papilio_tools`. Each C library in
`native/` has its own headers, kernels and tests. Its sibling `-python`
project owns CPython buffers, module initialization and wheel packaging.
Run the C tests without installing Python development headers.

```sh
for component in numeric wings; do
    cmake -S "native/$component" -B "build/$component"
    cmake --build "build/$component"
    ctest --test-dir "build/$component" --output-on-failure
done
```

Standalone Numeric uses the portable dot and norm loops. Its Python build
supplies OpenBLAS for eligible contiguous inputs. Each companion source
distribution includes its own C library. To verify a rebuild from that
archive, run `python -m build native/wings-python` or
`python -m build native/numeric-python`.

Build the companion wheels locally on Linux x86-64 with cibuildwheel.

```sh
python -m pip install 'cibuildwheel>=4.3,<5'
python -m build --wheel --outdir wheelhouse
python -m cibuildwheel native/numeric-python --output-dir wheelhouse
python -m cibuildwheel native/wings-python --output-dir wheelhouse
python -m pip install --no-index --find-links=wheelhouse 'papilio-tools[numeric,wings]'
```

CI builds CPython stable-ABI wheels for Linux (glibc and musl), macOS, and
Windows, each on x86-64 and ARM64. Each wheel is audited and tested without
its build dependencies on the corresponding platform. Numeric bundles OpenBLAS
through auditwheel, delocate, or delvewheel, depending on the platform. Use
cibuildwheel for standalone Numeric wheels. A plain source build does not
perform that bundling step.

## Publishing

Configure GitHub Trusted Publishing for the three PyPI projects using the
same repository, workflow, and environment.

| PyPI project | Repository owner | Repository | Workflow | Environment |
| --- | --- | --- | --- | --- |
| `papilio-tools` | `amupouya` | `papilio-tools` | `ci.yml` | `pypi` |
| `papilio-tools-numeric` | `amupouya` | `papilio-tools` | `ci.yml` | `pypi` |
| `papilio-tools-wings` | `amupouya` | `papilio-tools` | `ci.yml` | `pypi` |

For a project not yet on PyPI, use a pending publisher in the maintainer's
PyPI account. [PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)

Push the release commit and verify CI on `main`. Create the matching
`vMAJOR.MINOR.PATCH` tag and verify its CI run. Then dispatch the same
workflow on that tag with publishing enabled.

```sh
gh workflow run ci.yml --ref v0.3.1 -f publish=true
```

The workflow publishes the tested companion wheels and the Wings source
distribution first, verifies the base wheel against both public dependencies,
and then publishes the base
distribution. It uses the same base files and notes for the GitHub release,
then attempts a Telegram announcement through Papilio Relay. An announcement
failure appears as a warning in the release workflow. The standalone
announcement workflow reports delivery failures as errors. Bump a companion
and its matching extra pin when that companion changes.
