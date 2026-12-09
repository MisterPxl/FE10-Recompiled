"""Generate native symbols and load instructions for the user's RFEE01 DOL."""

from bisect import bisect_left
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess

from native_dol_aliases import alias_candidates, plan_aliases
from native_dol_label_inventory import read_dol, read_symbols, split_evidence, ZERO_SECTIONS
from native_dol_dialogue import ZERO_LAYOUTS as DIALOGUE_ZERO_LAYOUTS, dialogue_vtables
from native_dol_layouts import direct_labels, relocation_labels, TARGET
from native_dol_relocations import Copy, PROC_NAMES, VIRTUAL_MEMBER, plan_relocations
from native_dol_proc_scripts import emit as emit_proc_scripts, recognize as recognize_proc_scripts
from native_dol_menu_init import ZERO_LAYOUTS
from native_thp_overlay import ZERO_LAYOUTS as THP_ZERO_LAYOUTS
from native_dol_pad import PAD_ZERO_LAYOUTS, pad_vtables
from native_dol_code_pointers import code_pointer_tables
from native_dol_vtables import range_vtables


ROOT = Path(__file__).resolve().parents[3]
WORD_SIZE = {'2byte': 2, '4byte': 4, '8byte': 8, 'float': 4, 'double': 8}
MEMBER_TYPE = '{ i64, i64 }'
BYTE_ARRAY = re.compile(r'\[\d+ x i8\]')
SDATA_STRINGS = frozenset('lbl_' + address for address in """
804CA05C 804CA0C0 804CA1F0 804CA1F8 804CA200 804CA208 804CA210 804CA218
804CA21C 804CA224 804CA228 804CA380 804CA3A0 804CA3B8 804CA440 804CA450
804CA454 804CA458 804CA488 804CA4B4 804CA4B8 804CA4BC 804CA724 804CA728
804CA72C 804CA798 804CA7C8 804CA840 804CA868 804CA880 804CA88C 804CA8E4
804CA8F0 804CA920 804CA928 804CA988 804CA990 804CA9AC 804CA9B8 804CA9C0
804CAA18 804CAA30 804CAB10 804CAB18
""".split())
STARTUP_STRING_POOLS = {
    'lbl_80361098': (0, 0x11, 0x22, 0x29, 0x3E),
    'lbl_803726A8': (0, 0xB, 0x28, 0x45, 0x62, 0x67, 0x85),
}


# Labels the inventory leaves as format_a_confirmer whose bytes are only NUL-terminated printable strings
# and zero padding, in the sections that hold constant text. Their offsets are read from the DOL. A label
# is staged only when every native declaration of it is a byte array (see stage_dol_data), so bytes that
# no endianness conversion can alter are the only ones copied. dol_string_candidates fills the table.
AUTO_STRING_SECTIONS = frozenset({'.rodata', '.sdata', '.data'})
AUTO_STRING_OFFSETS: dict[str, tuple[int, ...]] = {}


def string_pool_offsets(data: bytes) -> tuple[int, ...] | None:
    """The start of each string of a pool of printable ASCII strings followed by zero padding. The pool starts
    with a non-empty string; empty strings between two non-empty ones belong to it (lbl_80367F68 has one)."""
    if not data or not data[0]:
        return None
    last = len(data.rstrip(b'\x00'))
    offsets = []
    offset = 0
    while offset < last:
        end = data.find(b'\x00', offset)
        # Bytes from 0x80 on are Shift-JIS text; they are copied unchanged like the ASCII ones.
        if end < 0 or any(byte < 0x20 or byte == 0x7F for byte in data[offset:end]):
            return None
        offsets.append(offset)
        offset = end + 1
    return tuple(offsets)


# Mixed records with null Wii pointers. The x64 pointer fields remain zero.
# Each tuple describes the unchanged byte fields or the mapped scalar words.
MIXED_RECORDS = {
    '%struct.Unk55A24Entry': (Copy(4, 8, 4, 1), Copy(12, 24, 4, 4)),
    '%struct.FE10PairE0': (Copy(4, 8, 4, 1), Copy(8, 12, 8, 4)),
    '%struct.SpecA': (Copy(4, 8, 4, 1), Copy(12, 24, 4, 1)),
    '%struct.BA': (Copy(4, 8, 4, 1), Copy(8, 12, 8, 4)),
}


