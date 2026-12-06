from pathlib import Path
from tomllib import load

ROOT = Path(__file__).resolve().parents[2]


def test_version_is_current_in_public_documents() -> None:
    with (ROOT / "pyproject.toml").open("rb") as stream:
        version: str = load(stream)["project"]["version"]

    for name in ("README.md", "README.fa.md", "CHANGELOG.md"):
        assert version in (ROOT / name).read_text(encoding="utf-8"), name
