"""Repository hygiene checks that run without any game files or local build trees.

Verifies:
- No forbidden game, save, database, or secret file extensions are tracked by git.
- No hard-coded local machine paths (Windows drive paths or Unix home paths) appear in tracked text files.
- Every tracked Python file under tools/ compiles without syntax errors.
- Every tracked JSON file parses cleanly.
"""

from __future__ import annotations

import json
import py_compile
import re
import subprocess
import sys
from pathlib import Path

ROOT: Path = Path(__file__).resolve().parents[1]

FORBIDDEN_EXTENSIONS: frozenset[str] = frozenset({
    '.iso', '.rvz', '.wbfs', '.gcm', '.dol', '.rel', '.elf', '.ciso',
    '.wad', '.tgc', '.nfs', '.gcz', '.sav', '.gci', '.pem', '.key',
    '.db', '.db-shm', '.db-wal', '.tpl', '.thp', '.brsar', '.brstm',
})

FORBIDDEN_PATH_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ('Windows drive path', re.compile(r'(?<![A-Za-z0-9_])[A-Za-z]:\\')),
    ('macOS user path', re.compile(r'(?<![A-Za-z0-9_])/Users/[A-Za-z0-9._-]+')),
    ('Linux home path', re.compile(r'(?<![A-Za-z0-9_])/home/[A-Za-z0-9._-]+')),
)

BINARY_EXTENSIONS: frozenset[str] = frozenset({
    '.ttf', '.otf', '.png', '.jpg', '.jpeg', '.ico', '.pdf', '.zip',
})


def tracked_files() -> list[Path]:
    raw: bytes = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT)
    return [ROOT / entry for entry in raw.decode('utf-8').split('\0') if entry]


def check_extensions(files: list[Path]) -> list[str]:
    errors: list[str] = []
    for path in files:
        suffix: str = path.suffix.lower()
        if suffix in FORBIDDEN_EXTENSIONS:
            errors.append(f'forbidden extension: {path.relative_to(ROOT).as_posix()}')
    return errors


def check_local_paths(files: list[Path]) -> list[str]:
    errors: list[str] = []
    for path in files:
        if not path.is_file() or path.suffix.lower() in BINARY_EXTENSIONS:
            continue
        try:
            text: str = path.read_text(encoding='utf-8')
        except UnicodeDecodeError:
            continue
        rel: str = path.relative_to(ROOT).as_posix()
        for lineno, line in enumerate(text.splitlines(), start=1):
            for label, pattern in FORBIDDEN_PATH_PATTERNS:
                if pattern.search(line):
                    errors.append(f'{rel}:{lineno}: {label}: {line.strip()[:120]}')
    return errors


def check_python_syntax(files: list[Path]) -> list[str]:
    errors: list[str] = []
    for path in files:
        if path.suffix.lower() != '.py' or not path.is_file():
            continue
        try:
            py_compile.compile(str(path), doraise=True)
        except py_compile.PyCompileError as exc:
            errors.append(f'python syntax error in {path.relative_to(ROOT).as_posix()}: {exc.msg}')
    return errors


def check_json_files(files: list[Path]) -> list[str]:
    errors: list[str] = []
    for path in files:
        if path.suffix.lower() != '.json' or not path.is_file():
            continue
        try:
            json.loads(path.read_text(encoding='utf-8'))
        except json.JSONDecodeError as exc:
            errors.append(f'invalid JSON in {path.relative_to(ROOT).as_posix()}: {exc}')
    return errors


def main() -> int:
    files: list[Path] = tracked_files()
    errors: list[str] = []
    errors.extend(check_extensions(files))
    errors.extend(check_local_paths(files))
    errors.extend(check_python_syntax(files))
    errors.extend(check_json_files(files))

    if errors:
        print(f'Hygiene check FAILED ({len(errors)} issue(s)):', file=sys.stderr)
        for error in errors:
            print(f'  - {error}', file=sys.stderr)
        return 1

    py_count: int = sum(1 for p in files if p.suffix.lower() == '.py')
    json_count: int = sum(1 for p in files if p.suffix.lower() == '.json')
    print(f'Hygiene check PASSED ({len(files)} tracked files, {py_count} Python, {json_count} JSON).')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
