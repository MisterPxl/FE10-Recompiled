"""Inventory of the C++ symbols that the native link merges although their objects define them differently.

On the Wii every source was compiled and linked as the console build did. The native port compiles the per-function
sources one by one and links them all into one program: two sources that each define a `struct Slot` with an inline
`Slot::init` emit two COMDAT sections named `_ZN4Slot4initEv`, and the linker keeps the first one for every caller
(lld, IMAGE_COMDAT_SELECT_ANY). When the two bodies differ, every object whose own copy was dropped runs the other
one (bench check-20261206-x64-res-2, fn_8012E264).

The objects are those of a link response file (the link report's fe10-rd-rev1.rsp, or a bench's link.rsp), read as
COFF directly. Each COMDAT section is compared across objects on its bytes and relocations. Relocated bytes are
blanked; a relocation is compared by its type and target: the target's name when it is external, otherwise the
bytes it designates (string literals, local tables). The same is done for weak externals. A group with more than
one variant is a collision. The kept copy is the first in link order; an object is affected when its variant is
not the kept one.

Each collision is then attributed to the source construct that emits it, from the overlaid sources of the
compilation, the fallback lot's manifest and native-port: a type or inline function defined in the source file
itself (file-local), or in a shared header.
"""

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys

ROOT: Path = Path(__file__).resolve().parents[3]
TREE: Path = ROOT / '.local/retarget/rd-rev1'
LLVM_BIN: Path = ROOT / '.tools/llvm-mingw/llvm-mingw-20261117-ucrt-x86_64/bin'

SCN_CNT_CODE: int = 0x20
SCN_CNT_UNINITIALIZED: int = 0x80
SCN_LNK_COMDAT: int = 0x1000
SCN_MEM_WRITE: int = 0x80000000
SYM_CLASS_EXTERNAL: int = 2
SYM_CLASS_STATIC: int = 3
SYM_CLASS_WEAK_EXTERNAL: int = 105
SELECT_ASSOCIATIVE: int = 5
SELECTIONS: dict[int, str] = {1: 'NODUPLICATES', 2: 'ANY', 3: 'SAME_SIZE', 4: 'EXACT_MATCH', 5: 'ASSOCIATIVE',
                              6: 'LARGEST'}
# IMAGE_REL_AMD64_*: number of relocated bytes.
RELOCATION_WIDTH: dict[int, int] = {0: 0, 1: 8, 2: 4, 3: 4, 4: 4, 5: 4, 6: 4, 7: 4, 8: 4, 9: 4, 10: 2, 11: 4,
                                    12: 1, 13: 4, 14: 4, 15: 4, 16: 4}
# x86 alignment padding after the last instruction of a function: multi-byte NOPs, NOP, INT3.
ALIGNMENT_PADDING: re.Pattern[str] = re.compile(
    r'(?:(?:66)*(?:2e)?0f1f(?:00|4000|440000|8000000000|840000000000)|(?:66)*90|cc)$')
BIGOBJ_CLASS_ID: bytes = bytes.fromhex('c7a1bad1eebaa9 4baf20faf66aa4dcb8'.replace(' ', ''))


@dataclass
class Section:
    name: str
    characteristics: int
    data: bytes
    relocations: list[tuple[int, int, int]]  # (offset, symbol index, type)
    selection: int = 0
    associated: int = 0


@dataclass
class Symbol:
    name: str
    value: int
    section: int  # 1-based, 0 undefined, negative special
    storage: int
    aux: bytes = b''


@dataclass
class CoffObject:
    path: Path
    sections: list[Section]
    symbols: dict[int, Symbol]  # by table index


