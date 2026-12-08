"""Emit the DOL tables that hold only function pointers (allocator hooks, dispatch tables)."""

import csv
from pathlib import Path
import struct


def code_pointer_tables(inventory: Path, dol, segments, symbols, covered, relocations, function_exports,
                        excluded=frozenset()):
    """Return label -> one function name (or None for a zero word) per Wii word.

    A table is taken when the inventory classes it as code addresses, every word is zero or the
    relocation of a function that exists natively, and it does not open with the two null words of a
    CodeWarrior virtual table (those are the virtual tables, staged with their own layout). The
    entries are native pointers, eight bytes each, so a table is read by index like on the console.
    """
    methods = {symbol.address: name for name, symbol in symbols.items()
               if symbol.kind == 'function' and name in function_exports}
    tables = {}
    with inventory.open(encoding='utf-8', newline='') as stream:
        rows = [row for row in csv.DictReader(stream, delimiter='\t')
                if row['nouveau_lien'] == '1' and row['classe'] == 'adresses_de_code'
                and row['section'] in ('.sdata', '.data', '.rodata') and row['label'] not in excluded]
    for row in rows:
        name = row['label']
        symbol = symbols[name]
        address, size = int(row['adresse_wii'], 16), int(row['taille_wii'])
        if (symbol.address, symbol.size, symbol.section) != (address, size, row['section']) or size % 4:
            raise ValueError(f'{name}: inconsistent DOL inventory')
        segment = next((segment for segment in segments if not segment.executable
                        and segment.contains(address, size)), None)
        if not segment or not any(lo <= address and address + size <= hi for lo, hi in covered):
            continue
        targets = []
        for slot in range(address, address + size, 4):
            word = struct.unpack_from('>I', dol, segment.offset + slot - segment.address)[0]
            target = relocations.get(slot)
            if target is None and word == 0:
                targets.append(None)
            elif target is not None and word == target and target in methods:
                targets.append(methods[target])
            else:
                targets = None
                break
        if targets and not any(targets[:2]) and len(targets) >= 2:
            continue
        if targets and any(targets):
            tables[name] = targets
    return tables
