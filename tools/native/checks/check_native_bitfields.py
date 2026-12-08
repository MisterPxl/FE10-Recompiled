"""Compare bit-field allocation between the console compiler and the port's clang target, without running anything.

The same C file of probe structures is compiled by CodeWarrior (the game's mwcceppc GC/3.0a5.2 with the flags of
the game units, required) and by clang for the port's x86_64-w64-windows-gnu target
with its default flags and with -mms-bitfields / -mno-ms-bitfields forced. Each probe structure is stored as an
initialised array: one element per field with that field set to all ones and the others zero, then a sample with
known values. The script reads the bytes back from each object (.data section and symbol offsets) and reports, for
each structure, its size, the memory mask of each field and the sample word as each target reads it. It also checks
whether "reversed declaration on the host + byte swap of each storage unit" reproduces the console bytes.

Nothing is linked or executed; only objects and reports under --report are written.
"""

import argparse
from dataclasses import dataclass, field
import json
from pathlib import Path
import shutil
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import _paths  # noqa: E402,F401

ROOT: Path = Path(__file__).resolve().parents[3]
CLANG_DIR: Path = ROOT / '.tools/llvm-mingw/llvm-mingw-20261117-ucrt-x86_64/bin'
MWCC: Path = ROOT / '.tools/decomp-toolchains/mwcc/GC/3.0a5.2/mwcceppc.exe'
# tools/check_func.py of the public base: the flags every game function was matched with (include paths dropped).
MWCC_FLAGS: list[str] = [
    '-nodefaults', '-proc', 'gekko', '-align', 'powerpc', '-enum', 'int', '-fp', 'hardware',
    '-Cpp_exceptions', 'off', '-O4,p', '-inline', 'auto', '-pragma', 'cats off', '-pragma', 'warn_notinlined off',
    '-maxerrors', '1', '-nosyspath', '-RTTI', 'off', '-fp_contract', 'on', '-str', 'reuse', '-multibyte',
    '-sdata', '0', '-sdata2', '0',
]
# The flags of native_compile_public.py that can matter to record layout (no prelude: the probe is self-contained).
PORT_FLAGS: list[str] = ['-nostdinc', '-fno-builtin', '-DTARGET_PC=1', '--std=c99']


@dataclass
class Field:
    name: str  # empty for an unnamed padding field
    type: str
    width: int | None  # None for an ordinary member
    sample: int = 0

    def declaration(self) -> str:
        return f'{self.type} {self.name}' + (f' : {self.width}' if self.width is not None else '') + ';'

    def all_ones(self) -> int:
        if self.width is None:
            return {'unsigned char': 0xFF, 'unsigned short': 0xFFFF}.get(self.type, 0xFFFFFFFF)
        return -1 if self.type in ('int', 'signed int', 'short', 'signed char') else (1 << self.width) - 1


@dataclass
class Case:
    name: str
    note: str
    fields: list[Field]
    reversed_fields: list[Field] | None = None
    unit: int = 4  # storage-unit size used by the byte-swap check
    named: list[Field] = field(init=False)

    def __post_init__(self) -> None:
        self.named = [f for f in self.fields if f.name]


def F(name: str, type_: str, width: int | None, sample: int = 0) -> Field:
    return Field(name, type_, width, sample)


