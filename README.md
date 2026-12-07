# Papilio Tools

Typed, framework-independent tools for Python libraries, workers, CLI programs,
and modular applications.

[فارسی](README.fa.md) · [Documentation](docs/README.md) · [Contributing](CONTRIBUTING.md) · [License](LICENSE)

## Development preview

The current version is `0.1.0.dev1`. It provides the typed package foundation
on Python 3.11 through 3.14. The base import uses only the standard library.

From the repository checkout, install the package in a virtual environment.

```sh
python -m pip install .
python -I -c 'from importlib.metadata import version; import papilio_tools; print(version("papilio-tools"))'
```

This prints `0.1.0.dev1`.

See [asyncio workers](docs/asyncio.md) for running synchronous functions in
thread and process pools from async code, and [Discovery](docs/discovery.md)
for selecting files across project roots. See [Settings](docs/settings.md)
for loading and validating application configuration.
