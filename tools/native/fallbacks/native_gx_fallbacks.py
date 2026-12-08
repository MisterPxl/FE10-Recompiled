"""Derive a fallback lot whose objects send GX FIFO writes to Aurora instead of the Wii write-gather pipe.

Some precompiled fallbacks store vertex data at 0xCC008000, the GX write-gather pipe of the console. On the
PC that address is unmapped. This tool copies a lot, rewrites the sources of the fallbacks that write
there, so that each store becomes the matching GXParam1 call of the Aurora bridge (native-port/aurora,
the same byte FIFO as the overlay of native_gx_overlay.py), recompiles them with their recorded command,
and checks that no object of the new lot still encodes the pipe address.

The rewrite only recognises the shapes the lot uses, and refuses anything else:
  #define NAME (*(volatile T *)0xCC008000)          then  NAME = value;
  union U { volatile T a; volatile T b; };  #define NAME (*(U *)0xCC008000)   then  NAME.a = value;
  volatile T *name = (volatile T *)0xCC008000;     then  *name = value;
  *(volatile T *)0xCC008000 = value;
"""

import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import _paths  # noqa: E402,F401
from _paths import MOVED_FILES, TOOLS, remap_moved_tool_paths  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
LLVM = ROOT / '.tools/llvm-mingw/llvm-mingw-20261117-ucrt-x86_64/bin'
PIPE = r'0[xX][cC][cC]008000'
CALLS = {'f32': 'GXParam1f32', 'float': 'GXParam1f32', 'u8': 'GXParam1u8', 'unsigned char': 'GXParam1u8',
         's16': 'GXParam1u16', 'u16': 'GXParam1u16', 'short': 'GXParam1u16', 'unsigned short': 'GXParam1u16'}
CASTS = {'GXParam1u16': 'unsigned short', 'GXParam1u8': 'unsigned char', 'GXParam1f32': 'float'}
TYPE = r'(f32|float|u8|unsigned char|s16|u16|short|unsigned short)'
MACRO = re.compile(rf'^#define (\w+) \(\*\(volatile {TYPE}\s*\*\){PIPE}\)[ \t]*\n', re.M)
UNION_MACRO = re.compile(rf'^#define (\w+) \(\*\((\w+)\s*\*\){PIPE}\)[ \t]*\n', re.M)
LOCAL = re.compile(rf'^[ \t]*volatile {TYPE}\s*\*\s*(\w+) = \(volatile {TYPE}\s*\*\){PIPE};[ \t]*\n', re.M)
DIRECT = re.compile(rf'\*\(volatile {TYPE}\s*\*\){PIPE} = ([^;]+);')
DECLARATIONS = '''/* GX FIFO writes of the Aurora bridge (native_gx_fallbacks.py). */
#ifdef __cplusplus
extern "C" {
#endif
void GXParam1f32(float);
void GXParam1u8(unsigned char);
void GXParam1u16(unsigned short);
#ifdef __cplusplus
}
#endif
'''


def code_only(source: str) -> str:
    return re.sub(r'/\*.*?\*/|//[^\n]*', '', source, flags=re.S)


def rewrite(source: str) -> tuple[str, int]:
    """Return the source with every pipe store replaced, and the number of stores."""
    aliases: dict[str, str] = {}
    for found in MACRO.finditer(source):
        aliases[re.escape(found.group(1)) + r'\b'] = CALLS[found.group(2)]
    for found in UNION_MACRO.finditer(source):
        union = re.search(rf'union {found.group(2)} \{{([^}}]*)\}};', source)
        if not union:
            raise ValueError(f'{found.group(1)}: union {found.group(2)} not found')
        for member in re.finditer(rf'volatile {TYPE} (\w+);', union.group(1)):
            aliases[re.escape(found.group(1)) + r'\.' + member.group(2) + r'\b'] = CALLS[member.group(1)]
    for found in LOCAL.finditer(source):
        if found.group(1) != found.group(3):
            raise ValueError(f'{found.group(2)}: pointer and cast types differ')
        aliases[r'\*' + re.escape(found.group(2)) + r'\b'] = CALLS[found.group(1)]
    source = MACRO.sub('', source)
    source = UNION_MACRO.sub('', source)
    source = LOCAL.sub('', source)
    stores = 0

    def direct(found: re.Match[str]) -> str:
        nonlocal stores
        stores += 1
        call = CALLS[found.group(1)]
        return f'{call}(({CASTS[call]})({found.group(2)}));'

    source = DIRECT.sub(direct, source)
    for alias, call in aliases.items():
        def store(found: re.Match[str], call: str = call) -> str:
            nonlocal stores
            stores += 1
            return f'{call}(({CASTS[call]})({found.group(1)}));'
        source = re.sub(rf'(?<![\w.]){alias}\s*=\s*([^;=][^;]*);', store, source)
        remaining = re.search(rf'(?<![\w.]){alias}', code_only(source))
        if remaining:
            raise ValueError(f'unhandled use of the pipe alias {alias!r}')
    if re.search(PIPE, code_only(source)):
        raise ValueError('a pipe address remains in a shape the rewrite does not know')
    return DECLARATIONS + source, stores


