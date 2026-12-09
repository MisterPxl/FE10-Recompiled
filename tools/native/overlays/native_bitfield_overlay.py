"""Reverse the bit-field order of every storage unit, for the Windows x64 port (decision "bit-fields: B").

CodeWarrior (the console compiler) allocates the bit-fields of a storage unit from its most significant bit; clang
for x86-64 allocates them from the least significant bit.  A bit-field declared in the game source therefore sits at
the mirror position in the port, and every numeric access to the same bytes (masks, shifts, the words written into
the save file) sees other bits.  This overlay rewrites, under `#if TARGET_PC`, the declaration of every run of
bit-fields so that clang gives the same *numeric value of each storage unit* as CodeWarrior: the fields of a unit
are declared in the reverse order, and a unit that is not full gets a leading unnamed field.  The original
declaration stays in the `#else` branch, so the reference build is unchanged.

Nothing is listed by name.  The detection is a scan of the source text (comments, strings and preprocessor lines are
masked; the records and their members are read from the braces, the sizes of the types from the typedefs and records
of the file and of the headers it includes), applied to

  * the game and library sources of the tree (`bitfield_edits`, called by native_port_overlay.py, last), and
  * every source of the fallback batch (`bitfield_fallback_source`, called by native_fallbacks.py).

so a structure that is decompiled tomorrow is covered without touching this tool.  The scan is only the writer: the
result is verified by clang itself (tools/native/checks/check_native_bitfields.py compiles each rewritten record once with the
console compiler and once with the port's clang and compares the numeric value of each unit; tools/native/inventories/bitfield_inventory.py,
run on the rewritten sources, counts what is not covered).

Allocation rule of CodeWarrior GC/3.0a5.2, measured with the compiler itself (docs/porting-notes.md, section 8.1, and
the probes of tools/native/checks/check_native_bitfields.py): one continuous bit cursor; a bit-field never crosses an aligned unit
of its declared type (it then starts the next unit); an ordinary member starts at the next byte, aligned for its own
type, so it *shares* the unit of the preceding bit-fields; a field of another type continues the same cursor.
clang's Microsoft layout (the default of x86_64-w64-windows-gnu) instead starts a new unit at each change of type
and never lets an ordinary member share a unit.  What the rewrite can guarantee is therefore:

  * every run of bit-fields starts on a boundary of its unit type (the cursor is known and aligned);
  * inside a run all the fields have the same size (a change of type is only accepted after a full unit and on an
    aligned boundary of the new type);
  * what follows a partly filled last unit (an ordinary member or the end of the record) lands at the same offset
    whether the unit is counted up to its used bits (console) or up to its full size (the port).

Anything else is refused with the reason, left unchanged and listed (`Refusal`, `LAST_REPORT`, the report of the
command line).  The two `WStr` structures (a `u32` unit of 8 bits followed by `u8 inl[3]`) are refused by that
rule: they are the business of the `gcc_struct` fix, not of this overlay.  The conversions of data that C code reads
straight from the disk are not in this overlay either.

Command line: python tools/native/overlays/native_bitfield_overlay.py --report <directory> [--tree <tree>] [--fallbacks <batch>]
writes the list of rewritten and refused records without modifying anything.
"""

import argparse
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import re
import sys
from typing import Iterable

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import _paths  # noqa: E402,F401
from _paths import remap_moved_tool_paths  # noqa: E402


ROOT: Path = Path(__file__).resolve().parents[3]
TREE: Path = ROOT / '.local/retarget/rd-rev1'
# The sources the port compiles: the game, and the library units of native_audio_sdk_overlay / native_nw4r_overlay.
SOURCE_DIRECTORIES: tuple[str, ...] = ('src/game', 'lib/ogws')
SKIPPED_DIRECTORIES: frozenset[str] = frozenset({'equiv'})  # never compiled (native_compile_public.source_jobs)
SOURCE_SUFFIXES: frozenset[str] = frozenset({'.h', '.hpp', '.c', '.cpp', '.cp', '.inc', '.hh'})
CANDIDATE: re.Pattern[str] = re.compile(r'\w\s*:\s*(?:0[xX][0-9A-Fa-f]+|\d+)[uUlL]*\s*[;,]|\w\s*:\s*[A-Za-z_]\w*\s*;')
GUARD: str = '#if TARGET_PC'

Layout = tuple[int, int]  # (size, alignment) in bytes
Types = dict[str, Layout]

# Console layouts (CodeWarrior, -enum int, 32-bit pointers); the alignment of a scalar is its size.
BUILTIN_TYPES: Types = {name: (size, size) for name, size in {
    'u8': 1, 's8': 1, 'u16': 2, 's16': 2, 'u32': 4, 's32': 4, 'u64': 8, 's64': 8, 'f32': 4, 'f64': 8,
    'vu8': 1, 'vs8': 1, 'vu16': 2, 'vs16': 2, 'vu32': 4, 'vs32': 4, 'vu64': 8, 'vs64': 8, 'vf32': 4, 'vf64': 8,
    'uint8_t': 1, 'int8_t': 1, 'uint16_t': 2, 'int16_t': 2, 'uint32_t': 4, 'int32_t': 4, 'uint64_t': 8,
    'int64_t': 8, 'size_t': 4, 'ptrdiff_t': 4, 'wchar_t': 2, 'bool': 1, 'BOOL': 4, 'float': 4, 'double': 8,
    'intptr_t': 4, 'uintptr_t': 4,
}.items()}
POINTER: Layout = (4, 4)
QUALIFIERS: frozenset[str] = frozenset({'const', 'volatile', 'register', 'mutable', 'inline', 'extern', 'static'})
SKIPPED_STATEMENTS: re.Pattern[str] = re.compile(r'^(?:typedef|using|friend|template|namespace|static)\b')
INTEGER_KEYWORDS: frozenset[str] = frozenset({'unsigned', 'signed', 'int', 'char', 'short', 'long'})
RECORD_HEAD: re.Pattern[str] = re.compile(
    r'\s*(?:__attribute__\s*\(\(.*?\)\)\s*)*(?P<name>[A-Za-z_]\w*)?\s*(?::(?!:)(?P<bases>[^{};]*))?\{', re.DOTALL)
