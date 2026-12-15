from collections.abc import Iterable, Iterator
from errno import EISDIR, ENOTDIR
from pathlib import Path
from pkgutil import iter_modules, walk_packages
from stat import S_ISDIR, S_ISREG
from types import ModuleType
from typing import overload


def from_file(file: str | Path, /) -> Path:
    """Return the absolute path of an existing regular file."""
    path = Path(file).absolute()
    mode = path.stat().st_mode
    if S_ISDIR(mode):
        path_text = str(path)
        raise IsADirectoryError(EISDIR, "Expected a file", path_text)
    if not S_ISREG(mode):
        raise ValueError(f"Expected a regular file: {path}")
    return path


@overload
def from_path(path: str | Path, /, *, recursive: bool = True) -> list[Path]: ...


@overload
def from_path(path: ModuleType, /, *, recursive: bool = True) -> list[str]: ...


def from_path(
    path: str | Path | ModuleType, /, *, recursive: bool = True
) -> list[Path] | list[str]:
    """Return file paths from a directory or module names from a Python package."""
    if isinstance(path, ModuleType):
        search_path: Iterable[str] = getattr(path, "__path__", ())
        scan = walk_packages if recursive else iter_modules
        names = sorted(entry.name for entry in scan(search_path, f"{path.__name__}."))
        return [path.__name__, *names]

    entries = _entries(path, recursive=recursive)
    return sorted(entry for entry in entries if entry.is_file())


def find_named(*roots: str | Path, filename: str, recursive: bool = True) -> list[Path]:
    """Find a literal filename in root order, keeping the first path to each file."""
    if Path(filename).name != filename or filename in {"", ".."}:
        raise ValueError(f"Expected a filename: {filename!r}")

    files: list[Path] = []
    for root in roots:
        entries = _entries(root, recursive=recursive)
        ordered = sorted(
            (entry for entry in entries if entry.name == filename and entry.is_file())
        )
        files.extend(ordered)
    return merge_paths(*files)


def find_relative(*roots: str | Path, path: str | Path) -> list[Path]:
    """Find one relative file under each root, in root order."""
    relative = Path(path)
    if not relative.parts or relative.anchor or ".." in relative.parts:
        raise ValueError(f"Expected a relative file path: {path!r}")

    candidates = (_directory(root) / relative for root in roots)
    return merge_paths(*(file for file in candidates if file.is_file()))


def merge_paths(*paths: Path) -> list[Path]:
    """Combine paths in order, preserving the first spelling of each target."""
    matches: dict[Path, Path] = {}
    for path in paths:
        absolute = path.absolute()
        resolved = absolute.resolve()
        matches.setdefault(resolved, absolute)
    values = matches.values()
    return list(values)


def _entries(path: str | Path, *, recursive: bool) -> Iterator[Path]:
    root = _directory(path)
    return root.rglob("*") if recursive else root.iterdir()


def _directory(path: str | Path) -> Path:
    root = Path(path).absolute()
    if not S_ISDIR(root.stat().st_mode):
        root_text = str(root)
        raise NotADirectoryError(ENOTDIR, "Expected a directory", root_text)
    return root
