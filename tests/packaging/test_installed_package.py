from subprocess import run
from sys import executable


def test_installed_base_package() -> None:
    script = """
from importlib.metadata import distribution
from importlib.resources import files
from sys import modules, stdlib_module_names

before = set(modules)
import papilio_tools

loaded = {name.split('.')[0] for name in set(modules) - before}
assert loaded <= stdlib_module_names | {'papilio_tools'}, sorted(loaded)
assert files('papilio_tools').joinpath('py.typed').is_file()
package = distribution('papilio-tools')
assert all('; extra ==' in requirement for requirement in package.requires or ())
assert package.metadata['License-Expression'] == 'MIT'
"""
    run([executable, "-I", "-c", script], check=True)