U32, U16, U8, U64 = 'unsigned int', 'unsigned short', 'unsigned char', 'unsigned long long'
CASES: list[Case] = [
    Case('W32', 'full 32-bit word', [F('a', U32, 1, 1), F('b', U32, 3, 5), F('c', U32, 28, 0xABCDEF)],
         [F('c', U32, 28), F('b', U32, 3), F('a', U32, 1)]),
    Case('P32', 'partial 32-bit word (3 bits)', [F('a', U32, 1, 1), F('b', U32, 2, 2)],
         [F('', U32, 29), F('b', U32, 2), F('a', U32, 1)]),
    Case('H16', 'halfword', [F('a', U16, 4, 3), F('b', U16, 4, 0xA), F('c', U16, 8, 0x5C)],
         [F('c', U16, 8), F('b', U16, 4), F('a', U16, 4)], unit=2),
    Case('B8', 'byte', [F('a', U8, 1, 1), F('b', U8, 1, 0), F('c', U8, 6, 0x2A)],
         [F('c', U8, 6), F('b', U8, 1), F('a', U8, 1)], unit=1),
    Case('MIX', 'different field types (u8 then u32)', [F('a', U8, 4, 0xA), F('b', U32, 4, 0x5)]),
    Case('LEAD', 'ordinary u8 member then u32 fields', [F('x', U8, None, 0x11), F('a', U32, 4, 0xA),
                                                          F('b', U32, 4, 0x5)]),
    Case('STR', 'field that no longer fits in the word (20 + 20)', [F('a', U32, 20, 0x12345), F('b', U32, 20, 0x6789A)],
         [F('', U32, 12), F('a', U32, 20), F('', U32, 12), F('b', U32, 20)]),
    Case('ZERO', 'zero-width field', [F('a', U32, 3, 5), F('', U32, 0), F('b', U32, 3, 6)],
         [F('', U32, 29), F('a', U32, 3), F('', U32, 29), F('b', U32, 3)]),
    Case('SGN', 'signed fields', [F('a', 'int', 3, -1), F('b', 'int', 5, -3)],
         [F('', U32, 24), F('b', 'int', 5), F('a', 'int', 3)]),
    # 64-bit bit-fields are left out: mwcceppc GC/3.0a5.2 rejects them (error 10138, illegal bitfield type).
]


def struct_text(name: str, fields: list[Field]) -> str:
    return f'struct {name} {{ ' + ' '.join(f.declaration() for f in fields) + ' };\n'


def initialiser(fields: list[Field], values: dict[str, int]) -> str:
    named = [f for f in fields if f.name]
    return '{ ' + ', '.join(str(values.get(f.name, 0)) + ('ULL' if f.type == U64 else '') for f in named) + ' }'


def probe_source() -> str:
    """One array per structure (and per reversed structure): a row per field set to all ones, then the sample."""
    out: list[str] = ['/* Generated by tools/native/checks/check_native_bitfields.py. */\n']
    for case in CASES:
        variants: list[tuple[str, list[Field]]] = [(case.name, case.fields)]
        if case.reversed_fields is not None:
            variants.append((case.name + '_rev', case.reversed_fields))
        for name, fields in variants:
            out.append(struct_text(name, fields))
            rows: list[str] = [initialiser(fields, {f.name: f.all_ones()}) for f in case.named]
            rows.append(initialiser(fields, {f.name: f.sample for f in case.named}))
            out.append(f'struct {name} probe_{name}[{len(rows)}] = {{ ' + ', '.join(rows) + ' };\n')
            out.append(f'unsigned int size_{name} = sizeof(struct {name});\n')
    return ''.join(out)


@dataclass
class Compiler:
    name: str
    endian: str  # 'little' or 'big'
    command: list[str]  # without source and output


def compilers(report: Path) -> list[Compiler]:
    clang: str = str(CLANG_DIR / 'clang.exe')
    result: list[Compiler] = []
    if MWCC.is_file():
        result.append(Compiler('mwcc-GC3.0a5.2', 'big', [str(MWCC), *MWCC_FLAGS, '-c']))
    # LLVM-MinGW has no PowerPC back end, so clang cannot stand in for CodeWarrior here.
    result += [
        Compiler('clang-x64-port', 'little', [clang, '--target=x86_64-w64-windows-gnu', *PORT_FLAGS, '-c']),
        Compiler('clang-x64-ms-bitfields', 'little',
                 [clang, '--target=x86_64-w64-windows-gnu', *PORT_FLAGS, '-mms-bitfields', '-c']),
        Compiler('clang-x64-no-ms-bitfields', 'little',
                 [clang, '--target=x86_64-w64-windows-gnu', *PORT_FLAGS, '-mno-ms-bitfields', '-c']),
    ]
    return result


