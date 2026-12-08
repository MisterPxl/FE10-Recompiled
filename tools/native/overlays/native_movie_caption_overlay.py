"""The caption table of the movies (CAPTION_DATA, from /Movie/caption_data.bin) read in its console layout.

docs/porting-notes.md, section 5.2 (`.bin` files with relocated pointers).

CapCreate, inlined in the four movie starters of rK_800CF8BC, looks the table up by name (fn_80076F54). The .bin
loader (fn_80075874) relocates the table in place but keeps its console layout: a big-endian count, then entries of
two big-endian 32-bit window addresses (name, list of strings). The port reads them through fe10_ld32/fe10_p32
instead of host pointers. CapMain::o3C keeps the address of the remaining console list; its readers
(fn_800D0EE0 and siblings) have no source yet and must read it the same way.
"""

from pathlib import Path

from native_call_overlay import Edit, GAME


MOVIES = GAME / 'rK_800CF8BC'
# Every file that inlines CapCreate; each one declares its own CapName.
CAPTION_SOURCES: tuple[str, ...] = ('fn_800D1818.cpp', 'fn_800D194C.cpp', 'fn_800D1D14.cpp', 'fn_800D1EDC.cpp')

CONSOLE_ENTRY = 'struct CapName {\n    const char* name;\n    const char** e;\n};\n'
NATIVE_ENTRY = (
    'struct CapName {\n'
    '    u8 name[4];\n'
    '    u8 e[4];\n'
    '};\n'
    'static inline const char* CapNameStr(const CapName* n) {\n'
    '    return (const char*)fe10_p32(fe10_ld32(n->name));\n'
    '}\n'
    'static inline const u8* CapNameList(const CapName* n) {\n'
    '    return (const u8*)fe10_p32(fe10_ld32(n->e));\n'
    '}\n'
    'static inline const char* CapNameAt(const CapName* n, u32 i) {\n'
    '    return (const char*)fe10_p32(fe10_ld32(CapNameList(n) + i * 4));\n'
    '}\n'
)

LINES: tuple[tuple[str, str], ...] = (
    ('        cnt = t[0];\n', '        cnt = fe10_ld32(t);\n'),
    ("        if (fn_80291C44(n->name, fn_80291314(s, '/') + 1) == 0) {\n",
     "        if (fn_80291C44(CapNameStr(n), fn_80291314(s, '/') + 1) == 0) {\n"),
    ('                fn_80290D04(c->o30, 0xFF, lbl_804CA48C, n->e[0], l, n->e[1]);\n',
     '                fn_80290D04(c->o30, 0xFF, lbl_804CA48C, CapNameAt(n, 0), l, CapNameAt(n, 1));\n'),
    ('                c->o3C = n->e + 2;\n', '                c->o3C = (void*)(CapNameList(n) + 2 * 4);\n'),
)


def pc(console: str, native: str) -> str:
    return f'#if TARGET_PC\n{native}#else\n{console}#endif\n'


def movie_caption_edits(edit: Edit) -> None:
    for name in CAPTION_SOURCES:
        path: Path = MOVIES / name
        edit(path, CONSOLE_ENTRY, pc(CONSOLE_ENTRY, NATIVE_ENTRY))
        for console, native in LINES:
            edit(path, console, pc(console, native))