def read_coff(path: Path) -> CoffObject:
    blob: bytes = path.read_bytes()
    bigobj: bool = blob[:4] == b'\x00\x00\xff\xff' and blob[12:28] == BIGOBJ_CLASS_ID
    if bigobj:
        section_count, symbol_offset, symbol_count = struct.unpack_from('<III', blob, 44)
        header_size, symbol_size = 56, 20
    else:
        section_count, _, symbol_offset, symbol_count, optional = struct.unpack_from('<HIIIH', blob, 2)
        header_size, symbol_size = 20 + optional, 18
    strings_offset: int = symbol_offset + symbol_count * symbol_size

    def string_at(offset: int) -> str:
        end: int = blob.index(b'\0', strings_offset + offset)
        return blob[strings_offset + offset:end].decode('utf-8', 'replace')

    sections: list[Section] = []
    for index in range(section_count):
        base: int = header_size + index * 40
        raw_name: bytes = blob[base:base + 8]
        name: str = raw_name.rstrip(b'\0').decode('utf-8', 'replace')
        if name.startswith('/'):
            name = string_at(int(name[1:]))
        (_, _, size, data_offset, relocation_offset, _, relocation_count, _,
         characteristics) = struct.unpack_from('<IIIIIIHHI', blob, base + 8)
        data: bytes = (b'\0' * size if characteristics & SCN_CNT_UNINITIALIZED or not data_offset
                       else blob[data_offset:data_offset + size])
        relocations: list[tuple[int, int, int]] = [
            struct.unpack_from('<IIH', blob, relocation_offset + 10 * r) for r in range(relocation_count)]
        sections.append(Section(name, characteristics, data, relocations))

    symbols: dict[int, Symbol] = {}
    index = 0
    while index < symbol_count:
        base = symbol_offset + index * symbol_size
        if blob[base:base + 4] == b'\0\0\0\0':
            name = string_at(struct.unpack_from('<I', blob, base + 4)[0])
        else:
            name = blob[base:base + 8].rstrip(b'\0').decode('utf-8', 'replace')
        if bigobj:
            value, section_number, _, storage, aux_count = struct.unpack_from('<IiHBB', blob, base + 8)
        else:
            value, section_number, _, storage, aux_count = struct.unpack_from('<IhHBB', blob, base + 8)
        aux: bytes = blob[base + symbol_size:base + symbol_size * (1 + aux_count)]
        symbols[index] = Symbol(name, value, section_number, storage, aux)
        if storage == SYM_CLASS_STATIC and aux_count and 0 < section_number <= section_count and value == 0:
            section: Section = sections[section_number - 1]
            if section.characteristics & SCN_LNK_COMDAT and section.name == name:
                number: int = struct.unpack_from('<H', aux, 12)[0]
                if bigobj:
                    number |= struct.unpack_from('<H', aux, 16)[0] << 16
                section.selection, section.associated = aux[14], number
        index += 1 + aux_count
    return CoffObject(path, sections, symbols)


@dataclass
class Definition:
    symbol: str
    obj: int  # index in link order
    kind: str  # 'comdat' or 'weak'
    selection: str
    section_name: str
    size: int
    digest: str
    data_class: str  # code, data, rodata, bss
    content: bytes = b''
    relocation_text: list[str] = field(default_factory=list)


def section_class(section: Section) -> str:
    if section.characteristics & SCN_CNT_CODE:
        return 'code'
    if section.characteristics & SCN_CNT_UNINITIALIZED:
        return 'bss'
    return 'data' if section.characteristics & SCN_MEM_WRITE else 'rodata'