def compile_probe(compiler: Compiler, source: Path, out: Path) -> tuple[dict[str, bytes], str]:
    """Compile, then return the bytes of every probe_/size_ symbol."""
    obj: Path = out / f'{compiler.name}.o'
    command: list[str] = [*compiler.command, str(source), '-o', str(obj)]
    process = subprocess.run(command, capture_output=True, text=True, errors='replace', cwd=out)
    log: str = ' '.join(command) + '\n' + process.stdout + process.stderr
    if process.returncode != 0:
        raise RuntimeError(f'{compiler.name} failed:\n{log}')
    data_path: Path = out / f'{compiler.name}.data.bin'
    subprocess.run([str(CLANG_DIR / 'llvm-objcopy.exe'), f'--dump-section=.data={data_path}', str(obj),
                    str(out / f'{compiler.name}.tmp.o')], check=True)
    data: bytes = data_path.read_bytes()
    nm = subprocess.run([str(CLANG_DIR / 'llvm-nm.exe'), '--defined-only', '--format=posix', '-n', str(obj)],
                        capture_output=True, text=True, check=True).stdout.splitlines()
    symbols: list[tuple[str, int]] = []
    for line in nm:
        parts: list[str] = line.split()
        if len(parts) >= 3 and parts[0].startswith(('probe_', 'size_')) and parts[1] in ('D', 'd'):
            symbols.append((parts[0], int(parts[2], 16)))
    symbols.sort(key=lambda s: s[1])
    result: dict[str, bytes] = {}
    for index, (name, offset) in enumerate(symbols):
        end: int = symbols[index + 1][1] if index + 1 < len(symbols) else len(data)
        result[name] = data[offset:end]
    return result, log


def analyse(compiler: Compiler, symbols: dict[str, bytes]) -> dict[str, object]:
    cases: dict[str, object] = {}
    for case in CASES:
        for name in [case.name] + ([case.name + '_rev'] if case.reversed_fields is not None else []):
            size: int = int.from_bytes(symbols[f'size_{name}'][:4], compiler.endian)
            blob: bytes = symbols[f'probe_{name}']
            rows: list[bytes] = [blob[i * size:(i + 1) * size] for i in range(len(case.named) + 1)]
            masks: dict[str, str] = {f.name: rows[i].hex(' ') for i, f in enumerate(case.named)}
            sample: bytes = rows[-1]
            first_word: int = int.from_bytes(sample[:min(4, size)], compiler.endian)
            cases[name] = {'size': size, 'masks': masks, 'sample_bytes': sample.hex(' '),
                           'sample_first_word': f'0x{first_word:0{2 * min(4, size)}X}'}
    return cases


def swap_units(data: str, unit: int) -> str:
    raw: bytes = bytes.fromhex(data)
    return b''.join(raw[i:i + unit][::-1] for i in range(0, len(raw), unit)).hex(' ')


# ---------------------------------------------------------------- the rewritten structures of the overlay
#
# tools/native/overlays/native_bitfield_overlay.py rewrites the declaration of every run of bit-fields.  This check takes the
# structures it rewrote (the tree and a fallback lot, read before the rewrite) and compiles each one twice from the
# same description: the original declaration with CodeWarrior and the rewritten one with the port's clang.  Every
# field is set to all ones in turn, and a last sample sets all of them; the check then requires, for each object,
#   * the same sizeof on both compilers, and
#   * the bytes of the port equal to the bytes of the console with each storage unit byte-swapped, which is the same
#     as the numeric value of every unit being identical (a console unit is read big-endian, a port unit little-endian).
# The ordinary members of a record are replaced by zeroed arrays of the same size and alignment, so a wrong unit
# offset, a shared unit or a different size shows as a difference.  Records whose layout the overlay refuses are not
# rewritten and not probed; the records with a member of unknown size cannot be built and are counted apart.

# Shapes that the game does not (yet) contain, run through the same overlay and the same compile-and-compare, so
# that every branch of the rewrite has a compiled check: unions, signed fields, zero width, several units, an
# ordinary member before and after, a change of type after a full unit, nested records, typedef'd types.  The last
# two records must be refused (a field that shares a unit with the previous one or with the next member).
SYNTHETIC_SOURCE: str = '''
union SynU { u32 a : 3; u32 w; u8 c : 5; };
struct SynSigned { s32 a : 3; s32 b : 5; s32 c : 8; };
struct SynSigned16 { s16 a : 3; s16 b : 5; s16 c : 8; s16 d : 1; };
struct SynZero { u32 a : 3; u32 : 0; u32 b : 3; };
struct SynMulti { u8 a : 5; u8 b : 5; u8 c : 3; };
struct SynStraddle { u32 a : 20; u32 b : 20; };
struct SynLead { u32 x; u16 a : 4; u16 b : 12; u8 y; };
struct SynTrail { u8 a : 3; u32 y; };
struct SynTrail2 { u16 a : 3; u32 y; u8 z; };
struct SynTypes { u8 a : 8; u8 b : 8; u16 c : 16; u32 d : 7; };
struct SynFull { u32 a : 32; u8 b : 3; };
typedef struct SynQ { f32 v[3]; u32 f : 3; u32 g : 29; } SynQ;
struct SynOuter { u32 pre; union { u32 w; struct { u32 lo : 4; u32 hi : 28; } b; } u; SynQ q; u16 tail : 9; };
struct SynMixSame { u32 a : 4; s32 b : 4; unsigned int c : 8; };
struct SynRefusedMix { u8 a : 4; u32 b : 4; };
struct SynRefusedShare { u32 a : 4; u8 x; };
'''
SYNTHETIC_REFUSED: frozenset[str] = frozenset({'SynRefusedMix', 'SynRefusedShare'})