def initialized_copies(name: str, kind: str, data_type: str, data: bytes, capacity: int, types: set[str]):
    size = len(data)
    if kind == 'octets':
        return (Copy(0, 0, size, 1),), 'bytes'
    if kind == 'sdata_string':
        _, terminator, padding = data.partition(b'\0')
        # The empty string at lbl_804CA72C has an eight-byte native declaration.
        maximum = 8 if name == 'lbl_804CA72C' else size
        if (not terminator or any(padding) or capacity > maximum or not types
                or any(not BYTE_ARRAY.fullmatch(item) for item in types)):
            raise ValueError(f'{name}: incompatible DOL string or native byte declaration')
        return (Copy(0, 0, size, 1),), 'sdata_string'
    if kind == 'startup_strings':
        offset = 0
        for expected in STARTUP_STRING_POOLS.get(name) or AUTO_STRING_OFFSETS[name]:
            end = data.find(b'\0', offset)
            if offset != expected or end < offset or (end == offset and offset == 0):
                raise ValueError(f'{name}: unexpected DOL string boundary')
            offset = end + 1
        if any(data[offset:]) or capacity != size or not types or any(
                not BYTE_ARRAY.fullmatch(item) for item in types):
            raise ValueError(f'{name}: incompatible DOL string pool or native byte declaration')
        return (Copy(0, 0, size, 1),), 'startup_strings'
    if MEMBER_TYPE in types:
        if not any(data):
            return (Copy(0, 0, size, 1),), 'null_virtual_member'
        if types != {MEMBER_TYPE} or size not in (12, 16) or any(data[12:]):
            raise ValueError(f'{name}: incompatible declarations for a virtual member')
        adjustment, slot, vtable = struct.unpack_from('>iii', data)
        if adjustment or vtable or slot < 8 or slot % 4:
            raise ValueError(f'{name}: unsupported Wii virtual member representation')
        return (Copy(0, 0, 12, VIRTUAL_MEMBER),), 'virtual_member'
    record_types = {name.split(' =', 1)[0] for name in types}
    if len(record_types) == 1 and (record_type := next(iter(record_types))) in MIXED_RECORDS:
        copies = MIXED_RECORDS[record_type]
        if size != 16 or any(data[:4]) or (copies[-1].source == 12 and any(data[8:12])):
            raise ValueError(f'{name}: the Wii record needs a pointer relocation')
        return copies, 'mixed_structure'
    width = WORD_SIZE[data_type]
    if size % width or capacity > size:
        raise ValueError(f'{name}: unsupported scalar size or native layout')
    return (Copy(0, 0, size, width),), 'scalars'


def dol_string_candidates(inventory, dol: Path | None = None):
    AUTO_STRING_OFFSETS.clear()
    data = dol.read_bytes() if dol else None
    with inventory.open(encoding='utf-8', newline='') as stream:
        rows = []
        for row in csv.DictReader(stream, delimiter='\t'):
            if row['nouveau_lien'] != '1':
                continue
            if row['label'] in SDATA_STRINGS or row['label'] in STARTUP_STRING_POOLS:
                rows.append(row)
            elif (data is not None and row['type'] == ''
                    and row['section'] in AUTO_STRING_SECTIONS and row['couverture_dtk'] == '1'
                    and row['taille_wii'].isdigit() and row['offset_dol'].startswith('0x')
                    and ((row['classe'] == 'format_a_confirmer' and row['relocations_dtk'] == '0'
                          and row['mots_adresse_non_confirmes'] == '0')
                         or (row['section'] == '.rodata' and row['classe'] == 'adresses_de_code'
                             and row['relocations_dtk'] == row['vers_code']))):
                start = int(row['offset_dol'], 16)
                offsets = string_pool_offsets(data[start:start + int(row['taille_wii'])])
                if offsets:
                    AUTO_STRING_OFFSETS[row['label']] = offsets
                    rows.append(row)
    candidates = {row['label']: row for row in rows}
    if len(candidates) != len(rows):
        raise ValueError(f'{inventory}: repeated DOL string')
    return candidates