EVENT: re.Pattern[str] = re.compile(r'\btypedef\b[^;{}]*;|\b(?:struct|union|class|enum)\b')
NESTED_KEYWORD: re.Pattern[str] = re.compile(r'\b(struct|union|class|enum)\b')
FUNCTION_POINTER: re.Pattern[str] = re.compile(r'\(\s*\*+\s*(\w*)\s*\)\s*\(')
ACCESS_LABEL: re.Pattern[str] = re.compile(r'^\s*(?:public|private|protected)\s*:(?!:)')
INCLUDE: re.Pattern[str] = re.compile(r'#\s*include\s*[<"]([^>"]+)[>"]')
CONSTANT: re.Pattern[str] = re.compile(r'[\s0-9a-fA-FxX+\-*/()<>&|%uUlL]+')


# ---------------------------------------------------------------- masking

def mask_source(text: str) -> tuple[str, list[tuple[int, int]]]:
    """Comments, strings, character literals and preprocessor lines replaced by spaces (same length, same
    newlines), and the spans of the preprocessor directives."""
    out: list[str] = list(text)
    directives: list[tuple[int, int]] = []
    length: int = len(text)
    index: int = 0
    at_line_start: bool = True

    def blank(start: int, end: int) -> None:
        for position in range(start, end):
            if out[position] != '\n':
                out[position] = ' '

    while index < length:
        char: str = text[index]
        if char == '\n':
            at_line_start = True
            index += 1
            continue
        if char in ' \t\r':
            index += 1
            continue
        if at_line_start and char == '#':
            end: int = index
            while end < length:
                newline: int = text.find('\n', end)
                if newline < 0:
                    end = length
                    break
                # a directive continues over the lines that end with a backslash
                if text[end:newline].rstrip('\r').endswith('\\'):
                    end = newline + 1
                    continue
                end = newline
                break
            segment: str = text[index:end]
            if '/*' in segment and '*/' not in segment[segment.find('/*'):]:
                close: int = text.find('*/', index + segment.find('/*') + 2)
                end = length if close < 0 else close + 2
            directives.append((index, end))
            blank(index, end)
            index = end
            at_line_start = False
            continue
        at_line_start = False
        if text.startswith('//', index):
            end = text.find('\n', index)
            end = length if end < 0 else end
            blank(index, end)
            index = end
        elif text.startswith('/*', index):
            close = text.find('*/', index + 2)
            end = length if close < 0 else close + 2
            blank(index, end)
            index = end
        elif char in '"\'':
            end = index + 1
            while end < length and text[end] != char and text[end] != '\n':
                end += 2 if text[end] == '\\' else 1
            end = min(end + 1, length)
            blank(index, end)
            index = end
        else:
            index += 1
    return ''.join(out), directives


def matching_brace(masked: str, opening: int) -> int:
    """Index of the `}` that closes the `{` at `opening`, or -1."""
    depth: int = 0
    for index in range(opening, len(masked)):
        char: str = masked[index]
        if char == '{':
            depth += 1
        elif char == '}':
            depth -= 1
            if depth == 0:
                return index
    return -1


def line_of(text: str, offset: int) -> int:
    return text.count('\n', 0, offset) + 1


# ---------------------------------------------------------------- model

@dataclass
class BitField:
    type_text: str
    size: int  # bytes of the declared type
    name: str  # empty for an unnamed field
    width: int


@dataclass
class Item:
    """A statement of a record body that matters for the layout."""
    kind: str  # 'bits' or 'plain'
    start: int  # offset of the first character in the text
    end: int  # offset after the `;`
    bits: list[BitField] = field(default_factory=list)
    size: int | None = None  # plain: bytes (None: unknown)
    align: int | None = None
    why_unknown: str = ''


@dataclass
class Unit:
    """One storage unit: its type, its fields in declaration order and the bits they use."""
    type_text: str
    size: int
    fields: list[BitField] = field(default_factory=list)
    used: int = 0
    zero_width_after: bool = False  # a `T : 0` follows
    offset: int = 0  # byte offset of the unit from the start of its record (both compilers)


@dataclass
class Refusal:
    label: str  # file (or fallback source name)
    line: int
    record: str
    reason: str

    def text(self) -> str:
        return f'{self.label}:{self.line}: {self.record or "(anonymous)"}: {self.reason}'


@dataclass
class Run:
    """A contiguous run of bit-field statements of one record and how it is rewritten."""
    item_start: int
    item_end: int
    fields: list[BitField]
    units: list[Unit]
    in_union: bool
    replacement: str = ''
    original: str = ''


@dataclass
class RecordInfo:
    label: str
    line: int
    name: str
    tag: str
    items: list[Item]
    runs: list[Run] = field(default_factory=list)
    refusal: str = ''
    start: int = 0  # offset of the `struct` keyword
    opening: int = 0
    closing: int = 0


def eval_constant(text: str) -> int | None:
    """An integer constant expression made of literals and arithmetic only."""
    stripped: str = text.strip()
    if not stripped or CONSTANT.fullmatch(stripped) is None:
        return None
    expression: str = re.sub(r'(?<=[0-9A-Fa-fxX])[uUlL]+\b', '', stripped).replace('/', '//')
    try:
        value = eval(expression, {'__builtins__': {}}, {})  # noqa: S307 - digits and operators only
    except (SyntaxError, ValueError, TypeError, ZeroDivisionError, NameError):
        return None
    return value if isinstance(value, int) and value >= 0 else None