def pipe_immediates(obj: Path) -> int:
    text = subprocess.run([str(LLVM / 'llvm-objdump.exe'), '-d', '--no-show-raw-insn', str(obj)],
                          check=True, capture_output=True, text=True, encoding='utf-8').stdout
    return len(re.findall(r'0xcc008000\b|-0x33ff8000\b', text, re.I))


def copy_lot(old: Path, new: Path) -> None:
    """Copy a lot and point its manifest and command lists at the copy."""
    shutil.copytree(old, new)
    spellings = [(str(old).replace('\\', '\\\\'), str(new).replace('\\', '\\\\')),
                 (str(old), str(new)), (old.as_posix(), new.as_posix())]
    for filename, target in MOVED_FILES.items():
        legacy = TOOLS / filename
        spellings.extend([
            (str(legacy).replace('\\', '\\\\'), str(target).replace('\\', '\\\\')),
            (str(legacy), str(target)),
            (legacy.as_posix(), target.as_posix()),
        ])
    for name in ('manifest.json', 'compile_commands.json', 'summary.json', 'duplicate-exports.json'):
        path = new / name
        if path.exists():
            text = path.read_text(encoding='utf-8')
            for before, after in spellings:
                text = text.replace(before, after)
            path.write_text(text, encoding='utf-8')
    if str(old).replace('\\', '\\\\') in (new / 'manifest.json').read_text(encoding='utf-8'):
        raise SystemExit('the manifest still names the source lot')


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-lot', type=Path, required=True)
    parser.add_argument('--lot', type=Path, required=True, help='new lot directory (must not exist)')
    args = parser.parse_args()
    old, new = args.source_lot.resolve(), args.lot.resolve()
    if new.exists():
        parser.error(f'{new} already exists, use a fresh lot name')
    copy_lot(old, new)
    manifest = json.loads((new / 'manifest.json').read_text(encoding='utf-8'))
    report = []
    for entry in manifest:
        source = Path(entry['source'])
        text = source.read_text(encoding='utf-8')
        if not re.search(PIPE, code_only(text)):
            continue
        rewritten, stores = rewrite(text)
        source.write_text(rewritten, encoding='utf-8')
        log = Path(entry['log'])
        entry['command'] = remap_moved_tool_paths(entry['command'])
        result = subprocess.run(entry['command'], capture_output=True, text=True, encoding='utf-8')
        log.write_text(result.stdout + result.stderr, encoding='utf-8')
        obj = Path(entry['object'])
        immediates = pipe_immediates(obj) if result.returncode == 0 else -1
        entry['gx_pipe_stores'] = stores
        entry['gx_pipe_lot'] = old.name
        if result.returncode != 0 or immediates:
            entry['status'] = 'failed'
        report.append({'name': entry['name'], 'stores': stores, 'compile': result.returncode,
                       'pipe_immediates': immediates})
    (new / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    remaining = [str(path.relative_to(new)) for path in sorted((new / 'obj').glob('*.obj'))
                 if pipe_immediates(path)]
    summary = {'source_lot': old.name, 'lot': new.name, 'rewritten': report, 'objects_with_pipe_address': remaining}
    (new / 'gx-pipe.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    for row in report:
        print(f"{row['name']}: {row['stores']} stores, compile {row['compile']}, "
              f"pipe immediates {row['pipe_immediates']}")
    print(f'{len(report)} fallbacks rewritten, {len(remaining)} objects still encode 0xCC008000')
    return 0 if not remaining and all(r['compile'] == 0 for r in report) else 1


if __name__ == '__main__':
    sys.exit(main())
