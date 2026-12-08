"""Plan data relocations for the native declarations that have a verified representation."""

from bisect import bisect_left, bisect_right
from collections import defaultdict
from dataclasses import dataclass
import re
import struct

from native_dol_menu_init import MENU_SUBLISTS


VIRTUAL_MEMBER = 0
WII_ADDRESS = 9
PROC_WORD = 10
PTR_ARRAY = re.compile(r'(?:\[\d+ x )+ptr\]+')
BYTE_ARRAY = re.compile(r'\[\d+ x i8\]')

# C++ consumers treat these as arrays made entirely of pointers.
POINTER_RECORDS = {
    'lbl_8036DA88': {'%struct.Names1 = type { [5 x [6 x ptr]] }'},
    'lbl_8036DC60': {'%struct.Names2 = type { [6 x [2 x ptr]] }'},
    'lbl_8036DCC0': {'%struct.N3 = type { [3 x ptr] }'},
    'lbl_80388AA0': {'[0 x %"struct.rd_fn_801A3104::Pic"]', '[0 x %struct.Pic]', '[0 x [2 x ptr]]'},
    'lbl_803922E8': {'[0 x %struct.NamePair]', '[71 x [2 x ptr]]'},
}
STRING_TABLES = frozenset(('lbl_8037AB10', 'lbl_803810C8', 'lbl_80388AA0', 'lbl_80389528',
                           'lbl_8038CC64', 'lbl_803922E8'))
GLYPH_TABLES = tuple('lbl_' + address for address in (
    '803810E4', '80381100', '8038111C', '80381138', '80381154', '80381170',
))
AI_CALLBACK_TABLES = {
    'lbl_80386F60': ('fn_8015FDA4', 'fn_80160018', 'fn_8016012C', 'fn_801602E8', 'fn_80160370', 'fn_801603F8'),
    'lbl_804CA7A8': ('fn_80160440',),
}
# Menu and widget lists are read as arrays by the native pointer-width accessor.
# The two chapter lists and the dialog list are arrays of strings.
RAW_POINTER_ARRAYS = frozenset('lbl_' + address for address in (
    '80378984', '80379060', '8037D938', '8037E168', '8037E178', '8037E184',
    '8037E198', '8037E1B4', '8037E1E8', '8037E218', '8037FA70', '80381EA8',
    '8038B108', '8038B118', '8038B124', '8038B138',
    '8038C2C8', '8038C2D4', '8038C2E0', '8038C2EC',
    '8038D200', '8038D20C', '8038D230', '8038FF18', '803902B0',
    '80391A98', '804CA068', '804CA0C8',
))
# Each entry gives the LLVM type, both strides, the fields, and trailing Wii padding.
RECORD_LAYOUTS = {
    'lbl_80369E70': ('%struct.CT = type { [47 x %struct.CE] }', 8, 16, ((0, 0),), ((4, 8, 4, 4),), 0),
    'lbl_80387D10': ('[0 x %struct.GMapInfo]', 16, 32, ((0, 0), (8, 16), (12, 24)), ((4, 8, 4, 1),), 0),
    'lbl_803881E8': ('[0 x %struct.Fe10ConfigEntry]', 16, 24, ((8, 8), (12, 16)), ((0, 0, 8, 1),), 0),
    'lbl_80389010': ('[0 x %struct.Fe10SoundMenuEntry]', 12, 24, ((0, 0), (4, 8)), ((8, 16, 4, 1),), 4),
    'lbl_8038A038': ('[0 x %struct.BPage]', 20, 24, ((16, 16),), ((0, 0, 8, 4), (8, 8, 8, 1)), 0),
}
STOCK_TABLES = frozenset(('lbl_8036FD08', 'lbl_8036FD70', 'lbl_80371188', 'lbl_803711D0'))
# The readers use fe10_native_ui_resource_reference with the original field offsets.
PACKED_TABLES = frozenset('lbl_' + address for address in (
    '803715F0', '8038EB98', '8038EC1C', '8038ECA0', '8038ED24', '8038EDA8', '8038EE2C',
    '8038F110', '8038F194', '8038F218', '8038F29C', '8038F320', '8038F3A4', '80390984',
))
# These scripts are passed to the already ported Proc interpreter.
PROC_NAMES = frozenset('lbl_' + address for address in (
    '8037E108', '80381678', '80381C1C', '80381DE8', '80381DFC', '80381E10',
    '80383F10', '80386148', '80386DF0', '803879E8', '8038B0F0',
))