OVERLAY_TYPEDEFS: dict[str, str] = {
    'u8': 'unsigned char', 's8': 'signed char', 'u16': 'unsigned short', 's16': 'short', 'u32': 'unsigned int',
    's32': 'int', 'vu8': 'unsigned char', 'vu16': 'unsigned short', 'vu32': 'unsigned int', 'vs32': 'int',
    'vs16': 'short', 'vs8': 'signed char', 'uint8_t': 'unsigned char', 'uint16_t': 'unsigned short',
    'uint32_t': 'unsigned int', 'int8_t': 'signed char', 'int16_t': 'short', 'int32_t': 'int',
    'BOOL': 'int', 'bool': 'unsigned char',
}
C_KEYWORDS: frozenset[str] = frozenset({'unsigned', 'signed', 'int', 'char', 'short', 'long'})
PLAIN_ELEMENT: dict[int, str] = {1: 'unsigned char', 2: 'unsigned short', 4: 'unsigned int', 8: 'unsigned long long'}


NEGATIVE_CONTROL: bool = False  # --negative-control: the port gets the original declaration, so the check must fail


def is_signed(type_text: str) -> bool:
    tokens: list[str] = type_text.split()
    if 'unsigned' in tokens:
        return False
    if 'signed' in tokens:
        return True
    if len(tokens) == 1 and tokens[0] in OVERLAY_TYPEDEFS:
        return not OVERLAY_TYPEDEFS[tokens[0]].startswith('unsigned')
    return any(t in ('int', 'short', 'long') for t in tokens)


def field_ones(field: object) -> int:
    width: int = field.width  # type: ignore[attr-defined]
    return -1 if is_signed(field.type_text) else (1 << width) - 1  # type: ignore[attr-defined]


def field_sample(field: object, index: int) -> int:
    width: int = field.width  # type: ignore[attr-defined]
    pattern: int = (0xB6DB6DB5 >> (index % 7)) ^ (0x3C5A * (index + 1))
    if is_signed(field.type_text):  # type: ignore[attr-defined]
        return 0 if width == 1 and index % 2 == 0 else (-1 if width == 1 else (pattern & ((1 << (width - 1)) - 1)) or 1)
    return (pattern & ((1 << width) - 1)) or 1


@dataclass
class OverlayProbe:
    ident: str
    labels: list[str]  # where the record was found (first ones)
    record: object  # RecordInfo
    console_body: str = ''
    port_body: str = ''
    console_rows: list[str] = field(default_factory=list)
    port_rows: list[str] = field(default_factory=list)
    units: list[tuple[int, int]] = field(default_factory=list)  # (offset, size) of each unit
    category: dict[str, object] = field(default_factory=dict)
    skipped: str = ''
    declared: str = ''  # name of the union member under test, or ''


