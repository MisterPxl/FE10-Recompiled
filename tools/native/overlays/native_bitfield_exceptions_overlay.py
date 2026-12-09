"""The exceptions to the bit-field overlay (tools/native/overlays/native_bitfield_overlay.py), for the Windows x64 port.

The overlay B reverses the bit-fields of every storage unit, so that the numeric value of each unit is the one of the
console (docs/porting-notes.md, sections 8.2 and 8.3). It cannot help where the bytes, not the numeric value of a unit, are the contract:

  * `WStr`: a `u32` unit of 8 bits followed by `u8 inl[3]`. clang's Microsoft layout makes it 24 bytes with `inl`
    at 4 (and clang ignores GCC's `__attribute__((gcc_struct))`). Redeclaring the first byte as `u8 heap : 1;
    u8 len7 : 7;` gives the 16 bytes of the console with `inl` at 1 on both MS and non-MS layouts, and lets
    overlay B reverse `heap` and `len7` so `heap` sits at byte 0 bit 7 (`0x80`). The compiled size and offset
    checks next to each declaration fail the build if another overlay changes it.
  * The small string flag (MSL `basic_string`, `Talk`, widgets, menu records). On the console the flag "long"
    is the top bit of the FIRST BYTE of the object, whichever view reads it: the `u8` view `isLong:1, size:7`, the
    `u32` view `isLong:1, pad:31`, or a numeric `word >> 31` (big-endian word: byte 0). The `u8` views are exact
    after the overlay B. The `u32` views and the shifts are not: a little-endian `word >> 31` reads bit 7 of byte 3.
    This overlay redeclares the `u32` views byte by byte (a `u8 isLong:1` first, the capacity of the long form in
    the 31 other bits of the word kept by `strCap`/`strSetCap`) and rewrites each `>> 31` of a string word as
    `*(u8*)&word >> 7`, so that every reader and writer agrees on byte 0, bit 7, which is also what the console
    writes into a save or a file.

The same text edits apply to the workshop fallbacks that share the string objects (`native_fallbacks.py`:
`bitfield_exception_fallback_sources`).

Every edit is a whole line replaced under `#if TARGET_PC` with the original in the `#else` branch, like the other
overlays. An edit that no longer applies stops the overlay and names the file.
"""

from pathlib import Path
import re
from typing import Callable

GAME: Path = Path('src/game')
GUARD: str = '#if TARGET_PC\n'

WSTR_OLD: str = ('struct WStr {\n'
                 '    u32 heap : 1;\n'
                 '    u32 len7 : 7;\n'
                 '    u8 inl[3];\n'
                 '    int len;\n'
                 '    char* ptr;\n'
                 '};\n')
WSTR_NEW: str = ('/* u8 bit-field unit: 16 bytes with inl at byte 1 on both MS and non-MS layouts (u32 makes 24 on MS); '
                 'overlay B then reverses len7/heap so heap is byte 0 bit 7. */\n'
                 'struct WStr {\n'
                 '    u8 heap : 1;\n'
                 '    u8 len7 : 7;\n'
                 '    u8 inl[3];\n'
                 '    int len;\n'
                 '    char* ptr;\n'
                 '};\n'
                 'typedef char WStrSize[sizeof(WStr) == 16 ? 1 : -1];\n'
                 'typedef char WStrBuffer[__builtin_offsetof(WStr, inl) == 1 ? 1 : -1];\n'
                 'typedef char WStrPointer[__builtin_offsetof(WStr, ptr) == 8 ? 1 : -1];\n')
WSTR_SOURCES: tuple[Path, ...] = (GAME / 'rF_8017F400/fn_801D5914.cpp', GAME / 'rR_80175E5C/fn_801D41FC.cpp')

# The capacity (31 bits) of the long form lived in the same u32 as the flag. It now follows the flag byte.
CAPACITY_HELPERS: str = (
    'static inline u32 strCap(const Str* s) {\n'
    '    return (u32)s->l.capLo | ((u32)s->l.capHi[0] << 7) | ((u32)s->l.capHi[1] << 15) | ((u32)s->l.capHi[2] << 23);\n'
    '}\n'
    'static inline void strSetCap(Str* s, u32 c) {\n'
    '    s->l.capLo = (u8)(c & 0x7F);\n'
    '    s->l.capHi[0] = (u8)(c >> 7);\n'
    '    s->l.capHi[1] = (u8)(c >> 15);\n'
    '    s->l.capHi[2] = (u8)(c >> 23);\n'
    '}\n')