def type_layout(tokens: list[str], types: Types) -> Layout | None:
    """Console (size, alignment) of a type written with these tokens, None when unknown."""
    words: list[str] = [t for t in tokens if t not in QUALIFIERS]
    if not words:
        return None
    if words[0] in ('struct', 'union', 'class'):
        return types.get(words[1]) if len(words) == 2 else None
    if words[0] == 'enum':
        return types.get(words[1], (4, 4)) if len(words) == 2 else (4, 4)
    integer: list[str] = [w for w in words if w not in ('unsigned', 'signed')]
    if all(w in INTEGER_KEYWORDS for w in integer):
        if 'char' in integer:
            return 1, 1
        if 'short' in integer:
            return 2, 2
        if integer.count('long') >= 2:
            return 8, 8
        return 4, 4
    if len(integer) == 1:
        name: str = integer[0]
        return types.get(name) or BUILTIN_TYPES.get(name)
    return None


def split_top(text: str, separator: str) -> list[str]:
    parts: list[str] = []
    depth: int = 0
    current: list[str] = []
    for char in text:
        if char in '([{':
            depth += 1
        elif char in ')]}':
            depth -= 1
        if char == separator and depth == 0:
            parts.append(''.join(current))
            current = []
        else:
            current.append(char)
    parts.append(''.join(current))
    return parts


def parse_bit_statement(statement: str, types: Types) -> list[BitField] | str | None:
    """The fields of a bit-field statement, None when it is not one, a message when it is one that cannot be read."""
    depth: int = 0
    colon: int = -1
    for index, char in enumerate(statement):
        if char in '([':
            depth += 1
        elif char in ')]':
            depth -= 1
        elif char == ':' and depth == 0 and statement[index - 1:index] != ':' and statement[index + 1:index + 2] != ':':
            colon = index
            break
    if colon < 0:
        return None
    if '(' in statement[:colon] or '=' in statement[:colon] or '{' in statement[:colon]:
        return None
    tokens: list[str] = statement[:colon].replace('*', ' * ').split()
    if not tokens or '*' in tokens:
        return None
    name: str = ''
    type_tokens: list[str] = tokens
    if len(tokens) >= 2 and tokens[-1] not in INTEGER_KEYWORDS and type_layout(tokens[:-1], types) is not None:
        name, type_tokens = tokens[-1], tokens[:-1]
    layout: Layout | None = type_layout(type_tokens, types)
    if layout is None:
        return f'unknown bit-field type {" ".join(type_tokens)!r}'
    type_text: str = ' '.join(t for t in type_tokens if t not in QUALIFIERS)
    pieces: list[str] = split_top(statement[colon + 1:], ',')
    fields: list[BitField] = []
    width: int | None = eval_constant(pieces[0])
    if width is None:
        return f'non-literal width "{pieces[0].strip()}"'
    fields.append(BitField(type_text, layout[0], name, width))
    for piece in pieces[1:]:
        match = re.fullmatch(r'\s*(\w*)\s*:\s*(.+?)\s*', piece, re.DOTALL)
        if match is None:
            return f'unreadable declarator "{piece.strip()}"'
        width = eval_constant(match.group(2))
        if width is None:
            return f'non-literal width "{match.group(2)}"'
        fields.append(BitField(type_text, layout[0], match.group(1), width))
    for bit_field in fields:
        if bit_field.width > 8 * layout[0]:
            return f'field "{bit_field.name}" wider than its type'
    return fields


def collapse_braces(statement: str) -> str:
    """The statement with the content of its balanced braces removed."""
    out: list[str] = []
    depth: int = 0
    for char in statement:
        if char == '{':
            if depth == 0:
                out.append('{}')
            depth += 1
        elif char == '}':
            depth -= 1
        elif depth == 0:
            out.append(char)
    return ''.join(out)


def declarators_layout(base: Layout | None, base_name: str, declarators: list[str]) -> tuple[Layout | None, str]:
    """(size, alignment) of the storage taken by the declarators of one statement, in order."""
    total: int = 0
    align: int = 1
    for declarator in declarators:
        sub = re.fullmatch(r'\s*(?P<ptr>[\s*&]*)\s*(?P<name>\w+)\s*(?P<dims>(?:\[[^\]]*\]\s*)*)(?:=.*)?',
                           declarator, re.DOTALL)
        if sub is None:
            return None, f'unreadable declarator "{declarator.strip()[:40]}"'
        unit: Layout | None = POINTER if sub.group('ptr').strip() else base
        if unit is None:
            return None, f'type of unknown size "{base_name}"'
        count: int = 1
        for dimension in re.findall(r'\[([^\]]*)\]', sub.group('dims')):
            value: int | None = eval_constant(dimension)
            if value is None:
                return None, f'array with non-literal dimension "[{dimension.strip()}]"'
            count *= value
        total = alignup(total, unit[1]) + unit[0] * count
        align = max(align, unit[1])
    return (total, align), ''


def parse_plain_statement(statement: str, types: Types, nested: Layout | None) -> tuple[Layout | None, str]:
    """((size, alignment), reason when unknown) of the storage of an ordinary member statement; (0, 0) when none."""
    text: str = collapse_braces(statement).strip()
    if not text or SKIPPED_STATEMENTS.match(text):
        return (0, 0), ''
    record = re.match(r'((?:const|volatile)\s+)*(struct|union|class|enum)\s*([A-Za-z_]\w*)?\s*(?:__attribute__\s*\(\(.*?\)\)\s*)?'
                      r'\{\}\s*(.*)$', text, re.DOTALL)
    if record is not None:
        keyword, tag, rest = record.group(2), record.group(3) or '', record.group(4)
        base: Layout | None = (4, 4) if keyword == 'enum' else nested
        if not rest.strip():
            if tag:
                return (0, 0), ''  # a type definition, no member
            return (base, '') if base is not None else (None, 'anonymous member of unknown size')
        return declarators_layout(base, f'{keyword} {tag}'.strip(), split_top(rest, ','))
    if re.match(r'(struct|union|class|enum)\s+\w+\s*$', text):
        return (0, 0), ''  # a forward declaration
    if '(' in text:
        pointer = FUNCTION_POINTER.search(text)
        if pointer is not None:
            return (POINTER, '') if '[' not in text else (None, 'array of function pointers')
        return (0, 0), ''  # a member function, a constructor, a declaration
    declarators: list[str] = split_top(text, ',')
    first: str = declarators[0].split('=')[0]
    match = re.fullmatch(r'\s*(?P<type>[\w\s:]+?)\s*(?P<rest>[\s*&]*\s*\w+\s*(?:\[[^\]]*\]\s*)*)', first)
    if match is None:
        return None, f'unreadable declaration "{text[:50]}"'
    type_tokens: list[str] = match.group('type').split()
    if not type_tokens:
        return (0, 0), ''
    base = type_layout(type_tokens, types)
    declarators[0] = match.group('rest')
    return declarators_layout(base, ' '.join(type_tokens), declarators)


