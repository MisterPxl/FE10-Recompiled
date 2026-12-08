"""Verify byte-preserving interior views of the DOL storage."""

import csv


# The native readers use these exact widths and contain no endian-sensitive fields.
# Each entry names the parent address, the displacements and the Clang layout.
BYTE_VIEWS = (
    (0x804CD7F0, range(1, 8), 1, 'i8'),
    (0x804CDB0C, range(1, 3), 1, 'i8'),
    (0x804CDE4C, range(1, 12), 1, 'i8'),
    (0x804CE470, range(4, 40, 4), 4, '%struct.TrailColor = type { i8, i8, i8, i8 }'),
    (0x804CE63C, range(8, 32, 8), 8, '[8 x i8]'),
    (0x804CF7FF, range(1, 9), 1, 'i8'),
)
BYTE_ALIASES = {
    f'lbl_{address + displacement:08X}': (f'lbl_{address:08X}', displacement, width, llvm_type)
    for address, displacements, width, llvm_type in BYTE_VIEWS
    for displacement in displacements
}


def alias_candidates(inventory):
    with inventory.open(encoding='utf-8', newline='') as stream:
        rows = [row for row in csv.DictReader(stream, delimiter='\t')
                if row['nouveau_lien'] == '1' and row['label'] in BYTE_ALIASES]
    candidates = {row['label']: row for row in rows}
    if len(candidates) != len(rows):
        raise ValueError(f'{inventory}: repeated DOL byte alias')
    return candidates


def plan_aliases(candidates, layouts, byte_storage, symbols):
    if candidates.keys() != layouts.keys():
        raise ValueError('The measured aliases differ from the DOL inventory')
    result = {}
    for name, row in sorted(candidates.items()):
        parent, displacement, width, llvm_type = BYTE_ALIASES[name]
        if parent not in byte_storage:
            raise ValueError(f'{name}: missing byte storage for {parent}')
        loaded_size, parent_alignment, file_offset = byte_storage[parent]
        symbol = symbols[parent]
        if (row['classe'] != 'alias_sans_taille' or row['symbole_englobant'] != parent
                or (name in symbols and symbols[name].size)
                or int(row['adresse_wii'], 16) != symbol.address + displacement
                or int(row['offset_dol'], 16) != file_offset + displacement):
            raise ValueError(f'{name}: inconsistent interior alias evidence')
        # A view must be inside the original symbol, even when its native allocation is larger.
        if displacement + width > min(loaded_size, symbol.size):
            raise ValueError(f'{name}: byte view extends beyond {parent}')
        views = layouts[name]
        if not views or any(size != width or kind != llvm_type or alignment <= 0
                            or parent_alignment % alignment or displacement % alignment
                            for _, size, alignment, kind in views):
            raise ValueError(f'{name}: incompatible native byte-view declaration')
        result[name] = parent, displacement, width
    return result
