"""Worker processes that start with the parent's state, for a platform without fork.

try_units.py and gen_units.py of the public FE10 decompilation run their units in a process pool created
with the "fork" start method: every worker begins as a copy of the parent, with the caches it warmed up, the
tables it filled and, in gen_units.py, a function defined inside main(). Their code also keeps "the last
result" in module globals, so threads cannot replace the processes. Windows only has "spawn", where a worker
starts empty.

executor() gives the same starting point with spawn: the globals of the project's modules are pickled once in
the parent and loaded into each worker before it takes work. Only values are carried. Modules, classes and
module-level functions already exist in the worker, which imports the same files; a function defined inside
another one is carried as its code and the values it closes over. A value that cannot be pickled (a lock, an
open file) is left out and the worker keeps what its own import created.

As with fork, a change the parent makes after the pool is created does not reach the workers.
"""

import concurrent.futures
import importlib
import io
import marshal
import multiprocessing
import os
import pickle
import sys
import types
from typing import Any

TOOLS: str = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OWN_MODULES: frozenset[str] = frozenset({'forkpool', 'sitecustomize'})


def is_local_function(value: Any) -> bool:
    return isinstance(value, types.FunctionType) and ('<locals>' in value.__qualname__
                                                      or value.__name__ == '<lambda>')


def scopes(name: str) -> list[dict[str, Any]]:
    """The dictionaries that hold the globals of a module: the one its functions read first.

    For an imported module both are the same. A worker runs the main script through runpy, which hands
    multiprocessing a copy of the globals: the functions of the script keep reading the original, so that is
    the one to fill.
    """
    module: types.ModuleType = sys.modules.get(name) or importlib.import_module(name)
    found: list[dict[str, Any]] = []
    for value in list(vars(module).values()):
        if isinstance(value, types.FunctionType) and value.__module__ in (name, module.__name__, '__mp_main__'):
            if not any(value.__globals__ is known for known in found):
                found.append(value.__globals__)
    if not any(vars(module) is known for known in found):
        found.append(vars(module))
    return found


def empty_function(code: bytes, module: str, name: str, cells: int) -> types.FunctionType:
    closure: tuple[types.CellType, ...] = tuple(types.CellType() for _ in range(cells))
    return types.FunctionType(marshal.loads(code), scopes(module)[0], name, None, closure)


def fill_function(function: types.FunctionType, state: tuple[Any, Any, tuple[Any, ...]]) -> None:
    defaults, keyword_defaults, contents = state
    function.__defaults__ = defaults
    function.__kwdefaults__ = keyword_defaults
    for cell, value in zip(function.__closure__ or (), contents):
        cell.cell_contents = value


class StatePickler(pickle.Pickler):
    """pickle, plus functions defined inside functions and references to modules."""

    def reducer_override(self, value: Any) -> Any:
        if isinstance(value, types.ModuleType):
            return importlib.import_module, (value.__name__,)
        if is_local_function(value):
            cells: tuple[types.CellType, ...] = value.__closure__ or ()
            # The cells are filled after the function exists, so a function that refers to itself loads.
            return (empty_function, (marshal.dumps(value.__code__), value.__module__, value.__name__, len(cells)),
                    (value.__defaults__, value.__kwdefaults__, tuple(cell.cell_contents for cell in cells)),
                    None, None, fill_function)
        return NotImplemented


def dumps(value: Any) -> bytes:
    buffer: io.BytesIO = io.BytesIO()
    StatePickler(buffer, pickle.HIGHEST_PROTOCOL).dump(value)
    return buffer.getvalue()


def project_modules() -> dict[str, types.ModuleType]:
    found: dict[str, types.ModuleType] = {}
    for name, module in list(sys.modules.items()):
        path: str | None = getattr(module, '__file__', None)
        if name in OWN_MODULES or name == '__mp_main__' or not path:
            continue
        if os.path.abspath(path).lower().startswith(TOOLS.lower() + '/'):
            found[name] = module
    return found


def snapshot() -> tuple[bytes, list[str]]:
    """The picklable globals of the project's modules, in one pickle so that shared objects stay shared."""
    state: dict[str, dict[str, Any]] = {}
    skipped: list[str] = []
    for name, module in project_modules().items():
        values: dict[str, Any] = {}
        for key, value in vars(module).items():
            if key.startswith('__') or isinstance(value, (types.ModuleType, type)):
                continue
            if isinstance(value, (types.FunctionType, types.BuiltinFunctionType)) and not is_local_function(value):
                continue
            try:
                dumps(value)
            except Exception:  # noqa: BLE001 - anything pickle refuses stays out of the snapshot
                skipped.append(f'{name}.{key}')
                continue
            values[key] = value
        state[name] = values
    return dumps(state), skipped


def restore(blob: bytes) -> None:
    state: dict[str, dict[str, Any]] = pickle.loads(blob)
    for name, values in state.items():
        for scope in scopes(name):
            scope.update(values)


def executor(workers: int) -> concurrent.futures.ProcessPoolExecutor:
    blob, skipped = snapshot()
    print(f'forkpool: {workers} workers, state {len(blob) / 1e6:.1f} MB'
          + (f', not carried: {", ".join(sorted(skipped))}' if skipped else ''), flush=True)
    return concurrent.futures.ProcessPoolExecutor(min(workers, 61), mp_context=multiprocessing.get_context('spawn'),
                                                  initializer=restore, initargs=(blob,))