# Records with a `u32` view of the first word. The whole record is replaced under the guard (the overlay B reads a
# record as a unit: a guard inside it would hide the declaration from the reversal).
# (path, record name, text of the view, new text of the view, helpers appended after the record).
RecordEdit = tuple[Path, str, str, str, str]
MSL_VIEW: tuple[str, str] = ('u32 isLong : 1; u32 pad : 31;', 'u8 isLong : 1; u8 pad : 7; u8 padb[3];')
MSL_VIEW_LINES: tuple[str, str] = ('u32 isLong : 1;\n            u32 pad : 31;',
                                   'u8 isLong : 1;\n            u8 pad : 7;\n            u8 padb[3];')
SSO_VIEW: tuple[str, str] = ('u32 isLong : 1;\n    u32 pad : 31;', 'u8 isLong : 1;\n    u8 pad : 7;\n    u8 padb[3];')
STR_VIEW: tuple[str, str] = ('u32 lng : 1; u32 cap : 31;', 'u8 lng : 1; u8 capLo : 7; u8 capHi[3];')
RECORD_EDITS: tuple[RecordEdit, ...] = (
    (GAME / 'rH_80112B48/fn_80128AA0.cpp', 'MslString', *MSL_VIEW, ''),
    (GAME / 'rI_801DD7D4/fn_80216A8C.cpp', 'MslString', *MSL_VIEW, ''),
    (GAME / 'rS_8023FD30/fn_80244470.cpp', 'MslString', *MSL_VIEW_LINES, ''),
    *((GAME / f'rA_800068A0/fn_{name}.cpp', 'SsoStr', *SSO_VIEW, '')
      for name in ('80023360', '800235B8', '800244C4', '80024EFC')),
    (GAME / 'rA_800068A0/fn_800235B8.cpp', 'Str', *STR_VIEW, ''),
    (GAME / 'rA_800068A0/fn_800244C4.cpp', 'Str', *STR_VIEW, ''),
    (GAME / 'rA_800068A0/fn_80024EFC.cpp', 'Str', *STR_VIEW, CAPACITY_HELPERS),
)

# One line, replaced by `new` when it contains `old`: (path, old text, new text, number of lines).
LineEdit = tuple[Path, str, str, int]

# `word >> 31` on the first word of a string object: the "long" flag, byte 0 bit 7 on the console.
FIRST_BYTE_FLAG: tuple[LineEdit, ...] = (
    (GAME / 'rF_8017F400/fn_801D5914.cpp', 'F(w, u32, 0x40) >> 31', 'F(w, u8, 0x40) >> 7', 3),
    (GAME / 'rR_80175E5C/fn_801D41FC.cpp', 'F(w, u32, 0x40) >> 31', 'F(w, u8, 0x40) >> 7', 2),
    (GAME / 'rL_80133EB4/fn_80148B90.cpp', 't->str0 >> 31', '*(u8*)&t->str0 >> 7', 1),
    (GAME / 'rL_80133EB4/fn_80148B90.cpp', 'lbl_804181AC.str0 >> 31', '*(u8*)&lbl_804181AC.str0 >> 7', 2),
    (GAME / 'rL_80133EB4/fn_80148634.cpp', 't->str0 >> 31', '*(u8*)&t->str0 >> 7', 1),
    (GAME / 'rL_80133EB4/fn_80148634.cpp', 'lbl_804181AC.str0 >> 31', '*(u8*)&lbl_804181AC.str0 >> 7', 3),
    (GAME / 'rL_80133EB4/fn_8014B650.cpp', 't->str0 >> 31', '*(u8*)&t->str0 >> 7', 1),
    (GAME / 'rL_80133EB4/fn_8014C2AC.cpp', 't->str0 >> 31', '*(u8*)&t->str0 >> 7', 3),
    (GAME / 'rL_80133EB4/fn_8014C2AC.cpp', 'lbl_804181AC.str0 >> 31', '*(u8*)&lbl_804181AC.str0 >> 7', 1),
    (GAME / 'rN_8025EEF0/fn_8027163C.cpp', 't->s0 >> 31', '*(u8*)&t->s0 >> 7', 2),
    (GAME / 'rN_8025EEF0/fn_8026FB6C.cpp', '*(u32*)(p + 0x14) >> 31', '*(const u8*)(p + 0x14) >> 7', 1),
    (GAME / 'rF_8017F400/fn_801D5BB0.cpp', 's->w >> 31', '*(const u8*)&s->w >> 7', 1),
    (GAME / 'rI_801DD7D4/fn_801E10E4.cpp', 's->w >> 31', '*(const u8*)&s->w >> 7', 1),
    (GAME / 'rI_801DD7D4/fn_801E10E4.cpp', '(w >> 31)', '(*(const u8*)&w >> 7)', 2),
    (GAME / 'rI_801DD7D4/fn_80226BF0.cpp', '(u32)*(int*)(o + 0x44) >> 31', '*(const u8*)(o + 0x44) >> 7', 1),
    (GAME / 'rI_801DD7D4/fn_80225DB4.cpp', 's->a44 >> 31', '*(const u8*)&s->a44 >> 7', 1),
    (GAME / 'rI_801DD7D4/fn_802307F4.cpp', 's->a44 >> 31', '*(const u8*)&s->a44 >> 7', 1),
    (GAME / 'rI_801DD7D4/fn_8022DE0C.cpp', 'o->x44.u >> 31', '*(const u8*)&o->x44.u >> 7', 1),
    # native_call_overlay.py turned the shift into word0 & 1, the bit clang gives the flag before the overlay B.
    (GAME / 'rS_8023FD30/fn_8024BCAC.cpp', 'd->s60.word0 & 1', 'd->s60.word0 & 0x80', 1),
)

