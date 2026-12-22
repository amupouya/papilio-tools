"""Bundle the same OpenBLAS binaries that were used by the build."""

import os
import subprocess
import sys
from importlib.metadata import distribution
from pathlib import Path


def main(wheel: Path, destination: Path) -> None:
    package = distribution("scipy-openblas32")
    library = package.locate_file("scipy_openblas32/lib")
    library_dir = str(library)
    env = os.environ.copy()
    if sys.platform == "win32":
        command = [
            "delvewheel",
            "repair",
            "--add-path",
            library_dir,
            "-w",
        ]
    elif sys.platform == "darwin":
        env["DYLD_LIBRARY_PATH"] = library_dir
        command = ["delocate-wheel", "-w"]
    else:
        env["LD_LIBRARY_PATH"] = library_dir
        command = ["auditwheel", "repair", "-w"]

    subprocess.run(
        [*command, str(destination), str(wheel)],
        check=True,
        env=env,
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