@dataclass(frozen=True)
class Copy:
    source: int
    destination: int
    size: int
    encoding: int

    @property
    def result_size(self) -> int:
        return {VIRTUAL_MEMBER: 16, WII_ADDRESS: 8, PROC_WORD: 8}.get(self.encoding, self.size)


@dataclass(frozen=True)
class DataPlan:
    capacity: int
    alignment: int
    offset: int
    copies: tuple[Copy, ...]
    encoding: str
    packed_slots: tuple[int, ...] = ()


def plan_one(name, types, declared_size, alignment, data, relative, offset):
    """Translate a known shape and check every relocation against its pointer slots."""
    size = len(data)
    if size % 4:
        raise ValueError('wii_size_not_multiple_of_4')
    if not types:
        raise ValueError('x64_declaration_missing')
    if types == {'ptr'}:
        if set(relative) != {0} or any(data[4:]):
            raise ValueError('single_pointer_field_unconfirmed')
        return DataPlan(8, alignment, offset, (Copy(0, 0, 4, WII_ADDRESS),), 'x64_pointer')
    if name in PACKED_TABLES and all(BYTE_ARRAY.fullmatch(item) for item in types):
        if declared_size > size:
            raise ValueError('packed_table_size_mismatch')
        return DataPlan(size, alignment, offset, (Copy(0, 0, size, 1),), 'packed_table', tuple(relative))
    if name in PROC_NAMES and all(BYTE_ARRAY.fullmatch(item) for item in types):
        words = struct.unpack(f'>{size // 4}I', data)
        if (set(relative) != {4} or words[0] != 0x2003 or words[-1] or
                any(word and ((word >> 12) & 15, word & 0xFFF) not in
                    {(1, 1), (1, 6), (1, 7), (1, 8), (1, 10), (1, 11)} for word in words[2:])):
            raise ValueError('proc_commands_unconfirmed')
        copies = tuple(Copy(slot, slot * 2, 4, WII_ADDRESS if slot in relative else PROC_WORD)
                       for slot in range(0, size, 4))
        return DataPlan(size * 2, max(8, alignment), offset, copies, 'proc_script')
    padding = 0
    if name in STOCK_TABLES and all(BYTE_ARRAY.fullmatch(item) for item in types):
        stride, native_stride, fields, scalars = 8, 16, ((0, 0),), ((4, 8, 4, 1),)
        encoding = 'shop_stock'
    elif name in RECORD_LAYOUTS:
        llvm_type, stride, native_stride, fields, scalars, padding = RECORD_LAYOUTS[name]
        if types != {llvm_type}:
            raise ValueError('structure_declaration_mismatch')
        encoding = 'mixed_structure'
    elif (all(PTR_ARRAY.fullmatch(item) for item in types) or
          name in RAW_POINTER_ARRAYS and all(PTR_ARRAY.fullmatch(item) or BYTE_ARRAY.fullmatch(item)
                                             for item in types) or
          name in POINTER_RECORDS and types == POINTER_RECORDS[name]):
        stride, native_stride, fields, scalars = 4, 8, ((0, 0),), ()
        encoding = 'pointer_table'
    else:
        raise ValueError('x64_layout_to_confirm')

    if padding:
        size -= padding
        if any(data[size:]):
            raise ValueError('wii_padding_not_zero')
    if size % stride:
        raise ValueError('wii_stride_mismatch')
    capacity = size // stride * native_stride
    if declared_size > capacity and (stride != 4 or any(data[-4:])):
        raise ValueError('x64_size_mismatch')
    slots, copies = {}, []
    for row in range(size // stride):
        source, dest = row * stride, row * native_stride
        slots.update((source + src, dest + dst) for src, dst in fields)
        copies.extend(Copy(source + src, dest + dst, length, width) for src, dst, length, width in scalars)
    if set(relative) - slots.keys() or any(any(data[src:src + 4]) for src in slots.keys() - relative.keys()):
        raise ValueError('pointer_fields_mismatch')
    copies.extend(Copy(src, slots[src], 4, WII_ADDRESS) for src in relative)
    return DataPlan(max(capacity, declared_size), max(8, alignment), offset, tuple(copies), encoding)


def plan_relocations(labels, layouts, dol, segments, symbols, covered, relocations, direct, exports,
                     extra_targets: dict[int, bool] | None = None):
    """extra_targets: other DOL addresses to bind (address -> string table semantics), such as the
    operands of the converted Proc scripts; those without staged storage stay unbound."""
    plans, rejected, targets, private = {}, {}, {}, {}
    reloc_sites = sorted(relocations)
    named_objects = defaultdict(list)
    for name, symbol in sorted(symbols.items()):
        if symbol.kind == 'object' and symbol.size:
            named_objects[symbol.address].append((name, symbol))
    addresses = sorted(named_objects)
    glyph_backings, glyph_targets = {}, {}

    def resolve_target(address, string_table):
        if address in glyph_backings:
            return glyph_backings[address], 0
        index = bisect_right(addresses, address) - 1
        if index < 0:
            return None
        start = addresses[index]
        displacement = address - start
        choices = [(name, symbol) for name, symbol in named_objects[start] if displacement < symbol.size]
        for name, symbol in choices:
            if name in direct and (not displacement or direct[name]['classe'] == 'octets'):
                return name, displacement
            if not displacement and (name in labels or name in exports):
                return name, 0
        for name, symbol in choices:
            if symbol.data_type != 'string' and (not string_table or symbol.data_type):
                continue
            segment = next((s for s in segments if not s.executable and s.contains(start, symbol.size)), None)
            if not segment or not any(a <= start and start + symbol.size <= b for a, b in covered):
                continue
            offset = segment.offset + start - segment.address
            if 0 not in dol[offset + displacement:offset + symbol.size] or (
                    bisect_left(reloc_sites, start - 3) != bisect_left(reloc_sites, start + symbol.size)):
                continue
            backing = f'fe10_dol_string_{start:08X}'
            private[backing] = DataPlan(symbol.size, 1, offset, (Copy(0, 0, symbol.size, 1),), 'chaine_privee')
            return backing, displacement
        return None

    def original_data(symbol):
        address, size = symbol.address, symbol.size
        segment = next((s for s in segments if not s.executable and s.contains(address, size)), None)
        if not segment or not any(a <= address and address + size <= b for a, b in covered):
            raise ValueError(f'0x{address:08X}: DOL data is outside the verified split sections')
        offset = segment.offset + address - segment.address
        start, stop = bisect_left(reloc_sites, address), bisect_left(reloc_sites, address + size)
        relative = {site - address: relocations[site] for site in reloc_sites[start:stop]}
        return offset, relative

    if 'lbl_80386F7C' in labels and AI_CALLBACK_TABLES.keys() <= exports:
        for name, callbacks in AI_CALLBACK_TABLES.items():
            symbol = symbols[name]
            offset, relative = original_data(symbol)
            expected = {index * 4: symbols[callback].address for index, callback in enumerate(callbacks)}
            if expected != relative or dol[offset + len(expected) * 4:offset + symbol.size] != bytes(4):
                raise ValueError(f'{name}: native AI callbacks differ from the DOL table')

    # Each font row is a null-terminated list of encoded byte strings.
    for name in GLYPH_TABLES:
        symbol = symbols[name]
        offset, relative = original_data(symbol)
        data = dol[offset:offset + symbol.size]
        if tuple(relative) != (0, 4, 8, 12, 16, 20) or len(data) < 28 or any(data[24:]):
            raise ValueError(f'{name}: unexpected font pointer list')
        string_bindings = {value: resolve_target(value, True) for value in set(relative.values())}
        if all(string_bindings.values()):
            backing = f'fe10_dol_glyphs_{symbol.address:08X}'
            private[backing] = plan_one(name, {'[0 x ptr]'}, 0, 8, data, relative, offset)
            glyph_backings[symbol.address] = backing
            glyph_targets[backing] = string_bindings

    bindings = {}
    for name, row in labels.items():
        symbol = symbols[name]
        address, size = symbol.address, symbol.size
        if row['adresse_wii'] != f'0x{address:08X}' or row['taille_wii'] != str(size):
            raise ValueError(f'{name}: inconsistent relocation inventory')
        offset, relative = original_data(symbol)
        if len(relative) != int(row['relocations_dtk']) or int(row['offset_dol'], 16) != offset:
            raise ValueError(f'{name}: relocation inventory differs from the DOL')
        types = {kind for _, _, _, kind in layouts[name] if kind}
        declared_size = max(size for _, size, _, _ in layouts[name])
        alignment = max(alignment for _, _, alignment, _ in layouts[name])
        try:
            plan = plan_one(name, types, declared_size, max(alignment, 4), dol[offset:offset + size], relative, offset)
        except ValueError as exc:
            rejected[name] = str(exc)
            continue
        values = set(relative.values())
        missing = []
        for value in sorted(values):
            target = resolve_target(value, name in STRING_TABLES)
            if target:
                bindings[value] = target
            else:
                missing.append(f'0x{value:08X}')
        if missing:
            rejected[name] = 'targets_not_adapted ' + ','.join(missing)
            continue
        plans[name] = plan
        targets[name] = values

    # Drop parents whose target tables could not be staged. Cycles with known layouts
    # remain valid because every storage symbol is allocated before the loader runs.
    while True:
        dependent = {name: sorted({bindings[value][0] for value in targets[name]
                                   if bindings[value][0] in labels and bindings[value][0] not in plans})
                     for name in plans}
        dependent = {name: missing for name, missing in dependent.items() if missing}
        if not dependent:
            break
        for name, missing in dependent.items():
            del plans[name]
            rejected[name] = 'target_tables_not_adapted ' + ','.join(missing)

    bindings = {value: bindings[value] for name in plans for value in targets[name]}
    for name, _ in tuple(bindings.values()):
        bindings.update(glyph_targets.get(name, {}))
    if 'lbl_8037B268' in plans:
        for address, count in MENU_SUBLISTS.items():
            size = (count + 1) * 4
            segment = next(s for s in segments if not s.executable and s.contains(address, size))
            offset = segment.offset + address - segment.address
            data = dol[offset:offset + size]
            if not any(start <= address and address + size <= end for start, end in covered) or any(data[-4:]):
                raise ValueError(f'0x{address:08X}: unverified menu sublist')
            relative = {i: relocations[address + i] for i in range(0, count * 4, 4)
                        if address + i in relocations}
            if len(relative) != count or address + count * 4 in relocations:
                raise ValueError(f'0x{address:08X}: incomplete menu sublist relocations')
            backing = f'fe10_dol_menu_list_{address:08X}'
            private[backing] = plan_one(backing, {'[0 x ptr]'}, 0, 8, data, relative, offset)
            for value in relative.values():
                target = resolve_target(value, False)
                if not target or target[0] not in direct:
                    raise ValueError(f'0x{address:08X}: missing menu storage for 0x{value:08X}')
                bindings[value] = target
            bindings[address] = backing, 0
    for value, string_table in sorted((extra_targets or {}).items()):
        target = bindings.get(value) or resolve_target(value, string_table)
        if target and (target[0] not in labels or target[0] in plans):
            bindings[value] = target
    bindings = dict(sorted(bindings.items()))
    private = {name: private[name] for name, _ in bindings.values() if name in private}
    return plans, rejected, bindings, private
