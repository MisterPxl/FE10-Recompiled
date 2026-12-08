#!/usr/bin/env python3
"""Inspect a local disc, DOL or extracted Wii partition without modifying it."""

import argparse
import hashlib
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def fingerprint(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def inspect(source):
    if source.is_dir():
        candidates = [source / 'sys/main.dol', source / 'main.dol']
        dol = next((path for path in candidates if path.is_file()), None)
        if dol is None:
            raise ValueError('Extracted folder expected: sys/main.dol or main.dol not found.')
        objects = [dol, *sorted(source.rglob('*.rel'))]
        command = ['dol', 'info', str(dol)]
    elif source.is_file():
        objects = [source]
        command = ['dol', 'info', str(source)] if source.suffix.lower() == '.dol' else ['disc', 'info', str(source)]
    else:
        raise ValueError(f'Path not found: {source}')

    process = subprocess.run([str(ROOT / 'tools/dtk'), '--no-color', *command],
                             text=True, capture_output=True)
    if process.returncode:
        raise ValueError(process.stderr.strip() or process.stdout.strip() or 'decomp-toolkit failed.')
    lines = [f'Source: {source}', '', process.stdout.strip(), '', 'SHA-256:']
    for path in objects:
        lines.append(f'{fingerprint(path)}  {path}')
    lines.extend(['', 'Inspection only: no reconstruction or native run has been validated.'])
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='ISO/RVZ/WBFS, DOL or extracted partition folder')
    parser.add_argument('--output', type=Path, help='Optional local report (e.g. reports/inspection.txt)')
    args = parser.parse_args()
    try:
        report = inspect(args.source.expanduser().resolve())
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(report, encoding='utf-8')
        print(report, end='')
    except (ValueError, OSError) as error:
        print(f'Error: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
