"""Compare the native Proc scripts generated at link time with the words of the user's DOL.

The check reads the C definitions emitted in dol_labels.c (native_dol_proc_scripts.emit) and, for each
script, derives every slot again from the DOL, its split relocations and symbols.txt, without using the
converter: a number must be the DOL word, a function must be the symbol at the relocated address, a
storage reference must land on the relocated address, and a script reference on the converted script
at that address. It does not run the loader: the bytes the storage receives are checked by the DOL
data loader itself (fe10_dol_load).
"""

import argparse
import json
from pathlib import Path
import re
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import _paths  # noqa: E402,F401
from native_dol_label_inventory import read_dol, read_symbols, split_evidence

ROOT = Path(__file__).resolve().parents[3]
TREE = ROOT / '.local/retarget/rd-rev1'
# GameController, the one GameController starts, the fade capture script and its neighbour.
DEFAULT_SCRIPTS = ('lbl_803832E0', 'lbl_803832A8', 'lbl_803829A0', 'lbl_803829D8')
DEFINITION = re.compile(r'^(static )?void \*(lbl_[0-9A-F]{8})\[(\d+)\] = \{\n(.*?)\n\};', re.S | re.M)
ROW = re.compile(r'^    (.+), /\* \+0x([0-9A-F]+) \*/$')
NUMBER = re.compile(r'\(void \*\)\(uintptr_t\)0x([0-9A-F]{8})u')
FUNCTION = re.compile(r'\(void \*\)(fn_[0-9A-F]{8}|[A-Za-z_]\w*)')
STORAGE = re.compile(r'\(void \*\)\((\w+) \+ (\d+)\)')
SCRIPT = re.compile(r'&(lbl_[0-9A-F]{8})\[(\d+)\]')
BACKING = re.compile(r'fe10_dol_\w+?_([0-9A-F]{8})')


def storage_address(name: str, symbols) -> int | None:
    if name in symbols:
        return symbols[name].address
    found = BACKING.fullmatch(name)
    return int(found.group(1), 16) if found else None


def check_script(name: str, count: int, body: str, dol: bytes, segments, symbols, relocations,
                 definitions: dict[str, int]) -> list[str]:
    symbol = symbols[name]
    problems: list[str] = []
    if symbol.size != count * 4:
        return [f'{count} slots for {symbol.size} bytes']
    segment = next(s for s in segments if not s.executable and s.contains(symbol.address, symbol.size))
    words = struct.unpack_from(f'>{count}I', dol, segment.offset + symbol.address - segment.address)
    rows = body.split('\n')
    if len(rows) != count:
        return [f'{len(rows)} rows for {count} slots']
    for index, (row, word) in enumerate(zip(rows, words)):
        site = symbol.address + index * 4
        found = ROW.fullmatch(row)
        if not found or int(found.group(2), 16) != index * 4:
            problems.append(f'+0x{index * 4:X}: unreadable row {row!r}')
            continue
        value, relocated = found.group(1), relocations.get(site)
        if (number := NUMBER.fullmatch(value)):
            # A command word may carry a split-tool relocation; the interpreter reads it as a number.
            if int(number.group(1), 16) != word:
                problems.append(f'+0x{index * 4:X}: number {number.group(1)} != DOL {word:08X}')
            continue
        if relocated is None or relocated != word:
            problems.append(f'+0x{index * 4:X}: {value} where the DOL has no relocation ({word:08X})')
            continue
        if (script := SCRIPT.fullmatch(value)):
            child, slot = script.group(1), int(script.group(2))
            if child not in definitions or symbols[child].address + slot * 4 != word:
                problems.append(f'+0x{index * 4:X}: {value} is not the converted script at {word:08X}')
        elif (storage := STORAGE.fullmatch(value)):
            address = storage_address(storage.group(1), symbols)
            if address is None or address + int(storage.group(2)) != word:
                problems.append(f'+0x{index * 4:X}: {value} does not land on {word:08X}')
        elif (function := FUNCTION.fullmatch(value)):
            target = symbols.get(function.group(1))
            if not target or target.kind != 'function' or target.address != word:
                problems.append(f'+0x{index * 4:X}: {value} is not the function at {word:08X}')
        else:
            problems.append(f'+0x{index * 4:X}: unknown slot {value!r}')
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--link-report', type=Path, required=True,
                        help='native-link report directory containing dol_labels.c')
    parser.add_argument('--report', type=Path, required=True, help='fresh output directory')
    parser.add_argument('--script', action='append', help='label to compare (default: the probe set)')
    parser.add_argument('--all', action='store_true', help='compare every generated script')
    args = parser.parse_args()
    if args.report.exists():
        parser.error(f'{args.report} already exists, use a fresh report directory')
    source = (args.link_report / 'dol_labels.c').read_text(encoding='utf-8')
    definitions = {found.group(2): (int(found.group(3)), found.group(4), bool(found.group(1)))
                   for found in DEFINITION.finditer(source)}
    wanted = sorted(definitions) if args.all else (args.script or list(DEFAULT_SCRIPTS))

    dol = (TREE / 'orig/RFEE01/sys/main.dol').read_bytes()
    segments, _ = read_dol(dol)
    symbols = read_symbols(TREE / 'config/RFEE01/symbols.txt')
    _, relocations, _ = split_evidence(TREE, dol, segments, symbols)
    counts = {name: count for name, (count, _, _) in definitions.items()}

    results = {}
    for name in wanted:
        if name not in definitions:
            results[name] = {'status': 'absent', 'problems': ['not generated']}
            continue
        count, body, private = definitions[name]
        problems = check_script(name, count, body, dol, segments, symbols, relocations, counts)
        kinds = {'numbers': len(NUMBER.findall(body)), 'scripts': len(SCRIPT.findall(body)),
                 'storages': len(STORAGE.findall(body))}
        kinds['functions'] = count - sum(kinds.values())
        results[name] = {'status': 'ok' if not problems else 'different', 'slots': count,
                         'exported': not private, **kinds, 'problems': problems[:20]}
    args.report.mkdir(parents=True)
    summary = {'link_report': str(args.link_report), 'generated_scripts': len(definitions),
               'checked': len(results), 'ok': sum(r['status'] == 'ok' for r in results.values()),
               'scripts': results}
    (args.report / 'proc-scripts.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    for name, result in results.items():
        print(f"{name}: {result['status']} " + ' '.join(f'{k}={v}' for k, v in result.items()
                                                      if k not in ('status', 'problems')))
        for problem in result['problems']:
            print('    ' + problem)
    print(f"{summary['ok']}/{summary['checked']} scripts match the DOL ({len(definitions)} generated)")
    return 0 if summary['ok'] == summary['checked'] else 1


if __name__ == '__main__':
    sys.exit(main())