def build_probe(index: int, info: object, labels: list[str]) -> list[OverlayProbe]:
    """The probe objects of one rewritten record (one for a struct, one per bit-field for a union)."""
    import native_bitfield_overlay as overlay
    items: list[overlay.Item] = info.items  # type: ignore[attr-defined]
    runs: list[overlay.Run] = info.runs  # type: ignore[attr-defined]
    named_types: set[str] = set()
    for run in runs:
        for bit_field in run.fields:
            named_types.update(t for t in bit_field.type_text.split() if t not in C_KEYWORDS)
    unknown: list[str] = sorted(t for t in named_types if t not in OVERLAY_TYPEDEFS)
    in_union: bool = info.tag == 'union'  # type: ignore[attr-defined]
    category: dict[str, object] = {
        'tag': info.tag,  # type: ignore[attr-defined]
        'units': sum(len(run.units) for run in runs),
        'partial_units': sum(1 for run in runs for unit in run.units if unit.fields and unit.used < 8 * unit.size),
        'unit_bytes': sorted({unit.size for run in runs for unit in run.units}),
        'signed_fields': any(is_signed(f.type_text) for run in runs for f in run.fields),
        'zero_width': any(f.width == 0 for run in runs for f in run.fields),
        'plain_members': sum(1 for item in items if item.kind == 'plain'),
        'runs': len(runs),
    }
    if unknown:
        return [OverlayProbe(f'R{index}', labels, info, skipped=f'field type not defined in the probe: {unknown}',
                             category=category)]
    if any(item.kind == 'plain' and (item.size is None or item.align is None or item.size % item.align)
           for item in items):
        return [OverlayProbe(f'R{index}', labels, info, skipped='ordinary member of unknown size or alignment',
                             category=category)]
    probes: list[OverlayProbe] = []
    if in_union:
        for number, bit_field in enumerate(f for run in runs for f in run.fields if f.name and f.width):
            bits: int = 8 * bit_field.size
            unit = overlay.Unit(bit_field.type_text, bit_field.size, [bit_field], bit_field.width)
            single = overlay.Run(0, 0, [bit_field], [unit], True)
            body_console: str = f'{bit_field.type_text} {bit_field.name} : {bit_field.width};'
            probe = OverlayProbe(f'R{index}_{number}', labels, info, category=category, declared=bit_field.name)
            probe.console_body = body_console
            probe.port_body = body_console if NEGATIVE_CONTROL else overlay.run_replacement(single)
            probe.units = [(0, bit_field.size)]
            for values in (field_ones(bit_field), field_sample(bit_field, number)):
                probe.console_rows.append('{ %d }' % values)
                probe.port_rows.append('{ %d }' % values)
            probes.append(probe)
        return probes or [OverlayProbe(f'R{index}', labels, info, skipped='no named field', category=category)]
    probe = OverlayProbe(f'R{index}', labels, info, category=category)
    console_parts: list[str] = []
    port_parts: list[str] = []
    console_order: list[list[object]] = []  # per member: ('plain',) or the fields of the run in order
    port_order: list[list[object]] = []
    for position, item in enumerate(items):
        if item.kind == 'plain':
            count: int = item.size // item.align
            declaration: str = f'{PLAIN_ELEMENT[item.align]} fe10_p{position}[{count}];'
            console_parts.append(declaration)
            port_parts.append(declaration)
            console_order.append([])
            port_order.append([])
            continue
        run = next(r for r in runs if r.item_start <= item.start < r.item_end)
        if item.start != run.item_start:
            continue  # the whole run is emitted with its first statement
        console_parts.append(run.original)
        port_parts.append(run.original if NEGATIVE_CONTROL else run.replacement)
        console_order.append([f for f in run.fields if f.name])
        port_order.append([f for f in run.fields if f.name] if NEGATIVE_CONTROL else
                          [f for unit in run.units for f in reversed(unit.fields) if f.name])
        probe.units += [(unit.offset, unit.size) for unit in run.units if unit.fields]
    named: list[object] = [f for group in console_order for f in group]
    if not named:
        probe.skipped = 'no named field'
        return [probe]

    def row(order: list[list[object]], values: dict[int, int]) -> str:
        parts: list[str] = []
        for item in items:
            if item.kind == 'plain':
                parts.append('{0}')
            else:
                run = next(r for r in runs if r.item_start <= item.start < r.item_end)
                if item.start == run.item_start:
                    group = order[cursor_group[id(run)]]
                    parts.extend(str(values.get(id(f), 0)) for f in group)
        return '{ ' + ', '.join(parts) + ' }'

    # position of the group of each run inside `order`
    cursor_group: dict[int, int] = {}
    for group_index, item in enumerate(items):
        if item.kind == 'bits':
            run = next(r for r in runs if r.item_start <= item.start < r.item_end)
            if item.start == run.item_start:
                cursor_group[id(run)] = group_index
    value_sets: list[dict[int, int]] = [{id(f): field_ones(f)} for f in named]
    value_sets.append({id(f): field_sample(f, number) for number, f in enumerate(named)})
    probe.console_body = ' '.join(console_parts)
    probe.port_body = ' '.join(port_parts)
    for values in value_sets:
        probe.console_rows.append(row(console_order, values))
        probe.port_rows.append(row(port_order, values))
    return [probe]