def local_target_text(coff: CoffObject, target: Symbol, addend: int) -> str:
    """What a relocation against a non-external symbol designates: its section's bytes from the target on."""
    if not 0 < target.section <= len(coff.sections):
        return f'special:{target.section}'
    section: Section = coff.sections[target.section - 1]
    if target.name != section.name and not target.name.startswith('.'):
        # A named internal function or object (anonymous namespace, static): its name and its own bytes, from its
        # address to the next symbol of its section.
        following: list[int] = sorted(s.value for s in coff.symbols.values()
                                      if s.section == target.section and s.value > target.value)
        end: int = following[0] if following else len(section.data)
        body: bytes = bytes(section.data[target.value:end])
        for offset, _, kind in section.relocations:
            if target.value <= offset < end:
                width: int = RELOCATION_WIDTH.get(kind, 4)
                start_in_body: int = offset - target.value
                body = body[:start_in_body] + b'\0' * width + body[start_in_body + width:]
        if section_class(section) == 'code':
            text: str = body.hex()
            while (padding := ALIGNMENT_PADDING.search(text)) and padding.start() % 2 == 0:
                text = text[:padding.start()]
            body = bytes.fromhex(text)
        return f'static:{target.name}{addend:+d}:{hashlib.sha1(body).hexdigest()[:12]}'
    start: int = target.value + addend
    if section_class(section) == 'rodata':
        tail: bytes = section.data[start:start + 256]
        text_end: int = tail.find(b'\0')
        if text_end >= 4 and all(32 <= b < 127 or b in (9, 10, 13) for b in tail[:text_end]):
            return f'{section.name.split("$")[0]}:str:{tail[:text_end + 1].hex()}'
        # A constant (float, mask, table entry): the four bytes the code loads.
        return f'{section.name.split("$")[0]}:const:{tail[:4].hex()}'
    return f'{section.name.split("$")[0]}:{start}:{hashlib.sha1(normalized(coff, section)[0]).hexdigest()[:12]}'


def normalized(coff: CoffObject, section: Section, follow: bool = False) -> tuple[bytes, list[str]]:
    data: bytearray = bytearray(section.data)
    relocations: list[str] = []
    for offset, symbol_index, kind in section.relocations:
        width: int = RELOCATION_WIDTH.get(kind, 4)
        addend: int = int.from_bytes(data[offset:offset + width], 'little', signed=True) if width else 0
        target: Symbol = coff.symbols[symbol_index]
        name: str = target.name
        if name.startswith('.refptr.'):
            # MinGW reaches a symbol it may import through a .refptr slot (mov) instead of directly (lea).
            name = name[len('.refptr.'):]
            if offset >= 2 and data[offset - 2] == 0x8B:
                data[offset - 2] = 0x8D
            relocations.append(f'{offset:x}:{kind}:{name}{addend:+d}')
        elif target.storage in (SYM_CLASS_EXTERNAL, SYM_CLASS_WEAK_EXTERNAL):
            relocations.append(f'{offset:x}:{kind}:{name}{addend:+d}')
        elif follow:
            relocations.append(f'{offset:x}:{kind}:{local_target_text(coff, target, addend)}')
        else:
            relocations.append(f'{offset:x}:{kind}:local')
        data[offset:offset + width] = b'\0' * width
    return bytes(data), relocations


def definitions(coff: CoffObject, obj: int) -> list[Definition]:
    """COMDAT leaders (with their associative sections) and weak externals defined by an object."""
    found: list[Definition] = []
    leaders: dict[int, Symbol] = {}
    for symbol in coff.symbols.values():
        if symbol.section <= 0 or symbol.section in leaders:
            continue
        section = coff.sections[symbol.section - 1]
        if (section.characteristics & SCN_LNK_COMDAT and section.selection != SELECT_ASSOCIATIVE
                and symbol.storage == SYM_CLASS_EXTERNAL):
            leaders[symbol.section] = symbol
    associates: dict[int, list[int]] = defaultdict(list)
    for number, section in enumerate(coff.sections, 1):
        if section.selection == SELECT_ASSOCIATIVE:
            associates[section.associated].append(number)
    for number, leader in leaders.items():
        section = coff.sections[number - 1]
        content, relocations = normalized(coff, section, follow=True)
        digest = hashlib.sha1(content + '\n'.join(relocations).encode())
        for associate in associates.get(number, ()):
            other: Section = coff.sections[associate - 1]
            if other.name.startswith(('.pdata', '.xdata', '.debug')):
                continue  # unwind data and debug info follow the code
            extra, extra_relocations = normalized(coff, other, follow=True)
            digest.update(other.name.encode() + extra + '\n'.join(extra_relocations).encode())
        found.append(Definition(leader.name, obj, 'comdat', SELECTIONS.get(section.selection, str(section.selection)),
                                section.name, len(section.data), digest.hexdigest(), section_class(section),
                                content, relocations))
    for symbol in coff.symbols.values():
        if symbol.storage != SYM_CLASS_WEAK_EXTERNAL or len(symbol.aux) < 4:
            continue
        default: Symbol = coff.symbols[struct.unpack_from('<I', symbol.aux, 0)[0]]
        if not 0 < default.section <= len(coff.sections):
            continue
        section = coff.sections[default.section - 1]
        content, relocations = normalized(coff, section, follow=True)
        digest = hashlib.sha1(content + '\n'.join(relocations).encode())
        found.append(Definition(symbol.name, obj, 'weak', 'WEAK', section.name, len(section.data),
                                digest.hexdigest(), section_class(section), content, relocations))
    return found


