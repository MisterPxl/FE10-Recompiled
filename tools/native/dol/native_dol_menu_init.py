"""Adapt the pooled menu initializer to separately allocated native objects."""

import re


MENU_OBJECTS = {
    offset: f'lbl_{0x803CAA20 + offset:08X}'
    for offset in (*range(0, 0xB4, 12), 0xE8, 0xF4, 0x100, 0x10C)
}
ZERO_LAYOUTS = {name: 24 for name in MENU_OBJECTS.values()} | {
    'lbl_803CAAC8': 48,
    'lbl_804CB3B0': 16,
}

# Each entry is a source address and the number of item pointers before the null.
MENU_SUBLISTS = {
    0x8037B360: 5, 0x8037B378: 7, 0x8037B398: 2, 0x8037B3A4: 2, 0x8037B3B0: 2,
    0x8037B3C0: 7, 0x8037B3E0: 7, 0x8037B400: 8, 0x8037B468: 9,
}


def menu_init_fallback(source: str) -> str:
    declarations = ['#include "native_dol_menu_init.h"',
                    'extern void *lbl_8037B268[], *lbl_8037B2FC[];']
    declarations.extend(f'extern Fe10MenuInitEntry {name};' for name in MENU_OBJECTS.values()
                        if name != 'lbl_803CAAC8')
    declarations.append('extern Fe10MenuInitRegistered lbl_803CAAC8;')
    old_declarations = {
        'extern char lbl_803CAA20[];': '\n'.join(declarations),
        'extern char lbl_8037B268[];': '',
        'extern char lbl_804CA0C8[];': 'extern void *lbl_804CA0C8[];',
        'extern void *lbl_804CB3B0;': 'extern Fe10MenuInitRef lbl_804CB3B0;',
        'extern void *lbl_804CB3E8;': 'extern Fe10MenuInitItem lbl_804CB3E8;',
        '    char *names = lbl_8037B268;\n': '',
    }
    for old, new in old_declarations.items():
        if source.count(old) != 1:
            raise ValueError(f'fn_8004B870: expected {old!r}')
        source = source.replace(old, new)
    source = re.sub(r'^    char \*(?:objects|entry\d+) = lbl_803CAA20[^;]*;\n', '', source, flags=re.M)

    def store(match):
        prefix, entry, relative = match.groups()
        offset = int(relative or '0', 0)
        if prefix == 'objects':
            base = max(key for key in MENU_OBJECTS if key <= offset)
            offset -= base
        else:
            base = int(entry)
        field = {0: 'items', 4: 'vtable', 8: 'a', 10: 'b'}[offset]
        name = MENU_OBJECTS[base]
        owner = name + '.entry' if name == 'lbl_803CAAC8' else name
        return f'{owner}.{field} ='

    source, writes = re.subn(r'\*\((?:void \*\*|short \*)\)\((objects|entry(\d+))(?: \+ (\w+))?\) =', store, source)
    if writes != 63:
        raise ValueError(f'fn_8004B870: unexpected number of menu writes ({writes})')

    def list_view(match):
        offset = int(match[1] or '0', 0)
        if offset == 0:
            return 'lbl_8037B268'
        if offset in (0x94, 0xA0, 0xC0):
            return f'lbl_8037B2FC + {(offset - 0x94) // 4}'
        address = 0x8037B268 + offset
        if address not in MENU_SUBLISTS:
            raise ValueError(f'fn_8004B870: unknown menu list at {address:08X}')
        return f'fe10_dol_native_address(0x{address:08X}u)'

    source = re.sub(r'\bnames(?: \+ (0x[0-9a-f]+))?', list_view, source)
    source = source.replace('*((void **)&lbl_804CB3B0 + 1)', 'lbl_804CB3B0.vtable')
    source = source.replace('lbl_804CB3B0 =', 'lbl_804CB3B0.items =')
    source = source.replace('objects + 0xc0', '&lbl_803CAAE0').replace('objects + 0xb4', '&lbl_803CAAC8.registration')
    source = source.replace('void fn_80111B34(void *);', 'extern unsigned char lbl_803CAAE0[];\nvoid fn_80111B34(void *);')
    source = source.replace('lbl_804CB3E8 = 0x0;', 'lbl_804CB3E8.data = 0;')
    source = source.replace('*(unsigned char *)((char *)&lbl_804CB3E8 + 0x4)', 'lbl_804CB3E8.kind')
    source = source.replace('*(unsigned char *)((char *)&lbl_804CB3E8 + 0x5)', 'lbl_804CB3E8.flag')
    source = source.replace('*((unsigned char *)&lbl_804CB3E8 + 5)', 'lbl_804CB3E8.flag')
    source = source.replace('if (lbl_804CB3E8)', 'if (lbl_804CB3E8.data)')
    source = source.replace('(unsigned char *)lbl_804CB3E8 + 32', 'lbl_804CB3E8.data + 32')
    return source