def stage_dol_data(tree: Path, inventory: Path, layouts_path: Path, out: Path, clang: Path,
                   relocation_layouts: Path | None = None, exports: frozenset[str] = frozenset(),
                   function_exports: frozenset[str] = frozenset(), byte_layouts: dict | None = None) -> list[Path]:
    labels = direct_labels(inventory)
    layouts = json.loads(layouts_path.read_bytes())
    if layouts.keys() != labels.keys():
        raise ValueError('The measured labels differ from the DOL inventory')
    strings = (dol_string_candidates(inventory, tree / 'orig/RFEE01/sys/main.dol')
               if byte_layouts is not None else {})
    alias_rows = alias_candidates(inventory) if byte_layouts is not None else {}
    if byte_layouts is not None and byte_layouts.keys() != strings.keys() | alias_rows.keys():
        raise ValueError('The measured byte layouts differ from the DOL inventory')
    if strings.keys() & labels.keys():
        raise ValueError('The DOL string inventory overlaps direct labels')

    config = tree / 'config/RFEE01'
    dol = (tree / 'orig/RFEE01/sys/main.dol').read_bytes()
    digest = hashlib.sha1(dol).hexdigest()
    if digest != (config / 'build.sha1').read_text(encoding='utf-8').split()[0]:
        raise ValueError('The DOL is not RFEE01 revision 1')
    segments, bss = read_dol(dol)
    symbols = read_symbols(config / 'symbols.txt')
    covered, relocations, _ = split_evidence(tree, dol, segments, symbols)
    sites = sorted(relocations)
    # The Proc scripts the link needs become native scripts (native_dol_proc_scripts.py). Their
    # string and object operands are bound with the other DOL references.
    scripts = None
    if relocation_layouts:
        scripts = recognize_proc_scripts(
            inventory, dol, segments, symbols, covered, relocations, function_exports,
            frozenset(exports) | PROC_NAMES | labels.keys())
        reloc_labels = relocation_labels(inventory)
        measured = json.loads(relocation_layouts.read_bytes())
        if measured.keys() != reloc_labels.keys():
            raise ValueError('The measured relocation labels differ from the DOL inventory')
        plans, rejected, bindings, private = plan_relocations(
            reloc_labels, measured, dol, segments, symbols, covered, relocations, labels, exports,
            scripts.data_targets())
    else:
        plans, rejected, bindings, private = {}, {}, {}, {}

    evidence = dol, segments, symbols, covered, relocations, function_exports
    dialogue_tables = dialogue_vtables(*evidence) if 'lbl_8037FA70' in plans else {}
    range_tables = range_vtables(*evidence) if relocation_layouts else {}
    pad_tables = pad_vtables(*evidence) if relocation_layouts else {}
    vtables = dialogue_tables | range_tables | pad_tables
    pointer_tables = (code_pointer_tables(inventory, *evidence, excluded=frozenset(vtables))
                      if relocation_layouts else {})
    vtables |= pointer_tables
    proc_scripts = {}
    if scripts:
        for name in sorted(scripts.scripts.keys() & (plans.keys() | vtables.keys())):
            scripts.reject(name, 'deja_genere')
        scripts.bind(bindings, labels.keys() | plans.keys() | private.keys() | exports)
        proc_scripts = scripts.scripts
    declarations = []
    if vtables:
        declarations.append('typedef void (*Fe10DolMethod)(void);')
        declarations.extend(f'extern void {name}(void);'
                            for name in sorted({name for targets in vtables.values() for name in targets
                                                if name}))
        for name, targets in vtables.items():
            rows = '\n'.join(f'    {target or 0},' for target in targets)
            # A table of function pointers is a variable the game can assign; a virtual table is constant.
            qualifier = '' if name in pointer_tables else 'const '
            declarations.append(f'{qualifier}Fe10DolMethod {name}[] = {{\n{rows}\n}};')
    table = []
    copy_table = []
    report = []
    byte_storage = {}
    skipped_strings = []

    def emit(name, capacity, alignment, offset, copies, linkage=''):
        declarations.append(f'{linkage}_Alignas({alignment}) unsigned char {name}[{capacity}];')
        table.append(f'    {{{name}, {capacity}, {len(copy_table)}, {len(copies)}}},')
        for copy in copies:
            if copy.destination + copy.result_size > capacity or offset + copy.source + copy.size > len(dol):
                raise ValueError(f'{name}: copy outside the source file or destination')
            copy_table.append(f'    {{0x{offset + copy.source:X}, {copy.destination}, {copy.size}, {copy.encoding}}},')

    for name, row in sorted((labels | strings).items()):
        symbol = symbols[name]
        kind = row['classe']
        if name in AUTO_STRING_OFFSETS:
            measured_here = byte_layouts[name]
            types_here = {type_name for _, _, _, type_name in measured_here if type_name}
            sizes_here = {size for _, size, _, _ in measured_here if size}
            if (not measured_here or any(not type_name for _, _, _, type_name in measured_here)
                    or any(not BYTE_ARRAY.fullmatch(type_name) for type_name in types_here)
                    or max({symbol.size, *sizes_here}) != symbol.size):
                # No reference, or one that is not a plain byte array: the label stays unstaged.
                skipped_strings.append(name)
                continue
        if name in strings:
            section = (row['section'] if name in AUTO_STRING_OFFSETS
                       else '.rodata' if name in STARTUP_STRING_POOLS else '.sdata')
            false_code_string = (
                name in AUTO_STRING_OFFSETS and symbol.section == '.rodata'
                and kind == 'adresses_de_code' and row['relocations_dtk'] == row['vers_code']
            )
            if (symbol.section != section or row['couverture_dtk'] != '1'
                    or (not false_code_string and (
                        kind != 'format_a_confirmer' or row['relocations_dtk'] != '0'
                        or row['mots_adresse_non_confirmes'] != '0'))):
                raise ValueError(f'{name}: inconsistent DOL string evidence')
            kind = ('startup_strings' if name in STARTUP_STRING_POOLS or name in AUTO_STRING_OFFSETS
                    else 'sdata_string')
        measurement = byte_layouts[name] if name in strings else layouts[name]
        if (not re.fullmatch(r'lbl_[0-9A-F]{8}', name) or not measurement or symbol.kind != 'object' or
                (symbol.address, symbol.size, symbol.section, symbol.data_type) !=
                (int(row['adresse_wii'], 16), int(row['taille_wii']), row['section'], row['type'])):
            raise ValueError(f'{name}: inconsistent DOL inventory')
        sizes = {size for _, size, _, _ in measurement if size}
        types = {kind for _, _, _, kind in measurement if kind}
        if name in strings and any(not kind for _, _, _, kind in measurement):
            raise ValueError(f'{name}: unverified declaration for a DOL string')
        capacity = max({symbol.size, *sizes})
        wii_alignment = min(32, symbol.address & -symbol.address)
        alignment = max(wii_alignment, *(alignment for _, _, alignment, _ in measurement))
        if alignment <= 0 or alignment & (alignment - 1):
            raise ValueError(f'{name}: invalid alignment')

        if kind == 'stockage_zero':
            minimum = max(ZERO_LAYOUTS.get(name, 0), DIALOGUE_ZERO_LAYOUTS.get(name, 0),
                          THP_ZERO_LAYOUTS.get(name, 0), PAD_ZERO_LAYOUTS.get(name, 0))
            if minimum:
                capacity = max(capacity, minimum)
                alignment = max(alignment, 8)
            if (symbol.section not in ZERO_SECTIONS or not bss.contains(symbol.address, symbol.size) or
                    any(segment.contains(symbol.address) for segment in segments)):
                raise ValueError(f'{name}: does not identify a zero-initialized range')
            copies, encoding = (), 'zero'
            offset = 0
        else:
            segment = next(segment for segment in segments if segment.contains(symbol.address) and not segment.executable)
            offset = segment.offset + symbol.address - segment.address
            length = capacity if kind == 'octets' else symbol.size
            end = symbol.address + length
            lo = bisect_left(sites, symbol.address - 3)
            hi = bisect_left(sites, end)
            false_string_relocs = (
                kind == 'startup_strings' and name in AUTO_STRING_OFFSETS and lo < hi
                and all(
                    symbol.address <= site <= end - 4
                    and b'\x00' in dol[offset + site - symbol.address:offset + site - symbol.address + 4]
                    and relocations[site] not in {entry.address for entry in symbols.values()}
                    for site in sites[lo:hi]
                )
            )
            if (offset != int(row['offset_dol'], 16) or not segment.contains(symbol.address, length)
                    or not any(start <= symbol.address and end <= stop for start, stop in covered)
                    or (lo != hi and not false_string_relocs)):
                raise ValueError(f'{name}: the range is not verified relocation-free data')
            copies, encoding = initialized_copies(name, kind, symbol.data_type,
                                                   dol[offset:offset + length], capacity, types)
            if kind == 'octets':
                byte_storage[name] = length, alignment, offset

        emit(name, capacity, alignment, offset, copies)
        report.append({
            'label': name, 'class': kind, 'wii_size': symbol.size, 'x64_size': capacity,
            'x64_alignment': alignment, 'initialization': encoding, 'bytes_read': sum(copy.size for copy in copies),
            'declared_x64_sizes': ','.join(map(str, sorted(sizes))),
            'references_without_llvm_type': sum(not type_name for _, _, _, type_name in measurement),
        })
    aliases = plan_aliases(alias_rows, {name: byte_layouts[name] for name in alias_rows}, byte_storage, symbols)
    for name, (parent, displacement, _) in aliases.items():
        declarations.append(f'__asm__(".globl {name}\\n.set {name}, {parent} + {displacement}");')
    for name, plan in sorted(plans.items()):
        emit(name, plan.capacity, plan.alignment, plan.offset, plan.copies)
        report.append({
            'label': name, 'class': 'adresses_a_relocaliser', 'wii_size': symbols[name].size,
            'x64_size': plan.capacity, 'x64_alignment': plan.alignment,
            'initialization': plan.encoding, 'bytes_read': sum(copy.size for copy in plan.copies),
            'declared_x64_sizes': ','.join(map(str, sorted({size for _, size, _, _ in measured[name] if size}))),
            'references_without_llvm_type': sum(not type_name for _, _, _, type_name in measured[name]),
        })
    for name, plan in sorted(private.items()):
        emit(name, plan.capacity, plan.alignment, plan.offset, plan.copies, 'static ')
    declarations.extend(f'extern unsigned char {name}[];' for name in sorted(
        {name for name, _ in bindings.values()} - labels.keys() - strings.keys() - plans.keys() - private.keys()))
    if proc_scripts.keys() & ({name for name, _ in bindings.values()} | labels.keys() | strings.keys()):
        raise ValueError('A converted Proc script is also staged as DOL storage')
    declarations.extend(emit_proc_scripts(proc_scripts, bindings))
    binding_table = [f'    {{0x{address:08X}u, {name} + {displacement}}},'
                     for address, (name, displacement) in bindings.items()]
    packed_slots = [f'    {name} + {offset},'
                    for name, plan in sorted(plans.items()) for offset in plan.packed_slots]

    out.mkdir(parents=True, exist_ok=True)
    generated = out / 'dol_labels.c'
    generated.write_text('\n'.join([
        '#include "dol_data.h"', '', *declarations, '', 'const Fe10DolCopy fe10_dol_copies[] = {',
        *copy_table, '};', '', 'const Fe10DolData fe10_dol_data[] = {', *table, '};',
        'const Fe10DolAddress fe10_dol_addresses[] = {', *(binding_table or ['    {0, 0},']), '};',
        f'const size_t fe10_dol_address_count = {len(bindings)};',
        'const unsigned char *const fe10_dol_packed_slots[] = {', *(packed_slots or ['    0,']), '};',
        f'const size_t fe10_dol_packed_slot_count = {len(packed_slots)};',
        f'const size_t fe10_dol_data_count = {len(table)};',
        f'const uint32_t fe10_dol_file_size = {len(dol)};',
        'const unsigned char fe10_dol_sha1[20] = {' +
        ', '.join(f'0x{byte:02X}' for byte in bytes.fromhex(digest)) + '};', '',
    ]), encoding='utf-8')
    with (out / 'generated-labels.tsv').open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(report[0]), delimiter='\t')
        writer.writeheader()
        writer.writerows(report)
    if byte_layouts is not None:
        with (out / 'aliases.tsv').open('w', encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream, delimiter='\t')
            writer.writerow(('label', 'storage', 'offset', 'size'))
            writer.writerows((name, *view) for name, view in aliases.items())
    if relocation_layouts:
        with (out / 'relocations.tsv').open('w', encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream, delimiter='\t')
            writer.writerow(('label', 'status', 'layout_or_blocker'))
            for name in sorted(reloc_labels):
                writer.writerow((name, 'integrated', plans[name].encoding) if name in plans
                                else (name, 'deferred', rejected[name]))
        with (out / 'proc-scripts.tsv').open('w', encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream, delimiter='\t')
            writer.writerow(('label', 'status', 'link', 'commands', 'words', 'command_relocations', 'cause'))
            writer.writerows((name, 'converted', 'exported' if script.root else 'static', script.commands,
                              len(script.slots), script.command_relocations, '')
                             for name, script in sorted(proc_scripts.items()))
            writer.writerows((name, 'deferred', 'exported' if name in scripts.candidates else 'static',
                              '', '', '', cause) for name, cause in sorted(scripts.rejected.items()))
        with (out / 'range-vtables.tsv').open('w', encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream, delimiter='\t')
            writer.writerow(('label', 'visit_unit', 'visit_tile'))
            writer.writerows((name, *targets) for name, targets in range_tables.items())

    objects = []
    for source in (generated, ROOT / 'native-port/dol_data.c'):
        obj = out / (source.stem + '.obj')
        subprocess.run([str(clang), f'--target={TARGET}', '-std=c11', '-Wall', '-Wextra', '-Werror',
                        '-I', str(ROOT / 'native-port'), '-c', str(source), '-o', str(obj)], check=True)
        objects.append(obj)

    exported = subprocess.run([str(clang.with_name('llvm-nm.exe')), '--defined-only', '--extern-only',
                               '--format=posix', str(objects[0])], check=True, capture_output=True,
                              text=True, encoding='utf-8').stdout
    names = {fields[0]: fields[1] for line in exported.splitlines()
             if len(fields := line.split()) >= 2 and fields[0].startswith('lbl_')}
    if ({name for name, kind in names.items() if kind == 'B'} !=
            labels.keys() | (strings.keys() - set(skipped_strings)) | plans.keys() | aliases.keys()
            or {name for name, kind in names.items() if kind == 'R'} !=
            {name for name in vtables if name.startswith('lbl_') and name not in pointer_tables}
            or {name for name, kind in names.items() if kind == 'D'} !=
            pointer_tables.keys() | {name for name, script in proc_scripts.items() if script.root}
            or set(names.values()) - {'B', 'R', 'D'}):
        raise ValueError('The generated COFF object does not export the expected storage symbols')
    values = {fields[0]: int(fields[2], 16) for line in exported.splitlines()
              if len(fields := line.split()) >= 3 and fields[0] in names and names[fields[0]] == 'B'}
    if any(values[name] != values[parent] + displacement
           for name, (parent, displacement, _) in aliases.items()):
        raise ValueError('The generated COFF byte aliases do not match their storage offsets')
    summary = {
        'dol_sha1': digest, 'symbols': len(names),
        'relocated_symbols': len(plans), 'remaining_relocation_labels': len(rejected),
        'byte_aliases': len(aliases), 'sdata_strings': len(strings.keys() & SDATA_STRINGS),
        'startup_string_pools': len(strings.keys() & STARTUP_STRING_POOLS.keys()),
        'auto_string_pools': len(AUTO_STRING_OFFSETS) - len(skipped_strings),
        'auto_string_pools_unstaged': len(skipped_strings),
        'dialogue_vtables': len(dialogue_tables), 'dialogue_virtual_slots': sum(map(len, dialogue_tables.values())),
        'range_vtables': len(range_tables), 'range_virtual_slots': sum(map(len, range_tables.values())),
        'pad_vtables': len(pad_tables), 'pad_virtual_slots': sum(map(len, pad_tables.values())),
        'code_pointer_tables': len(pointer_tables), 'code_pointer_slots': sum(map(len, pointer_tables.values())),
        'proc_scripts': len(proc_scripts), 'proc_scripts_exported': sum(s.root for s in proc_scripts.values()),
        'proc_script_slots': sum(len(s.slots) for s in proc_scripts.values()),
        'proc_scripts_remaining': len(scripts.remaining()) if scripts else 0,
        'relocation_targets': len(bindings), 'private_backings': len(private),
        'loader_operations': dict(Counter(row['initialization'] for row in report)),
        'storage_enlarged': dict(Counter(row['class'] for row in report if row['x64_size'] > row['wii_size'])),
        'labels_with_conflicting_sizes': sum(',' in row['declared_x64_sizes'] for row in report),
        'labels_with_untyped_references': sum(bool(row['references_without_llvm_type']) for row in report),
    }
    (out / 'generated-labels.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    print(f'Generated {len(names)} native DOL labels')
    return objects
