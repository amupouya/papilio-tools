from pathlib import Path
from subprocess import run
from sys import executable

import pytest


def test_isolated_kills_the_worker_and_can_run_again(tmp_path: Path) -> None:
    pytest.importorskip("anyio")
    script = Path(__file__).with_name("_isolated_case.py")
    marker = tmp_path / "started"
    run([executable, "-I", script, marker], cwd=tmp_path, check=True, timeout=25)