class Reader:
    """Reads the members of record bodies of one source, with the types known so far."""

    def __init__(self, masked: str, types: Types) -> None:
        self.masked: str = masked
        self.types: Types = types

    def items(self, start: int, end: int, problems: list[str]) -> list[Item]:
        masked: str = self.masked
        items: list[Item] = []
        index: int = start
        statement_start: int = start
        nested: Layout | None = None
        while index < end:
            char: str = masked[index]
            if char == ';':
                statement: str = masked[statement_start:index]
                clean: str = ACCESS_LABEL.sub('', statement)
                lead: int = len(statement) - len(statement.lstrip())
                first: int = statement_start + lead
                parsed = parse_bit_statement(clean, self.types)
                if isinstance(parsed, str):
                    problems.append(parsed)
                elif parsed is not None:
                    items.append(Item('bits', first, index + 1, bits=parsed))
                else:
                    layout, why = parse_plain_statement(clean, self.types, nested)
                    if layout is None:
                        items.append(Item('plain', first, index + 1, None, None, why))
                    elif layout != (0, 0):
                        items.append(Item('plain', first, index + 1, size=layout[0], align=layout[1]))
                nested = None
                statement_start = index + 1
                index += 1
            elif char == '{':
                close: int = matching_brace(masked, index)
                if close < 0 or close >= end:
                    problems.append('unbalanced braces')
                    return items
                keyword = NESTED_KEYWORD.search(masked[statement_start:index])
                if keyword is not None:
                    nested = self.record_layout(keyword.group(1), index, close) if keyword.group(1) != 'enum' else (4, 4)
                    index = close + 1  # its declarators follow, up to the `;`
                else:
                    index = close + 1  # a member function body or an initialiser
                    tail: int = index
                    while tail < end and masked[tail] in ' \t\r\n':
                        tail += 1
                    if tail < end and masked[tail] == ';':
                        index = tail
                    else:
                        statement_start = index
            else:
                index += 1
        return items

    def record_layout(self, tag: str, opening: int, closing: int) -> Layout | None:
        problems: list[str] = []
        return layout_of(self.items(opening + 1, closing, problems), tag == 'union') if not problems else None


# ---------------------------------------------------------------- layout