# Capacity of the long form in fn_80024EFC (the only reader and writer of `cap` among the compiled sources).
CAPACITY_LINES: tuple[LineEdit, ...] = (
    (GAME / 'rA_800068A0/fn_80024EFC.cpp', 's->l.cap;', 'strCap(s);', 1),
    (GAME / 'rA_800068A0/fn_80024EFC.cpp', 's->l.cap = newcap;', 'strSetCap(s, newcap);', 1),
)


def pc(old: str, new: str) -> str:
    """The new text in a `#if TARGET_PC` block, the original in the `#else` branch. Both end with a newline."""
    return f'{GUARD}{new}#else\n{old}#endif\n'


def replace_lines(text: str, old: str, new: str, expected: int, where: str) -> str:
    """Every line that contains `old` is replaced by the guarded pair of the line with `new`."""
    out: list[str] = []
    found: int = 0
    for line in text.splitlines(keepends=True):
        if old in line:
            if line.rstrip('\r\n').endswith('\\'):
                raise SystemExit(f'{where}: {old!r} is on a macro continuation line')
            if not line.endswith('\n'):
                line += '\n'
            out.append(pc(line, line.replace(old, new)))
            found += 1
        else:
            out.append(line)
    if found != expected:
        raise SystemExit(f'{where}: expected {expected} line(s) with {old!r}, found {found}')
    return ''.join(out)


def replace_block(text: str, old: str, new: str, where: str) -> str:
    if text.count(old) != 1:
        raise SystemExit(f'{where}: expected one occurrence of {old.splitlines()[0]!r}, found {text.count(old)}')
    return text.replace(old, pc(old, new))


def record_text(text: str, name: str, where: str) -> str:
    """The text of `struct name { ... };` (and its line break), found by balancing the braces."""
    head: str = f'struct {name} {{'
    if text.count(head) != 1:
        raise SystemExit(f'{where}: expected one {head!r}, found {text.count(head)}')
    start: int = text.index(head)
    depth: int = 0
    for index in range(start, len(text)):
        if text[index] == '{':
            depth += 1
        elif text[index] == '}':
            depth -= 1
            if depth == 0:
                end: int = text.index('\n', index) + 1
                if text[index + 1] != ';':
                    raise SystemExit(f'{where}: {head!r} is not closed by a semicolon')
                return text[start:end]
    raise SystemExit(f'{where}: {head!r} is not closed')


