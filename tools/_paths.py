"""Puts every folder of tools/ that holds Python modules on sys.path, so that modules import each other by file name.

A script that imports other modules of tools/ starts with:

    sys.path.insert(0, str(Path(__file__).resolve().parents[N]))  # N: how many folders the script sits below tools/
    import _paths  # noqa: E402,F401
"""

from pathlib import Path
import sys

TOOLS: Path = Path(__file__).resolve().parent
MODULE_FOLDERS: tuple[str, ...] = ('native', 'native/overlays', 'native/dol', 'native/fallbacks',
                                   'native/inventories', 'native/checks', 'public_base', 'decomp')
MOVED_FILES: dict[str, Path] = {
    'native_port_prelude.h': TOOLS / 'native' / 'native_port_prelude.h',
    'native_fallback_intrinsics.h': TOOLS / 'native' / 'fallbacks' / 'native_fallback_intrinsics.h',
}

for folder in reversed(MODULE_FOLDERS):
    entry: str = str(TOOLS / folder)
    if entry not in sys.path:
        sys.path.insert(0, entry)


def remap_moved_tool_paths(arguments: list[str]) -> list[str]:
    """Update paths to headers moved under tools/ when replaying commands recorded in older fallback lots."""
    remapped: list[str] = []
    for argument in arguments:
        path = Path(argument)
        if path.name in MOVED_FILES and path.parent.name == 'tools' and not path.exists():
            remapped.append(str(MOVED_FILES[path.name]))
        else:
            remapped.append(argument)
    return remapped
