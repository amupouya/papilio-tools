from subprocess import run
from sys import executable


def test_installed_base_package() -> None:
    script = """
from importlib.metadata import distribution
from importlib.resources import files
from sys import modules, stdlib_module_names

before = set(modules)
from papilio_tools import discovery, mapper, seq, validators, wings
from papilio_tools.asyncio import process, thread

assert callable(thread.run)
assert callable(process.run)
assert callable(discovery.find_named)
assert callable(discovery.load_module)
assert callable(discovery.classes)
assert seq.iter(range(5)).chunk(2).to_list() == [(0, 1), (2, 3), (4,)]
assert wings.query([3, 1, 3]).distinct().order_by().to_list() == [1, 3]
assert mapper.to(dict, id=lambda row: row['id'])({'id': 5}) == {'id': 5}
assert validators.validate(4, lambda value: value % 2 == 0) == 4
checked = validators.validate_each([0, -1], lambda value: value >= 0)
assert checked.items == (0,)
assert len(checked.errors) == 1 and isinstance(checked.errors[0], ValueError)
matched = validators.match_batch([2, 1], [1], key=lambda value: value)
assert matched.items == (1,)
assert len(matched.errors) == 1 and isinstance(matched.errors[0], ValueError)
loaded = {name.split('.')[0] for name in set(modules) - before}
# multiprocessing registers an alias for the interpreter's main module.
assert loaded <= stdlib_module_names | {'papilio_tools', '__mp_main__'}, sorted(loaded)
from asyncio import run as run_async
from importlib.util import find_spec

if find_spec('anyio') is None:
    try:
        run_async(process.isolated(int, '1'))
    except ModuleNotFoundError as error:
        assert 'papilio-tools[process]' in str(error)
    else:
        raise AssertionError('The extra should be required for isolated workers')
assert files('papilio_tools').joinpath('py.typed').is_file()
for moved in ('cache', 'locale', 'excel', 'delimited', 'jsonl'):
    assert find_spec(f'papilio_tools.{moved}') is None
package = distribution('papilio-tools')
assert all('; extra ==' in requirement for requirement in package.requires or ())
assert set(package.metadata.get_all('Provides-Extra', ())) == {
    'numeric', 'process', 'settings', 'settings-dishka', 'settings-yaml', 'wings',
}
assert package.metadata['License-Expression'] == 'MIT'
"""
    run([executable, "-I", "-c", script], check=True)
