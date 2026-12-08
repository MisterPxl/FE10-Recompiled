"""Windows shim for the build tools of the public FE10 decompilation, which are written for Linux and macOS.

Python imports a module of this name at start-up when its folder is on PYTHONPATH. public_retarget.py copies
this file into the retargeted tree and the tools are launched with that PYTHONPATH and PYTHONUTF8=1.

The tools build paths with os.path and then treat them as text: they look for "/equiv/" in a path, turn "/"
into "__" to name an object, and compare a path with the one stored in a JSON file. Two changes make that
text the same as on the platforms the tools were written for:

  paths     os.path.join, relpath, normpath, abspath and realpath, and os.getcwd, answer with "/".
            Windows accepts "/" everywhere these tools pass a path.
  newlines  a file opened for writing in text mode keeps "\n", so the generated sources and tables are
            byte-identical to what the tools write on Linux.

ntpath itself is left alone: os.path becomes a copy of it whose five functions are wrapped, so the functions
of ntpath that call each other still see the separators they expect.
"""

import builtins
import io
import ntpath
import os
import sys
import types
from typing import Any, Callable

SLASH_FUNCTIONS: tuple[str, ...] = ('join', 'relpath', 'normpath', 'abspath', 'realpath')


def with_slashes(function: Callable[..., Any]) -> Callable[..., Any]:
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        result: Any = function(*args, **kwargs)
        return result.replace('\\', '/') if isinstance(result, str) else result
    wrapper.__name__ = function.__name__
    wrapper.__doc__ = function.__doc__
    return wrapper


def install() -> None:
    paths: types.ModuleType = types.ModuleType('ntpath_with_slashes', ntpath.__doc__)
    vars(paths).update({name: value for name, value in vars(ntpath).items() if not name.startswith('__')})
    for name in SLASH_FUNCTIONS:
        setattr(paths, name, with_slashes(getattr(ntpath, name)))
    os.path = paths
    sys.modules['os.path'] = paths
    os.getcwd = with_slashes(os.getcwd)

    original_open: Callable[..., Any] = builtins.open

    def open_keeping_newlines(file: Any, mode: str = 'r', buffering: int = -1, encoding: str | None = None,
                              errors: str | None = None, newline: str | None = None, closefd: bool = True,
                              opener: Callable[..., int] | None = None) -> Any:
        if newline is None and 'b' not in mode and any(flag in mode for flag in 'wax+'):
            newline = '\n'
        return original_open(file, mode, buffering, encoding, errors, newline, closefd, opener)

    builtins.open = open_keeping_newlines
    io.open = open_keeping_newlines


if os.name == 'nt':
    install()