def link_objects(response: Path) -> list[Path]:
    objects: list[Path] = []
    for line in response.read_text(encoding='utf-8').splitlines():
        item: str = line.strip().strip('"')
        if item.endswith(('.obj', '.o')) and not item.startswith('-'):
            objects.append(Path(item))
    return objects


def demangle(names: list[str]) -> dict[str, str]:
    if not names:
        return {}
    process = subprocess.run([str(LLVM_BIN / 'llvm-cxxfilt.exe')], input='\n'.join(names), capture_output=True,
                             text=True, check=True)
    return dict(zip(names, process.stdout.splitlines()))


def symbol_class(name: str, demangled: str) -> str:
    """The C++ construct a merged symbol comes from, read from its mangled name."""
    if not name.startswith('_Z'):
        return 'C symbol'
    for prefix, label in (('_ZTV', 'virtual table'), ('_ZTI', 'typeinfo'), ('_ZTS', 'typeinfo name'),
                          ('_ZTT', 'table VTT'), ('_ZGV', 'static guard'), ('_ZZ', 'inline local static'),
                          ('_ZTh', 'thunk'), ('_ZTv', 'thunk')):
        if name.startswith(prefix):
            return label
    head: str = demangled.split('(', 1)[0]
    if '<' in head:
        return 'template instance'
    if name.startswith('_ZN') and '::' in head:
        return 'member'
    return 'inline function'


def owner_name(demangled: str, kind: str) -> str:
    """The type a member, table or typeinfo belongs to, or the function's own name."""
    if kind in ('virtual table', 'typeinfo', 'typeinfo name', 'table VTT'):
        return demangled.split(' for ', 1)[-1].strip()
    head: str = re.sub(r'<.*>', '', demangled.split('(', 1)[0])
    if kind == 'inline local static':
        head = demangled.split('::', 1)[0]
        head = re.sub(r'<.*>', '', head.split('(', 1)[0])
    parts: list[str] = head.split('::')
    if kind in ('member', 'template instance') and len(parts) > 1:
        return parts[-2]
    return parts[-1].split()[-1] if parts[-1].split() else parts[-1]


