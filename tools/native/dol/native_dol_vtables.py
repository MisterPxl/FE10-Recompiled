"""Verify CodeWarrior virtual slots before emitting native function pointers."""

import struct


RANGE_LAYOUTS = {
    f'lbl_{address:08X}': ((address, 2),)
    for address in range(0x80379518, 0x80379718 + 1, 0x10)
}


def verify_vtables(layouts, dol, segments, symbols, covered, relocations, function_exports,
                   null_slots=frozenset()):
    methods = {symbol.address: name for name, symbol in symbols.items()
               if symbol.kind == 'function' and name in function_exports}
    regions = {}
    for label, entries in layouts.items():
        symbol = symbols[label]
        start, end = symbol.address, symbol.address + symbol.size
        segment = next((segment for segment in segments if not segment.executable
                        and segment.contains(start, symbol.size)), None)
        if not segment or not any(lo <= start and end <= hi for lo, hi in covered):
            raise ValueError(f'{label}: vtable lacks verified DTK coverage')
        expected = set()
        tables = {}
        for address, count in entries:
            if not start <= address or address + 8 + count * 4 > end:
                raise ValueError(f'{label}: vtable outside its DOL symbol at 0x{address:08X}')
            slots = range(address + 8, address + 8 + count * 4, 4)
            targets = []
            for slot in slots:
                target = relocations.get(slot)
                if slot in null_slots:
                    # A pure virtual slot holds a null word and has no relocation.
                    if slot in expected or target is not None or struct.unpack_from(
                            '>I', dol, segment.offset + slot - segment.address)[0]:
                        raise ValueError(f'{label}: slot 0x{slot:08X} is not empty')
                    targets.append(None)
                    continue
                if slot in expected or target not in methods:
                    raise ValueError(f'{label}: no native method for slot 0x{slot:08X}')
                targets.append(methods[target])
            expected.update(slots)
            tables[address] = targets
        for address in range(start, end, 4):
            if address in expected:
                continue
            offset = segment.offset + address - segment.address
            if address in relocations or struct.unpack_from('>I', dol, offset)[0]:
                raise ValueError(f'{label}: unexpected word outside virtual slots at 0x{address:08X}')
        regions[label] = tables
    return regions


def range_vtables(dol, segments, symbols, covered, relocations, function_exports):
    for label, ((address, _),) in RANGE_LAYOUTS.items():
        symbol = symbols[label]
        if (symbol.address, symbol.size, symbol.section, symbol.kind) != (address, 16, '.data', 'object'):
            raise ValueError(f'{label}: unexpected range functor vtable symbol')
    regions = verify_vtables(RANGE_LAYOUTS, dol, segments, symbols, covered, relocations, function_exports)
    return {label: next(iter(tables.values())) for label, tables in regions.items()}