def overlay_source(probes: list[OverlayProbe], port: bool) -> str:
    out: list[str] = ['/* Generated by tools/native/checks/check_native_bitfields.py (overlay check). */\n']
    for name, c_type in OVERLAY_TYPEDEFS.items():
        out.append(f'typedef {c_type} {name};\n')
    for probe in probes:
        if probe.skipped:
            continue
        tag: str = 'union' if probe.category['tag'] == 'union' else 'struct'
        body: str = probe.port_body if port else probe.console_body
        rows: list[str] = probe.port_rows if port else probe.console_rows
        out.append(f'{tag} {probe.ident} {{ {body} }};\n')
        out.append(f'{tag} {probe.ident} probe_{probe.ident}[{len(rows)}] = {{ {", ".join(rows)} }};\n')
        out.append(f'unsigned int size_{probe.ident} = sizeof({tag} {probe.ident});\n')
    return ''.join(out)


def swap_at(data: bytes, units: list[tuple[int, int]]) -> bytes:
    out: bytearray = bytearray(data)
    for offset, size in units:
        out[offset:offset + size] = out[offset:offset + size][::-1]
    return bytes(out)


def overlay_check(report: Path, tree: Path, lot: Path | None) -> dict[str, object]:
    """Compile and compare every rewritten record; returns the result (also written under `report`)."""
    import native_bitfield_overlay as overlay
    from collections import Counter

    directory: Path = report / 'overlay'
    directory.mkdir(parents=True, exist_ok=True)
    tree_report = overlay.bitfield_edits(tree, {})
    records: list[tuple[str, object]] = [(r.label, r) for r in tree_report.records]
    fallback_labels: int = 0
    if lot is not None:
        resolver = overlay.Resolver(tree)
        for path in sorted((lot / 'src').rglob('*')):
            if path.suffix in overlay.SOURCE_SUFFIXES and path.is_file():
                text: str = path.read_text(encoding='utf-8', errors='replace')
                if overlay.CANDIDATE.search(text):
                    found = overlay.analyse_text(text, path.name, resolver, None)
                    records += [('fallback:' + path.name, r) for r in found]
                    fallback_labels += len(found)
    synthetic = overlay.analyse_text(SYNTHETIC_SOURCE, 'synthetic', overlay.Resolver(None), None)
    refused_synthetic: set[str] = {r.name for r in synthetic if r.refusal}
    if refused_synthetic != SYNTHETIC_REFUSED:
        raise SystemExit(f'synthetic records refused: {sorted(refused_synthetic)}, expected {sorted(SYNTHETIC_REFUSED)}')
    records += [('synthetic', r) for r in synthetic if not r.refusal]
    rewritten = [(label, r) for label, r in records if not r.refusal]  # type: ignore[attr-defined]
    refused = [(label, r) for label, r in records if r.refusal]  # type: ignore[attr-defined]

    unique: dict[object, tuple[list[str], object]] = {}
    for label, info in rewritten:
        key = (info.tag, tuple((item.kind, item.size, item.align,  # type: ignore[attr-defined]
                                tuple((f.type_text, f.name, f.width) for f in item.bits))
                               for item in info.items),
               tuple((run.original, run.replacement) for run in info.runs))  # type: ignore[attr-defined]
        unique.setdefault(key, ([], info))[0].append(f'{label}:{info.line}')  # type: ignore[attr-defined]
    probes: list[OverlayProbe] = []
    for index, (labels, info) in enumerate(unique.values()):
        probes += build_probe(index, info, labels[:3])

    console_source: Path = directory / 'console.c'
    port_source: Path = directory / 'port.c'
    console_source.write_text(overlay_source(probes, False), encoding='ascii')
    port_source.write_text(overlay_source(probes, True), encoding='ascii')
    clang: str = str(CLANG_DIR / 'clang.exe')
    compilers_used: list[Compiler] = [
        Compiler('mwcc-GC3.0a5.2', 'big', [str(MWCC), *MWCC_FLAGS, '-c']),
        Compiler('clang-x64-port', 'little', [clang, '--target=x86_64-w64-windows-gnu', *PORT_FLAGS, '-Wno-everything',
                                              '-c']),
    ]
    if not MWCC.is_file():
        raise SystemExit(f'CodeWarrior not found at {MWCC}: no console reference')
    data: dict[str, dict[str, bytes]] = {}
    for compiler, source in zip(compilers_used, (console_source, port_source)):
        data[compiler.name], log = compile_probe(compiler, source, directory)
        (directory / f'{compiler.name}.log').write_text(log, encoding='utf-8')
    console, host = data['mwcc-GC3.0a5.2'], data['clang-x64-port']

    failures: list[dict[str, object]] = []
    checked: int = 0
    skipped: list[dict[str, object]] = []
    categories: Counter = Counter()
    for probe in probes:
        if probe.skipped:
            skipped.append({'ident': probe.ident, 'labels': probe.labels, 'why': probe.skipped,
                            'record': probe.record.name})  # type: ignore[attr-defined]
            continue
        size_console: int = int.from_bytes(console[f'size_{probe.ident}'][:4], 'big')
        size_host: int = int.from_bytes(host[f'size_{probe.ident}'][:4], 'little')
        rows: int = len(probe.console_rows)
        blob_console: bytes = console[f'probe_{probe.ident}']
        blob_host: bytes = host[f'probe_{probe.ident}']
        problem: str = ''
        if size_console != size_host:
            problem = f'sizeof {size_console} on the console, {size_host} in the port'
        else:
            for number in range(rows):
                got: bytes = blob_host[number * size_host:(number + 1) * size_host]
                want: bytes = swap_at(blob_console[number * size_console:(number + 1) * size_console], probe.units)
                if got != want:
                    problem = (f'row {number}: console {blob_console[number * size_console:(number + 1) * size_console].hex(" ")}'
                               f' expected {want.hex(" ")} port {got.hex(" ")}')
                    break
        checked += 1
        for key in ('tag', 'unit_bytes', 'signed_fields', 'zero_width'):
            categories[f'{key}={probe.category[key]}'] += 1
        categories[f'partial units={"yes" if probe.category["partial_units"] else "no"}'] += 1
        categories[f'several units={"yes" if probe.category["units"] > 1 else "no"}'] += 1
        categories[f'ordinary members={"yes" if probe.category["plain_members"] else "no"}'] += 1
        if problem:
            failures.append({'ident': probe.ident, 'labels': probe.labels, 'record': probe.record.name,  # type: ignore[attr-defined]
                             'problem': problem, 'console': probe.console_body, 'port': probe.port_body})
    result: dict[str, object] = {
        'records_found': len(records), 'records_rewritten': len(rewritten), 'records_refused': len(refused),
        'records_from_fallbacks': fallback_labels, 'distinct_shapes': len(unique), 'probe_objects': len(probes),
        'checked': checked, 'failures': len(failures), 'not_probed': len(skipped),
        'categories': dict(sorted(categories.items())),
        'refused': [f'{label}:{r.line} {r.name}: {r.refusal}' for label, r in refused],  # type: ignore[attr-defined]
        'not_probed_detail': skipped, 'failure_detail': failures,
    }
    (directory / 'overlay-result.json').write_text(json.dumps(result, indent=1, ensure_ascii=False) + '\n',
                                                   encoding='utf-8')
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--report', type=Path, default=ROOT / '.local/diagnostics/bitfields-20261206/probe')
    parser.add_argument('--tree', type=Path, default=ROOT / '.local/retarget/rd-rev1')
    parser.add_argument('--lot', type=Path,
                        default=ROOT / '.local/native-fallbacks/rd-rev1-windows-20261206-x64-gfx-thp-3',
                        help='fallback lot read before the overlay (the lot the overlay derives from)')
    parser.add_argument('--no-overlay-check', action='store_true', help='only the compiler comparison')
    parser.add_argument('--negative-control', action='store_true',
                        help='give the port the original declarations: the overlay check must then fail')
    args = parser.parse_args()
    global NEGATIVE_CONTROL
    NEGATIVE_CONTROL = args.negative_control
    report: Path = args.report.resolve()
    if report.exists():
        shutil.rmtree(report)
    report.mkdir(parents=True)
    source: Path = report / 'probe_bitfields.c'
    source.write_text(probe_source(), encoding='ascii')

    results: dict[str, dict[str, object]] = {}
    logs: list[str] = []
    for compiler in compilers(report):
        symbols, log = compile_probe(compiler, source, report)
        logs.append(log)
        results[compiler.name] = analyse(compiler, symbols)
    (report / 'compile.log').write_text('\n'.join(logs), encoding='utf-8')

    if 'mwcc-GC3.0a5.2' not in results:
        raise SystemExit(f'CodeWarrior not found at {MWCC}: no console reference')
    console: str = 'mwcc-GC3.0a5.2'
    checks: list[dict[str, object]] = []
    for case in CASES:
        row: dict[str, object] = {'case': case.name, 'note': case.note,
                                  'sizes': {c: results[c][case.name]['size'] for c in results},  # type: ignore[index]
                                  'same_as_console': {}, 'reversed_and_swapped_matches_console': None}
        console_case = results[console][case.name]
        for name, cases in results.items():
            row['same_as_console'][name] = cases[case.name] == console_case  # type: ignore[index]
        if case.reversed_fields is not None:
            host = results['clang-x64-port'][case.name + '_rev']
            row['reversed_and_swapped_matches_console'] = (
                host['size'] == console_case['size']  # type: ignore[index]
                and all(host['masks'][f.name] == swap_units(console_case['masks'][f.name], case.unit)  # type: ignore[index]
                        for f in case.named)
                and host['sample_bytes'] == swap_units(console_case['sample_bytes'], case.unit))  # type: ignore[index]
        checks.append(row)
    (report / 'result.json').write_text(json.dumps({'console_reference': console, 'checks': checks,
                                                    'layouts': results}, indent=1) + '\n', encoding='utf-8')

    lines: list[str] = [f'reference console : {console}']
    for case in CASES:
        lines.append(f'\n{case.name} ({case.note})')
        for name, cases in results.items():
            c = cases[case.name]
            masks: str = '; '.join(f'{k}=[{v}]' for k, v in c['masks'].items())  # type: ignore[union-attr]
            lines.append(f'  {name:<26} size {c["size"]:>2}  word {c["sample_first_word"]:<12} masks {masks}')
    lines.append('')
    for row in checks:
        lines.append(f"{row['case']:<5} sizes {row['sizes']}  reversed+swap = console: "
                     f"{row['reversed_and_swapped_matches_console']}")
    text: str = '\n'.join(lines) + '\n'
    probe_ok: bool = all(row['reversed_and_swapped_matches_console'] in (True, None) for row in checks)
    if not args.no_overlay_check:
        result: dict[str, object] = overlay_check(report, args.tree.resolve(),
                                                  args.lot.resolve() if args.lot else None)
        summary: list[str] = ['', 'Structures rewritten by tools/native/overlays/native_bitfield_overlay.py (console = original compiled '
                              'by CodeWarrior, port = rewritten declaration compiled by clang):']
        for key in ('records_found', 'records_rewritten', 'records_refused', 'records_from_fallbacks',
                    'distinct_shapes', 'probe_objects', 'checked', 'failures', 'not_probed'):
            summary.append(f'  {key:<24} {result[key]}')
        summary.append('  categories checked: ' + '; '.join(f'{k}: {v}' for k, v in result['categories'].items()))  # type: ignore[union-attr]
        for failure in result['failure_detail']:  # type: ignore[union-attr]
            summary.append(f"  FAILURE {failure['record']} {failure['labels']}: {failure['problem']}")
        for refusal in result['refused']:  # type: ignore[union-attr]
            summary.append(f'  refused: {refusal}')
        summary.append('  overlap probe: ' + ('OK' if not result['failures'] and probe_ok else 'FAILURE'))
        text += '\n'.join(summary) + '\n'
        probe_ok = probe_ok and not result['failures']
        (report / 'summary.txt').write_text(text, encoding='utf-8')
        print('\n'.join(summary))
    return 0 if probe_ok else 1


if __name__ == '__main__':
    sys.exit(main())