class SourceMap:
    """The source text that produced each object: overlaid compile sources, fallback sources, native-port."""

    def __init__(self, tree: Path) -> None:
        self.tree = tree
        self.fallback_sources: dict[str, Path] = {}
        self.manifests: set[Path] = set()

    def load_manifest(self, lot: Path) -> None:
        if lot in self.manifests:
            return
        self.manifests.add(lot)
        manifest: Path = lot / 'manifest.json'
        if manifest.is_file():
            for entry in json.loads(manifest.read_text(encoding='utf-8')):
                if entry.get('object') and entry.get('source'):
                    self.fallback_sources[str(Path(entry['object']).resolve()).lower()] = Path(entry['source'])

    def source(self, obj: Path) -> tuple[str, Path | None]:
        """(display name, path of the text compiled) for an object."""
        text: str = obj.as_posix()
        match = re.search(r'/(native-public-[^/]+)/objects/[^/]+/(.+)\.obj$', text)
        if match:
            relative: str = match[2]
            compilation: Path = Path(text[:match.start()]) / match[1]
            overlaid: Path = compilation / 'native-overlay' / relative
            return relative, overlaid if overlaid.is_file() else self.tree / relative
        if '/native-fallbacks/' in text:
            lot: Path = obj.parent.parent
            self.load_manifest(lot)
            source = self.fallback_sources.get(str(obj.resolve()).lower())
            return f'fallback:{lot.name}/{obj.stem}', source
        stem: str = obj.stem
        for candidate in (ROOT / 'native-port' / f'{stem}.c', ROOT / 'native-port' / f'{stem}.cpp'):
            if candidate.is_file():
                return f'native-port/{candidate.name}', candidate
        return obj.name, None


TYPE_DEFINITION = r'(?:^|[;{{}}\s])(?:struct|class|union)\s+{name}\s*(?::[^;{{]*)?\{{'
TYPEDEF_DEFINITION = r'typedef\s+(?:struct|class|union)\s*\w*\s*\{{[^{{}}]*(?:\{{[^{{}}]*\}}[^{{}}]*)*\}}\s*{name}\s*;'


