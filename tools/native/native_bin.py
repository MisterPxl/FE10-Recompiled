"""Single output directory for every executable the native tools build.

Windows Defender's controlled folder access blocks an unknown executable the first time it runs from a new path.
Every probe therefore builds into the same directory, `.local/bin/`, under a fixed file name, so that the executable
can be allowed once instead of after each run. Logs, objects and reports stay in their per-run report directory.
"""

from pathlib import Path

BIN_DIR: Path = Path(__file__).resolve().parents[2] / '.local' / 'bin'


def bin_path(name: str) -> Path:
    """Return the fixed path of an executable named `name`, creating the directory when needed."""
    BIN_DIR.mkdir(parents=True, exist_ok=True)
    return BIN_DIR / name