def replace_record(text: str, name: str, old_view: str, new_view: str, helpers: str, where: str) -> str:
    old: str = record_text(text, name, where)
    if old.count(old_view) != 1:
        raise SystemExit(f'{where}: expected one {old_view!r} in struct {name}, found {old.count(old_view)}')
    return text.replace(old, pc(old, old.replace(old_view, new_view) + helpers))


def bitfield_exception_edits(tree: Path, edits: dict[Path, str]) -> None:
    """Applies the exceptions to the sources of the tree, on top of the text of the other overlays."""

    def current(path: Path) -> str:
        source: str | None = edits.get(path)
        return source if source is not None else (tree / path).read_text(encoding='utf-8')

    def lines(edit: LineEdit) -> None:
        path, old, new, expected = edit
        edits[path] = replace_lines(current(path), old, new, expected, path.as_posix())

    def block(path: Path, old: str, new: str) -> None:
        edits[path] = replace_block(current(path), old, new, path.as_posix())

    for path in WSTR_SOURCES:
        block(path, WSTR_OLD, WSTR_NEW)
    for path, name, old_view, new_view, helpers in RECORD_EDITS:
        edits[path] = replace_record(current(path), name, old_view, new_view, helpers, path.as_posix())
    for edit in CAPACITY_LINES:
        lines(edit)
    for edit in FIRST_BYTE_FLAG:
        lines(edit)


# ------------------------------------------------------------------------------------------ fallbacks

SSO_STRING_OLD: str = ('typedef struct SsoString {\n'
                       '    unsigned int heap : 1;\n'
                       '    unsigned int cap : 31;\n'
                       '    unsigned int size;\n'
                       '    char *ptr;\n'
                       '} SsoString;\n')
SSO_STRING_NEW: str = ('typedef struct SsoString {\n'
                       '    unsigned char heap : 1;\n'
                       '    unsigned char capLo : 7;\n'
                       '    unsigned char capHi[3];\n'
                       '    unsigned int size;\n'
                       '    char *ptr;\n'
                       '} SsoString;\n'
                       'static inline unsigned int ssoCap(const SsoString *s) {\n'
                       '    return (unsigned int)s->capLo | ((unsigned int)s->capHi[0] << 7) |\n'
                       '           ((unsigned int)s->capHi[1] << 15) | ((unsigned int)s->capHi[2] << 23);\n'
                       '}\n'
                       'static inline void ssoSetCap(SsoString *s, unsigned int c) {\n'
                       '    s->capLo = (unsigned char)(c & 0x7F);\n'
                       '    s->capHi[0] = (unsigned char)(c >> 7);\n'
                       '    s->capHi[1] = (unsigned char)(c >> 15);\n'
                       '    s->capHi[2] = (unsigned char)(c >> 23);\n'
                       '}\n')


def sso_string_fallback(source: str) -> str:
    """Workshop fn_800250B0 (string append): the long form as a flag byte, then the capacity."""
    where: str = 'fallback fn_800250B0'
    source = replace_block(source, SSO_STRING_OLD, SSO_STRING_NEW, where)
    source = replace_lines(source, 'cap = str->cap;', 'cap = ssoCap(str);', 1, where)
    return replace_lines(source, 'str->cap = newcap;', 'ssoSetCap(str, newcap);', 1, where)


def msl_string_fallback(source: str) -> str:
    """Fallback fn_8024044C: the `u32` view of the string at +0x60 of the name tables."""
    return replace_record(source, 'MslString', MSL_VIEW[0], MSL_VIEW[1], '', 'fallback fn_8024044C')


def shift_fallback(old: str, new: str, count: int, name: str) -> Callable[[str], str]:
    return lambda source: replace_lines(source, old, new, count, f'fallback {name}')


def bitfield_exception_fallback_sources() -> dict[str, Callable[[str], str]]:
    """Function name -> text edit, for the fallback batch (`native_edits` of native_fallbacks.py)."""
    return {
        'fn_800250B0': sso_string_fallback,
        'fn_8024044C': msl_string_fallback,
        'fn_80128FFC': shift_fallback('*(unsigned int *)str >> 31', '*(unsigned char *)str >> 7', 2, 'fn_80128FFC'),
        'fn_8022FD08': shift_fallback('s->a44 >> 31', '*(const u8*)&s->a44 >> 7', 1, 'fn_8022FD08'),
    }