def defined_in(text: str, name: str, kind: str) -> bool:
    if kind == 'inline function':
        return re.search(rf'\binline\b[^;{{}}]*\b{re.escape(name)}\s*\([^;]*\)\s*\{{', text) is not None
    escaped: str = re.escape(name)
    return (re.search(TYPE_DEFINITION.format(name=escaped), text, re.M) is not None
            or re.search(TYPEDEF_DEFINITION.format(name=escaped), text) is not None)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--rsp', type=Path, required=True, help='link response file (fe10-rd-rev1.rsp or link.rsp)')
    parser.add_argument('--tree', type=Path, default=TREE)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--all', action='store_true', help='also list groups whose copies are all identical')
    arguments = parser.parse_args()
    out: Path = arguments.out
    out.mkdir(parents=True, exist_ok=True)

    objects: list[Path] = link_objects(arguments.rsp)
    groups: dict[str, list[Definition]] = defaultdict(list)
    unreadable: list[str] = []
    for index, obj in enumerate(objects):
        try:
            coff = read_coff(obj)
        except (OSError, struct.error, ValueError) as error:
            unreadable.append(f'{obj}: {error}')
            continue
        for definition in definitions(coff, index):
            groups[definition.symbol].append(definition)

    shared: dict[str, list[Definition]] = {name: copies for name, copies in groups.items() if len(copies) > 1}
    collisions: dict[str, list[Definition]] = {
        name: copies for name, copies in shared.items() if len({c.digest for c in copies}) > 1}
    names: dict[str, str] = demangle(sorted(collisions))
    sources = SourceMap(arguments.tree)
    texts: dict[int, str] = {}

    def text_of(obj: int) -> tuple[str, str]:
        display, path = sources.source(objects[obj])
        if obj not in texts:
            texts[obj] = path.read_text(encoding='utf-8', errors='replace') if path and path.is_file() else ''
        return display, texts[obj]

    rows: list[dict[str, object]] = []
    for name, copies in sorted(collisions.items()):
        demangled: str = names.get(name, name)
        kind: str = symbol_class(name, demangled)
        owner: str = owner_name(demangled, kind)
        kept: Definition = min(copies, key=lambda c: c.obj)
        variants: dict[str, list[Definition]] = defaultdict(list)
        for copy in copies:
            variants[copy.digest].append(copy)
        sizes: set[int] = {c.size for c in copies}
        local_owners: list[str] = []
        header_owners: list[str] = []
        unknown: list[str] = []
        for copy in copies:
            display, text = text_of(copy.obj)
            if not text:
                unknown.append(display)
            elif defined_in(text, owner, kind):
                local_owners.append(display)
            else:
                header_owners.append(display)
        if unknown and not local_owners and not header_owners:
            origin = 'unknown'
        elif not header_owners and not unknown:
            origin = 'local to each file'
        elif not local_owners:
            origin = 'shared header'
        else:
            origin = 'mixed'
        affected: list[Definition] = [c for c in copies if c.digest != kept.digest]
        rows.append({
            'symbol': name, 'demangled': demangled, 'kind': kind, 'owner': owner, 'origin': origin,
            'data_class': kept.data_class, 'selection': kept.selection, 'copies': len(copies),
            'variants': len(variants), 'sizes': sorted(sizes), 'kept': text_of(kept.obj)[0],
            'affected': [text_of(c.obj)[0] for c in affected],
            'variant_objects': [[text_of(c.obj)[0] for c in group] for group in variants.values()],
            'local_definitions': local_owners, 'header_definitions': header_owners, 'unknown': unknown,
        })

    with (out / 'collisions.tsv').open('w', encoding='utf-8', newline='\n') as handle:
        handle.write('symbol\tdemangled\tclass\towner\torigin\tsection\tcopies\tvariants\tsizes\t'
                     'kept\taffected\n')
        for row in rows:
            handle.write('\t'.join(str(v) for v in (
                row['symbol'], row['demangled'], row['kind'], row['owner'], row['origin'], row['data_class'],
                row['copies'], row['variants'], ','.join(map(str, row['sizes'])), row['kept'],
                len(row['affected']))) + '\n')
    with (out / 'details.txt').open('w', encoding='utf-8', newline='\n') as handle:
        for row in rows:
            handle.write(f"== {row['demangled']}  [{row['symbol']}]\n   class {row['kind']}, origin {row['origin']}, "
                         f"{row['copies']} copies, {row['variants']} variants, sizes {row['sizes']}\n"
                         f"   kept: {row['kept']}\n")
            for number, group in enumerate(row['variant_objects'], 1):
                handle.write(f'   variant {number} ({len(group)}): {", ".join(group[:6])}'
                             f'{" ..." if len(group) > 6 else ""}\n')
            for digest, group in {c.digest: c for c in collisions[str(row['symbol'])]}.items():
                handle.write(f'      {digest[:10]} {text_of(group.obj)[0]}\n         {group.content.hex()}\n'
                             f'         {" ".join(group.relocation_text)}\n')
    if arguments.all:
        with (out / 'shared.tsv').open('w', encoding='utf-8', newline='\n') as handle:
            for name, copies in sorted(shared.items()):
                handle.write(f'{name}\t{len(copies)}\t{len({c.digest for c in copies})}\n')

    by_kind: Counter[str] = Counter(row['kind'] for row in rows)
    by_origin: Counter[str] = Counter(row['origin'] for row in rows)
    by_kind_origin: Counter[str] = Counter(f"{row['kind']} / {row['origin']}" for row in rows)
    summary: dict[str, object] = {
        'rsp': str(arguments.rsp), 'objects': len(objects), 'unreadable': unreadable,
        'merged_symbols': len(shared), 'collisions': len(rows),
        'collisions_with_affected_objects': sum(1 for row in rows if row['affected']),
        'affected_object_copies': sum(len(row['affected']) for row in rows),
        'by_kind': dict(by_kind.most_common()), 'by_origin': dict(by_origin.most_common()),
        'by_kind_origin': dict(by_kind_origin.most_common()),
    }
    (out / 'summary.json').write_text(json.dumps(summary, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    (out / 'collisions.json').write_text(json.dumps(rows, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f"{len(objects)} objects, {len(shared)} merged symbols, {len(rows)} collisions "
          f"({summary['affected_object_copies']} discarded copies that differ from the kept one)")
    for label, count in by_kind_origin.most_common():
        print(f'   {count:5d}  {label}')
    if unreadable:
        print(f'{len(unreadable)} unreadable objects', file=sys.stderr)


if __name__ == '__main__':
    main()