def alignup(value: int, alignment: int) -> int:
    return -(-value // alignment) * alignment


def cw_place(fields: list[BitField], cursor: int) -> int:
    """Where CodeWarrior's cursor (in bits) stands after these fields."""
    for bit_field in fields:
        bits: int = 8 * bit_field.size
        if bit_field.width == 0:
            cursor = alignup(cursor, bits)
        else:
            if cursor % bits + bit_field.width > bits:
                cursor = alignup(cursor, bits)
            cursor += bit_field.width
    return cursor


def layout_of(items: list[Item], in_union: bool) -> Layout | None:
    """Console (size, alignment) of a record, None when a member is unknown."""
    cursor: int = 0
    align: int = 1
    widest: int = 0
    for item in items:
        if item.kind == 'plain':
            if item.size is None or item.align is None:
                return None
            align = max(align, item.align)
            if in_union:
                widest = max(widest, item.size)
            else:
                cursor = (alignup(alignup(cursor, 8) // 8, item.align) + item.size) * 8
        else:
            for bit_field in item.bits:
                align = max(align, bit_field.size)
                widest = max(widest, bit_field.size)
            if not in_union:
                cursor = cw_place(item.bits, cursor)
    size: int = widest if in_union else alignup(cursor, 8) // 8
    return alignup(max(size, 1) if in_union else size, align), align


def allocate(fields: list[BitField], cursor: int, port: int) -> tuple[list[Unit], int, int] | str:
    """CodeWarrior's units for a run starting at bit `cursor` (and the port's, counted per whole unit).

    Returns the units, the console cursor and the port cursor after the run, or the reason why the rewrite cannot
    guarantee the layout."""
    units: list[Unit] = []
    current: Unit | None = None
    for bit_field in fields:
        bits: int = 8 * bit_field.size
        if bit_field.width == 0:
            if current is not None:
                current.zero_width_after = True
            elif not units:
                units.append(Unit(bit_field.type_text, bit_field.size, [], 0, True))
            cursor = alignup(cursor, bits)
            port = max(port, cursor)
            current = None
            continue
        if current is not None and current.size != bit_field.size:
            if current.used != 8 * current.size:
                return (f'mixed types in one run ("{current.type_text}" then "{bit_field.type_text}")'
                        f' without a complete unit: the field shares the console unit')
            current = None
        if current is not None and current.used + bit_field.width > bits:
            current = None  # does not fit: the next unit
            cursor = alignup(cursor, bits)
        if current is None:
            if cursor % bits != 0:
                if not units:
                    return (f'the run starts at bit {cursor}, outside a {bits}-bit unit: the field shares '
                            f'the unit of the preceding member')
                return (f'the {bits}-bit unit starts at bit {cursor}, off its boundary (type change '
                        f'after a narrower unit)')
            current = Unit(bit_field.type_text, bit_field.size, offset=cursor // 8)
            units.append(current)
            port = cursor + bits
        current.fields.append(bit_field)
        current.used += bit_field.width
        cursor += bit_field.width
    return units, cursor, port


def unit_text(unit: Unit) -> str:
    """The declaration of one unit for the port: leading padding, then the fields in reverse order."""
    bits: int = 8 * unit.size
    parts: list[str] = []
    if unit.used < bits and unit.fields:
        parts.append(f'{unit.type_text} : {bits - unit.used};')
    for bit_field in reversed(unit.fields):
        parts.append(f'{unit.type_text} {bit_field.name} : {bit_field.width};'.replace('  ', ' '))
    if unit.zero_width_after:
        parts.append(f'{unit.type_text} : 0;')
    return ' '.join(parts)


def plan_record(info: RecordInfo, in_union: bool) -> None:
    """Fill `info.runs` or `info.refusal`."""
    items: list[Item] = info.items
    cursor: int = 0
    port: int = 0
    known: bool = True
    alignment: int = 1
    index: int = 0
    while index < len(items):
        item: Item = items[index]
        if item.kind == 'plain':
            if in_union:
                index += 1
                continue
            if item.size is None or item.align is None:
                if cursor != port:
                    info.refusal = (f'member of unknown size after a partial unit ({item.why_unknown}): '
                                    f'its offset cannot be guaranteed')
                    return
                known = False
                index += 1
                continue
            alignment = max(alignment, item.align)
            if known:
                console: int = alignup(alignup(cursor, 8) // 8, item.align)
                host: int = alignup(alignup(port, 8) // 8, item.align)
                if console != host:
                    info.refusal = (f'an ordinary member follows a partial unit and the console places it at '
                                    f'byte {console} against {host} in the port: it shares the unit')
                    return
                cursor = port = (console + item.size) * 8
            index += 1
            continue
        last: int = index  # a run of consecutive bit-field statements
        while last + 1 < len(items) and items[last + 1].kind == 'bits':
            last += 1
        fields: list[BitField] = [f for it in items[index:last + 1] for f in it.bits]
        for bit_field in fields:
            alignment = max(alignment, bit_field.size)
        if in_union:
            units: list[Unit] = [Unit(f.type_text, f.size, [f], f.width) for f in fields]
            info.runs.append(Run(items[index].start, items[last].end, fields, units, True))
        else:
            if not known:
                info.refusal = ('the run starts after a member of unknown size: its offset in the unit '
                                'cannot be guaranteed')
                return
            result = allocate(fields, cursor, port)
            if isinstance(result, str):
                info.refusal = result
                return
            units, cursor, port = result
            info.runs.append(Run(items[index].start, items[last].end, fields, units, False))
        index = last + 1
    if not in_union and known:  # the end of the record: both counts round up to the alignment of the record
        console = alignup(alignup(cursor, 8) // 8, alignment)
        host = alignup(alignup(port, 8) // 8, alignment)
        if console != host:
            info.refusal = f'the structure size differs: {console} bytes on the console, {host} in the port'
    elif not in_union and cursor != port:
        info.refusal = 'the end of the structure follows a member of unknown size after a partial unit'


def run_replacement(run: Run) -> str:
    """The `#if TARGET_PC` text that replaces the original statements of the run."""
    if run.in_union:
        parts: list[str] = []
        for unit in run.units:
            bit_field: BitField = unit.fields[0]
            bits: int = 8 * unit.size
            if bit_field.width == 0:
                continue
            if bit_field.width == bits:
                parts.append(f'{unit.type_text} {bit_field.name} : {bit_field.width};'.replace('  ', ' '))
            else:
                parts.append(f'struct {{ {unit.type_text} : {bits - bit_field.width}; '
                             f'{unit.type_text} {bit_field.name} : {bit_field.width}; }};'.replace('  ', ' '))
        return '\n'.join(parts)
    return '\n'.join(unit_text(unit) for unit in run.units)


# ---------------------------------------------------------------- types of a file and of its includes

class Resolver:
    """Types (typedefs and records) visible from a source: its own definitions and those of its includes."""

    def __init__(self, tree: Path | None) -> None:
        self.tree: Path | None = tree
        self.cache: dict[Path, Types] = {}
        self.busy: set[Path] = set()
        self.libraries: list[Path] | None = None

    def search_directories(self, directory: Path | None) -> list[Path]:
        found: list[Path] = [directory] if directory is not None else []
        if self.tree is not None:
            found += [self.tree / 'src', self.tree]
            if directory is not None:
                for parent in directory.parents:
                    if parent.name == 'include' or parent == self.tree:
                        found.append(parent)
                        if parent == self.tree:
                            break
            found += self.library_directories()
        return found

    def library_directories(self) -> list[Path]:
        """The -I directories of the build (compile_commands.json) and the extra ones of nw4r, searched last."""
        if self.libraries is None:
            found: dict[Path, None] = {}
            assert self.tree is not None
            commands: Path = self.tree / 'compile_commands.json'
            if commands.is_file():
                for flag in re.findall(r'"-I([^"]+)"', commands.read_text(encoding='utf-8', errors='replace')):
                    if (self.tree / flag).is_dir():
                        found[(self.tree / flag).resolve()] = None
            try:
                from native_nw4r_overlay import nw4r_include_flags
                for flag in nw4r_include_flags(self.tree):
                    if flag != '-idirafter' and (self.tree / flag).is_dir():
                        found[(self.tree / flag).resolve()] = None
            except ImportError:
                pass
            self.libraries = list(found)
        return self.libraries

    def resolve(self, name: str, directory: Path | None) -> Path | None:
        for base in self.search_directories(directory):
            candidate: Path = base / name
            if candidate.is_file():
                return candidate.resolve()
        return None

    def included_types(self, text: str, directives: list[tuple[int, int]], directory: Path | None) -> Types:
        types: Types = {}
        for start, end in directives:
            match = INCLUDE.match(text[start:end])
            if match is None:
                continue
            path: Path | None = self.resolve(match.group(1), directory)
            if path is not None:
                types.update(self.file_types(path))
        return types

    def closure(self, text: str, directory: Path | None) -> set[Path]:
        """Every file that the text includes, directly or not (files of the tree and of the include paths)."""
        _, directives = mask_source(text)
        found: set[Path] = set()
        todo: list[tuple[str, Path | None]] = [
            (m.group(1), directory) for s, e in directives if (m := INCLUDE.match(text[s:e])) is not None]
        while todo:
            name, base = todo.pop()
            path: Path | None = self.resolve(name, base)
            if path is None or path in found:
                continue
            found.add(path)
            inner: str = path.read_text(encoding='utf-8', errors='replace')
            _, inner_directives = mask_source(inner)
            todo += [(m.group(1), path.parent) for s, e in inner_directives
                     if (m := INCLUDE.match(inner[s:e])) is not None]
        return found

    def file_types(self, path: Path) -> Types:
        cached: Types | None = self.cache.get(path)
        if cached is not None:
            return cached
        if path in self.busy:
            return {}
        self.busy.add(path)
        try:
            text: str = path.read_text(encoding='utf-8', errors='replace')
            masked, directives = mask_source(text)
            types: Types = self.included_types(text, directives, path.parent)
            definitions(masked, types, None)
        finally:
            self.busy.discard(path)
        self.cache[path] = types
        return types


def register_typedef(statement: str, types: Types) -> None:
    text: str = statement.strip().rstrip(';')[len('typedef'):].strip()
    pointer = FUNCTION_POINTER.search(text)
    if pointer is not None:
        if pointer.group(1):
            types[pointer.group(1)] = POINTER
        return
    match = re.fullmatch(r'(?P<type>[\w\s:]+?)\s*(?P<rest>[\s*&]*\s*\w+\s*(?:\[[^\]]*\]\s*)*)', text)
    if match is None:
        return
    tokens: list[str] = match.group('type').split()
    layout, _ = declarators_layout(type_layout(tokens, types), ' '.join(tokens), [match.group('rest')])
    name = re.search(r'(\w+)\s*(?:\[[^\]]*\]\s*)*$', match.group('rest'))
    if layout is not None and name is not None and layout != (0, 0):
        types[name.group(1)] = layout


def definitions(masked: str, types: Types, sink: list[RecordInfo] | None, label: str = '', text: str = '') -> None:
    """Register the typedefs and records of a source in order; with a sink, also collect its records with
    bit-fields (planned)."""
    pack: bool = bool(text) and bool(re.search(r'#\s*pragma\s+(?:pack|options\s+align)', text))
    directives: list[tuple[int, int]] = mask_directives(text) if text else []
    reader: Reader = Reader(masked, types)
    position: int = 0
    while True:
        match = EVENT.search(masked, position)
        if match is None:
            return
        position = match.end()
        word: str = match.group(0)
        if word.startswith('typedef'):
            register_typedef(word, types)
            continue
        head = RECORD_HEAD.match(masked, match.end())
        if head is None:
            continue
        opening: int = head.end() - 1
        closing: int = matching_brace(masked, opening)
        if closing < 0:
            continue
        typedef: bool = masked[:match.start()].rstrip().endswith('typedef')
        names: list[str] = [head.group('name')] if head.group('name') else []
        after = re.match(r'\s*(?:__attribute__\s*\(\(.*?\)\)\s*)?\**\s*(\w+)\s*[;,\[]', masked[closing + 1:closing + 120])
        if typedef and after is not None:
            names.append(after.group(1))
        problems: list[str] = []
        if word == 'enum':
            for name in names:
                types[name] = (4, 4)
            position = closing + 1
            continue
        items: list[Item] = reader.items(opening + 1, closing, problems)
        layout: Layout | None = None if problems else layout_of(items, word == 'union')
        if layout is not None:
            for name in names:
                types[name] = layout
        position = opening + 1  # nested records are found by this scan itself
        if sink is None or not any(item.kind == 'bits' for item in items):
            continue
        info = RecordInfo(label, line_of(text, match.start()), after.group(1) if after and not names else
                          (names[0] if names else ''), word, items, start=match.start(), opening=opening,
                          closing=closing)
        sink.append(info)
        body_directives: list[tuple[int, int]] = [d for d in directives if opening < d[0] < closing]
        bases: str = (head.group('bases') or '').strip()
        if problems:
            info.refusal = problems[0]
        elif bases:
            info.refusal = f'derived class ": {bases}": the size of the base is unknown'
        elif re.search(r'\bvirtual\b', masked[opening:closing]):
            info.refusal = 'polymorphic class: the virtual table pointer precedes the fields'
        elif pack:
            info.refusal = 'the file changes the alignment (#pragma pack or align options)'
        elif body_directives:
            info.refusal = 'preprocessor directive in the body of the structure'
        elif re.search(r'__attribute__|__declspec|\bpacked\b', masked[match.start():opening + 1]):
            info.refusal = 'structure attribute (packed, gcc_struct...): layout imposed elsewhere'
        else:
            plan_record(info, word == 'union')
            if not info.refusal:
                for run in info.runs:
                    if [d for d in directives if run.item_start < d[0] < run.item_end]:
                        info.refusal = 'preprocessor directive inside the run of fields'
                    statements: int = len([s for s in masked[run.item_start:run.item_end].split(';') if s.strip()])
                    declared: int = sum(len(it.bits) and 1 for it in items
                                        if it.kind == 'bits' and run.item_start <= it.start < run.item_end)
                    if statements != declared:
                        info.refusal = 'statement interleaved between bit-fields'
                    run.replacement = run_replacement(run)
                    run.original = text[run.item_start:run.item_end]
        if info.refusal:
            info.runs = []


def mask_directives(text: str) -> list[tuple[int, int]]:
    return mask_source(text)[1]


def analyse_text(text: str, label: str, resolver: Resolver, directory: Path | None) -> list[RecordInfo]:
    """Every record with bit-fields of a source, planned (rewritten or refused)."""
    masked, directives = mask_source(text)
    if not CANDIDATE.search(masked):
        return []
    types: Types = resolver.included_types(text, directives, directory)
    records: list[RecordInfo] = []
    definitions(masked, types, records, label, text)
    return records


def rewrite_text(text: str, label: str, resolver: Resolver, directory: Path | None) -> tuple[str, list[RecordInfo]]:
    records: list[RecordInfo] = analyse_text(text, label, resolver, directory)
    spans: list[tuple[int, int, str]] = []
    for record in records:
        for run in record.runs:
            spans.append((run.item_start, run.item_end,
                          f'\n{GUARD}\n{run.replacement}\n#else\n{text[run.item_start:run.item_end]}\n#endif\n'))
    if not spans:
        return text, records
    spans.sort()
    out: list[str] = []
    last: int = 0
    for start, end, replacement in spans:
        out.append(text[last:start])
        out.append(replacement)  # the directives start their own lines
        last = end
    out.append(text[last:])
    return ''.join(out), records


# ---------------------------------------------------------------- the two entry points

@dataclass
class Report:
    rewritten: list[tuple[str, int, str, int, int]] = field(default_factory=list)  # label, line, name, runs, units
    refused: list[Refusal] = field(default_factory=list)
    files: int = 0
    scanned: int = 0
    records: list[RecordInfo] = field(default_factory=list)
    edited: set[str] = field(default_factory=set)  # tree-relative paths of the files that were rewritten

    def add(self, label: str, records: Iterable[RecordInfo]) -> None:
        for record in records:
            self.records.append(record)
            if record.refusal:
                self.refused.append(Refusal(label, record.line, record.name, record.refusal))
            else:
                self.rewritten.append((label, record.line, record.name, len(record.runs),
                                       sum(len(run.units) for run in record.runs)))


LAST_REPORT: list[Report] = []
FALLBACK_RESOLVERS: dict[Path | None, Resolver] = {}


INCLUDE_LINE: re.Pattern[str] = re.compile(r'^[ \t]*#[ \t]*include[ \t]*[<"]([^>"]+)[>"]', re.MULTILINE)


def compiled_files(tree: Path, resolver: Resolver, edits: dict[Path, str]) -> list[Path]:
    """The files the port compiles or includes: the game sources, the library units of the audio SDK and nw4r, and
    every file of the tree that they include, directly or not (the headers of lib/ come in through their includes, so
    a library header that no compiled source reads is left alone)."""
    from native_audio_sdk_overlay import AUDIO_SDK_UNITS
    from native_nw4r_overlay import NW4R_UNIT_PREFIXES
    roots: list[Path] = []
    for current, folders, names in os.walk(tree / 'src/game'):
        folders[:] = [f for f in folders if f not in SKIPPED_DIRECTORIES]
        roots += [Path(current) / n for n in sorted(names) if Path(n).suffix in SOURCE_SUFFIXES]
    roots += [tree / unit for unit in AUDIO_SDK_UNITS]
    for prefix in NW4R_UNIT_PREFIXES:
        roots += sorted(p for p in (tree / prefix).rglob('*') if p.suffix in SOURCE_SUFFIXES)
    seen: dict[Path, None] = {}
    todo: list[Path] = [p.resolve() for p in roots if p.is_file()]
    while todo:
        path: Path = todo.pop()
        if path in seen or not path.is_relative_to(tree.resolve()):
            continue
        seen[path] = None
        relative: Path = path.relative_to(tree.resolve())
        text: str | None = edits.get(relative)
        if text is None:
            text = path.read_text(encoding='utf-8', errors='replace')
        for name in INCLUDE_LINE.findall(text):
            found: Path | None = resolver.resolve(name, path.parent)
            if found is not None and found not in seen:
                todo.append(found)
    resolved_tree: Path = tree.resolve()
    return sorted((resolved_tree / p.relative_to(resolved_tree) for p in seen), key=lambda p: p.as_posix())


def bitfield_edits(tree: Path, edits: dict[Path, str]) -> Report:
    """Rewrite, in `edits`, every source of the tree that declares bit-fields.  The edits already made by the other
    overlays are the starting text, so this overlay is applied last; the sizes of the types come from the files of
    the tree."""
    report: Report = Report()
    resolved_tree: Path = tree.resolve()
    resolver: Resolver = Resolver(resolved_tree)
    for path in compiled_files(resolved_tree, resolver, edits):
        relative: Path = path.relative_to(resolved_tree)
        text: str | None = edits.get(relative)
        if text is None:
            text = path.read_text(encoding='utf-8', errors='replace')
        report.scanned += 1
        if not CANDIDATE.search(text):
            continue
        updated, records = rewrite_text(text, relative.as_posix(), resolver, path.parent.resolve())
        report.add(relative.as_posix(), records)
        if updated != text:
            edits[relative] = updated
            report.files += 1
            report.edited.add(relative.as_posix())
    LAST_REPORT[:] = [report]
    if report.refused:
        print(f'native_bitfield_overlay: {len(report.refused)} bit-field structure(s) NOT rewritten '
              f'(the console layout is not guaranteed):', file=sys.stderr)
        for refusal in report.refused:
            print('  ' + refusal.text(), file=sys.stderr)
    return report


def bitfield_fallback_source(
    content: str,
    label: str = '',
    tree: Path | None = None,
    directory: Path | None = None,
) -> str:
    """The same rewrite for the source of one fallback function (its declarations are in the text)."""
    if not CANDIDATE.search(content):
        return content
    key: Path | None = tree.resolve() if tree is not None and tree.is_dir() else (
        TREE.resolve() if tree is None and TREE.is_dir() else None
    )
    resolver: Resolver | None = FALLBACK_RESOLVERS.get(key)
    if resolver is None:
        resolver = Resolver(key)
        FALLBACK_RESOLVERS[key] = resolver
    updated, records = rewrite_text(content, label, resolver, directory)
    for record in records:
        if record.refusal:
            print(f'native_bitfield_overlay: fallback {label}:{record.line}: {record.name or "(anonymous)"} not rewritten: '
                  f'{record.refusal}', file=sys.stderr)
    return updated


# ---------------------------------------------------------------- command line

def write_report(directory: Path, name: str, report: Report) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f'{name}-rewritten.tsv').write_text(
        'file\tline\trecord\truns\tunits\n' + ''.join('\t'.join(map(str, row)) + '\n' for row in report.rewritten),
        encoding='utf-8')
    (directory / f'{name}-refused.tsv').write_text(
        'file\tline\trecord\treason\n' + ''.join(f'{r.label}\t{r.line}\t{r.record}\t{r.reason}\n'
                                                  for r in report.refused), encoding='utf-8')


def derive_lot(source_lot: Path, lot: Path, overlay: Path, tree: Path) -> int:
    """Derive a fallback lot whose sources get the same rewrite.  A source is recompiled (with the native overlay of
    the source compile, which carries the rewritten headers) when it declares bit-fields itself or includes a header
    that the overlay rewrote; the other objects are kept."""
    from native_gx_fallbacks import copy_lot
    from native_resource_fallbacks import defined_symbols, native_command

    import subprocess
    if lot.exists():
        raise SystemExit(f'{lot} already exists, use a fresh lot name')
    if not lot.is_relative_to(ROOT / '.local/native-fallbacks'):
        raise SystemExit('--lot must be under .local/native-fallbacks')
    edits: dict[Path, str] = {}
    report: Report = bitfield_edits(tree, edits)
    edited: set[Path] = {(tree / relative).resolve() for relative in report.edited}
    resolver: Resolver = Resolver(tree)
    copy_lot(source_lot, lot)
    manifest: list[dict] = json.loads((lot / 'manifest.json').read_text(encoding='utf-8'))
    commands: list[dict] = json.loads((lot / 'compile_commands.json').read_text(encoding='utf-8'))
    rows: list[dict] = []
    for entry in manifest:
        if entry.get('status') != 'ok':
            continue
        name: str = entry['name']
        source: Path = Path(entry['source'])
        text: str = source.read_text(encoding='utf-8')
        updated: str = bitfield_fallback_source(text, name)
        original_directory: Path = Path(entry['original']).parent if entry.get('original') else source.parent
        dependencies: list[str] = sorted(path.relative_to(tree).as_posix()
                                         for path in resolver.closure(text, original_directory) & edited)
        if updated == text and not dependencies:
            continue
        patched: Path = source if source.is_relative_to(lot / 'src/native') else (
            lot / 'src/native' / source.relative_to(lot / 'src'))
        patched.parent.mkdir(parents=True, exist_ok=True)
        patched.write_text(updated, encoding='utf-8', newline='\n')
        command: list[str] = remap_moved_tool_paths(entry['command'])
        if '-ivfsoverlay' in command:
            # A command inherited from an earlier lot points at that lot's overlay, which knows nothing of the
            # rewritten declarations: aim it at the current overlay.
            command[command.index('-ivfsoverlay') + 1] = str(overlay)
        else:
            command = native_command(command, patched, overlay)
        command = [str(patched) if part == str(source) else part for part in command]
        result = subprocess.run(command, capture_output=True, text=True, encoding='utf-8', errors='replace')
        Path(entry['log']).write_text(result.stdout + result.stderr, encoding='utf-8')
        exports: dict[str, str] = defined_symbols(Path(entry['object'])) if result.returncode == 0 else {}
        ok: bool = exports.get(name) in ('T', 'W')
        for unit in commands:
            if unit['file'] == str(source):
                unit.update(file=str(patched), arguments=command)
        entry.update(source=str(patched), command=command, status='ok' if ok else 'compile_error')
        rows.append({'name': name, 'own_rewrite': updated != text, 'rewritten_headers': dependencies,
                     'compile': result.returncode, 'exported': exports.get(name)})
        if result.returncode:
            print(result.stdout + result.stderr)
    (lot / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    (lot / 'compile_commands.json').write_text(json.dumps(commands, indent=2) + '\n', encoding='utf-8')
    (lot / 'bitfields.json').write_text(json.dumps({'source_lot': source_lot.name, 'lot': lot.name,
                                                    'native_port_overlay': str(overlay), 'recompiled': rows},
                                                   indent=2) + '\n', encoding='utf-8')
    print(f'{len(rows)} fallback(s) recompiled, '
          f'{sum(row["own_rewrite"] for row in rows)} with their own bit-fields, '
          f'{sum(bool(row["rewritten_headers"]) for row in rows)} through a rewritten header')
    return 0 if all(row['compile'] == 0 and row['exported'] in ('T', 'W') for row in rows) else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, default=TREE)
    parser.add_argument('--fallbacks', type=Path, help='fallback batch directory (its src/ is scanned)')
    parser.add_argument('--report', type=Path)
    parser.add_argument('--source-lot', type=Path, help='derive a new lot from this one (with --lot and --overlay)')
    parser.add_argument('--lot', type=Path, help='new lot directory (must not exist)')
    parser.add_argument('--native-port-overlay', type=Path, help='native-overlay.json of the native source compile')
    arguments = parser.parse_args()
    tree: Path = arguments.tree.resolve()
    if arguments.source_lot:
        if not (arguments.lot and arguments.native_port_overlay):
            parser.error('--source-lot needs --lot and --native-port-overlay')
        return derive_lot(arguments.source_lot.resolve(), arguments.lot.resolve(),
                          arguments.native_port_overlay.resolve(strict=True), tree)
    if arguments.report is None:
        parser.error('--report is required')
    report: Report = bitfield_edits(tree, {})
    fallback_report: Report = Report()
    if arguments.fallbacks:
        resolver: Resolver = Resolver(tree)
        for path in sorted((arguments.fallbacks / 'src').rglob('*')):
            if path.suffix in SOURCE_SUFFIXES and path.is_file():
                text: str = path.read_text(encoding='utf-8', errors='replace')
                fallback_report.scanned += 1
                if CANDIDATE.search(text):
                    fallback_report.add('fallback:' + path.name, analyse_text(text, path.name, resolver, None))
    write_report(arguments.report, 'tree', report)
    write_report(arguments.report, 'fallbacks', fallback_report)
    summary: dict[str, object] = {
        'tree': {'scanned': report.scanned, 'files_rewritten': report.files, 'records_rewritten': len(report.rewritten),
                 'records_refused': len(report.refused)},
        'fallbacks': {'scanned': fallback_report.scanned, 'records_rewritten': len(fallback_report.rewritten),
                      'records_refused': len(fallback_report.refused)},
    }
    (arguments.report / 'summary.json').write_text(json.dumps(summary, indent=1) + '\n', encoding='utf-8')
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
