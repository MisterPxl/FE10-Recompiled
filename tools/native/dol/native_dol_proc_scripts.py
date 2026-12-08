"""Convert the Proc scripts of the DOL into native scripts.

A Proc script is a list of 32-bit words. Each command word is
``(argument << 16) | (length << 12) | (group << 8) | opcode``, followed by ``length - 1`` operand
words; a zero word ends the script. The dispatcher (fn_80085F0C) reads the group with ``& 7``. The native interpreter (native-port/proc_script.inc) reads a
native script as one pointer-sized slot per Wii word, so the conversion keeps the word order and
widens each slot: command words and numbers are zero-extended, a function address becomes the native
function, a string or object address becomes its native storage, and a script address becomes the
converted script.

The command table below says what each operand slot holds. It comes from the handlers of the base
commands (fn_8008580C.cpp and its neighbours) and of the group 1 commands (fe10_proc_group1_command).
A table is converted only when every word parses as a command of this table with its exact length,
every DOL relocation falls on an operand slot whose kind accepts it, and every target exists natively.
Anything else stays unconverted with a reason, so the table can be extended command by command.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections import defaultdict
import csv
from dataclasses import dataclass, field
from pathlib import Path
import struct

# Operand kinds, one per operand slot:
#   word    a number; a relocation there is refused
#   code    a function address, or zero
#   name    a string address (procedure names, sound names), or zero
#   script  a Proc script address, or zero
#   data    an object address resolved like the other DOL references, or zero
#   opaque  the handler ignores or does not tell; only a plain number is accepted
WORD, CODE, NAME, SCRIPT, DATA, OPAQUE = 'word', 'code', 'name', 'script', 'data', 'opaque'


@dataclass(frozen=True)
class Command:
    operands: tuple[str, ...]
    handler: str

    @property
    def length(self) -> int:
        return len(self.operands) + 1


COMMANDS: dict[tuple[int, int], Command] = {}


def command(group: int, opcode: int, handler: str, *operands: str) -> None:
    if (group, opcode) in COMMANDS:
        raise ValueError(f'Proc command {group}.{opcode} defined twice')
    COMMANDS[group, opcode] = Command(tuple(operands), handler)


# Group 0: baseCommands[] of fn_8008580C.cpp.
command(0, 0, 'fn_80085FC4')                    # end with a length
command(0, 1, 'fn_80086764')                    # label
command(0, 2, 'fn_80086784')                    # layer
command(0, 3, 'fn_800867A4', NAME)              # procedure name
command(0, 4, 'fn_800867C0', CODE)              # end callback
command(0, 5, 'fn_800867DC', CODE)              # idle callback
command(0, 6, 'fn_800867F8')
command(0, 7, 'fn_80086818')
command(0, 8, 'fn_8008707C')
command(0, 9, 'fn_80087858')
command(0, 10, 'fn_80087870')                   # sleep
command(0, 11, 'fn_800878AC')                   # halt
command(0, 12, 'fn_800878CC')                   # goto label
command(0, 13, 'fn_80087928')
command(0, 14, 'fn_800879A0', SCRIPT)           # jump to script
for _opcode, _handler in enumerate(('fn_800879C0', 'fn_800879F8', 'fn_80087AA0', 'fn_80087B48',
                                    'fn_80087B60', 'fn_80087B9C', 'fn_80087BF4', 'fn_80087C4C'), 15):
    command(0, _opcode, _handler, CODE)
command(0, 23, 'fn_80087C70', OPAQUE, CODE)
command(0, 24, 'fn_80087C94', CODE, WORD)
command(0, 25, 'fn_80087CB0', CODE, WORD)
command(0, 26, 'fn_80087CD8', CODE)             # loop callback
command(0, 27, 'fn_80087CF4')
for _opcode, _handler in enumerate(('fn_80087D14', 'fn_80087D5C', 'fn_80087DCC', 'fn_80087E1C',
                                    'fn_80087F78', 'fn_80088738'), 28):
    command(0, _opcode, _handler, SCRIPT)
command(0, 35, 'fn_80088800')
for _opcode, _handler in enumerate(('fn_80088838', 'fn_80088948', 'fn_800891E4'), 36):
    command(0, _opcode, _handler, NAME)
command(0, 39, 'fn_800892F4')
command(0, 40, 'fn_80089314')                   # sleep in milliseconds
# Group 1: fe10_proc_group1_command (group1Commands[] on the console).
command(1, 0, 'fn_800894B0', CODE, DATA)
command(1, 1, 'fn_80089558', OPAQUE)
command(1, 2, 'fn_8008956C', WORD)
command(1, 3, 'fn_800895D0', WORD)
command(1, 4, 'fn_8008961C')
command(1, 5, 'fn_80089668', NAME, WORD)
command(1, 6, 'fn_800896BC')
command(1, 7, 'fn_80089504', CODE)
command(1, 8, 'fn_800896F8')
for _opcode, _handler in enumerate(('fn_80089744', 'fn_800897AC', 'fn_80089814'), 9):
    command(1, _opcode, _handler, NAME)
command(1, 12, 'fn_8008987C', CODE)
# fn_800898B4 and fn_800898EC pass their operand, a string in GameController, to timers that ignore it.
command(1, 13, 'fn_800898B4', NAME)
command(1, 14, 'fn_800898EC', NAME)
for _opcode, _handler in enumerate(('fn_80089924', 'fn_80089970', 'fn_800899BC', 'fn_800899E8',
                                    'fn_80089A34', 'fn_80089A58'), 15):
    command(1, _opcode, _handler)
# Group 2: the twelve handlers of lbl_8037DD18, registered at run time by fn_80053DAC
# (fn_80089388(2, ...)), in rC2_8005259C/fn_800539F8.cpp.
for _opcode, _handler in enumerate(('fn_80053AEC', 'fn_80053B4C', 'fn_80053BA0', 'fn_80053BB4'), 0):
    command(2, _opcode, _handler)
command(2, 4, 'fn_80053BC8', CODE)
command(2, 5, 'fn_80053C30', NAME)
for _opcode, _handler in enumerate(('fn_80053CD4', 'fn_80053D24', 'fn_80053D38', 'fn_80053D4C'), 6):
    command(2, _opcode, _handler)
command(2, 10, 'fn_80053C80', NAME)
command(2, 11, 'fn_80053D60')
# Not converted: opcode 34 of group 0 (fn_800887F8) never advances, so its length is unknown.

SOURCE_SECTIONS = frozenset({'.data', '.sdata', '.rodata'})
ROOT_CLASSES = frozenset({'adresses_de_code', 'adresses_a_relocaliser'})


@dataclass(frozen=True)
class Slot:
    """One native slot: a number, a function, a DOL object address or a place in a converted script."""
    kind: str
    value: int = 0
    target: str = ''


@dataclass
class ProcScript:
    name: str
    address: int
    size: int
    commands: int
    slots: list[Slot]
    root: bool
    words: tuple[int, ...] = field(repr=False, default=())
    command_relocations: int = 0


def parse_commands(words: tuple[int, ...]) -> tuple[list[tuple[int, Command | None]], str]:
    """Split the words into (index, command) pairs; command None marks an end word."""
    result: list[tuple[int, Command | None]] = []
    index: int = 0
    while index < len(words):
        word: int = words[index]
        if word == 0:
            result.append((index, None))
            index += 1
            continue
        group, opcode, length = (word >> 8) & 7, word & 0xFF, (word >> 12) & 0xF
        found: Command | None = COMMANDS.get((group, opcode))
        if found is None:
            return result, f'commande_inconnue {group}.{opcode}'
        if length != found.length:
            return result, f'longueur_incoherente {group}.{opcode}:{length}'
        if index + length > len(words):
            return result, f'commande_tronquee {group}.{opcode}'
        result.append((index, found))
        index += length
    if not result or result[-1][1] is not None:
        return result, 'fin_absente'
    return result, ''


class ProcScriptConverter:
    """Recognize the DOL Proc scripts reachable from the labels the native link needs."""

    def __init__(self, dol: bytes, segments, symbols, covered, relocations, function_exports):
        self.dol = dol
        self.segments = segments
        self.symbols = symbols
        self.covered = covered
        self.relocations = relocations
        self.sites: list[int] = sorted(relocations)
        self.functions: dict[int, str] = {symbol.address: name for name, symbol in symbols.items()
                                          if symbol.kind == 'function' and name in function_exports}
        self.code_symbols: dict[int, str] = {symbol.address: name for name, symbol in symbols.items()
                                             if symbol.kind == 'function'}
        self.symbol_starts: frozenset[int] = frozenset(symbol.address for symbol in symbols.values())
        objects: dict[int, list[str]] = defaultdict(list)
        for name, symbol in sorted(symbols.items()):
            if symbol.kind == 'object' and symbol.size and symbol.section in SOURCE_SECTIONS:
                objects[symbol.address].append(name)
        self.objects = objects
        self.starts: list[int] = sorted(objects)
        self.scripts: dict[str, ProcScript] = {}
        self.rejected: dict[str, str] = {}
        self.candidates: set[str] = set()

    def reject(self, name: str, reason: str) -> None:
        del self.scripts[name]
        self.rejected[name] = reason

    def remaining(self) -> dict[str, str]:
        """The labels the link needs that look like scripts and stay Wii tables, with the reason."""
        return {name: reason for name, reason in sorted(self.rejected.items()) if name in self.candidates}

    def original(self, name: str) -> tuple[tuple[int, ...], dict[int, int]]:
        symbol = self.symbols[name]
        address, size = symbol.address, symbol.size
        if size % 4 or address % 4:
            raise ValueError('size_or_address_not_aligned')
        segment = next((s for s in self.segments if not s.executable and s.contains(address, size)), None)
        if not segment or not any(lo <= address and address + size <= hi for lo, hi in self.covered):
            raise ValueError('outside_verified_sections')
        offset = segment.offset + address - segment.address
        words = struct.unpack_from(f'>{size // 4}I', self.dol, offset)
        start, stop = bisect_left(self.sites, address - 3), bisect_left(self.sites, address + size)
        relative = {site - address: self.relocations[site] for site in self.sites[start:stop]}
        if any(site % 4 for site in relative):
            raise ValueError('relocation_not_aligned')
        return words, relative

    def containing_object(self, address: int) -> tuple[str, int] | None:
        index = bisect_right(self.starts, address) - 1
        if index < 0:
            return None
        start = self.starts[index]
        for name in self.objects[start]:
            if address - start < self.symbols[name].size:
                return name, address - start
        return None

    def convert(self, name: str, root: bool) -> ProcScript | None:
        """Convert one table, and the scripts it names, or record why it stays a Wii table."""
        if name in self.scripts:
            self.scripts[name].root |= root
            return self.scripts[name]
        if name in self.rejected:
            return None
        symbol = self.symbols[name]
        try:
            words, relative = self.original(name)
        except ValueError as exc:
            self.rejected[name] = str(exc)
            return None
        commands, problem = parse_commands(words)
        if problem:
            self.rejected[name] = problem
            return None
        script = ProcScript(name, symbol.address, symbol.size, sum(c is not None for _, c in commands),
                            [Slot(WORD, word) for word in words], root, words)
        operand_kinds: dict[int, str] = {}
        command_words: set[int] = set()
        for index, found in commands:
            if found:
                command_words.add(index)
                operand_kinds.update((index + 1 + i, kind) for i, kind in enumerate(found.operands))
        for site, target in sorted(relative.items()):
            kind = operand_kinds.get(site // 4)
            if site // 4 in command_words:
                # The interpreter reads a command word as a number whatever the split tool inferred:
                # 0x80071200 is group 2 opcode 0 with argument 0x8007, not a code address. A word
                # naming the start of a symbol, or a first word, means the table is not a script.
                if site == 0 or target in self.symbol_starts:
                    self.rejected[name] = f'address_in_command_word +0x{site:X}'
                    return None
                script.command_relocations += 1
                continue
            if kind is None:
                self.rejected[name] = f'relocation_outside_operand +0x{site:X}'
                return None
            if kind in (WORD, OPAQUE) or words[site // 4] != target:
                self.rejected[name] = f'unexpected_relocation {kind}+0x{site:X}'
                return None
        self.scripts[name] = script
        for slot, kind in sorted(operand_kinds.items()):
            word = words[slot]
            if slot * 4 not in relative:
                if kind in (CODE, NAME, SCRIPT, DATA) and word:
                    problem = f'address_without_relocation {kind}+0x{slot * 4:X}'
                    break
                continue
            if kind == CODE:
                function = self.functions.get(word)
                if not function:
                    problem = 'function_missing ' + self.code_symbols.get(word, f'0x{word:08X}')
                    break
                script.slots[slot] = Slot(CODE, word, function)
            elif kind == SCRIPT:
                place = self.containing_object(word)
                child = self.convert(place[0], False) if place else None
                if not child or place[1] // 4 not in {i for i, _ in parse_commands(child.words)[0]}:
                    problem = 'target_script_not_converted ' + (place[0] if place else f'0x{word:08X}')
                    break
                script.slots[slot] = Slot(SCRIPT, place[1] // 4, child.name)
            else:
                script.slots[slot] = Slot(kind, word)
        if problem:
            del self.scripts[name]
            self.rejected[name] = problem
            return None
        return script

    def data_targets(self) -> dict[int, bool]:
        """Addresses the relocation planner must resolve: address -> string table semantics."""
        return {slot.value: slot.kind == NAME for script in self.scripts.values()
                for slot in script.slots if slot.kind in (NAME, DATA)}

    def bind(self, bindings: dict[int, tuple[str, int]], defined: set[str]) -> None:
        """Drop the scripts whose data or child scripts have no native storage."""
        while True:
            dropped = False
            for name, script in tuple(self.scripts.items()):
                problem = ''
                for slot in script.slots:
                    if slot.kind in (NAME, DATA):
                        target = bindings.get(slot.value)
                        if not target or target[0] not in defined:
                            problem = f'target_not_adapted 0x{slot.value:08X}'
                            break
                    elif slot.kind == SCRIPT and slot.target not in self.scripts:
                        problem = 'target_script_not_converted ' + slot.target
                        break
                if problem:
                    self.reject(name, problem)
                    dropped = True
            if not dropped:
                return


def candidate_labels(inventory: Path, symbols, excluded: frozenset[str]) -> list[str]:
    with inventory.open(encoding='utf-8', newline='') as stream:
        rows = [row for row in csv.DictReader(stream, delimiter='\t')
                if row['nouveau_lien'] == '1' and row['classe'] in ROOT_CLASSES
                and row['section'] in SOURCE_SECTIONS and row['label'] not in excluded]
    for row in rows:
        symbol = symbols[row['label']]
        if (symbol.address, symbol.size, symbol.section) != (int(row['adresse_wii'], 16),
                                                            int(row['taille_wii']), row['section']):
            raise ValueError(f'{row["label"]}: inconsistent DOL inventory')
    return [row['label'] for row in rows]


def looks_like_script(words: tuple[int, ...]) -> bool:
    """A table worth reporting as a Proc script: it opens with a command of the table."""
    if not words or not words[0]:
        return False
    found: Command | None = COMMANDS.get(((words[0] >> 8) & 7, words[0] & 0xFF))
    return found is not None and (words[0] >> 12) & 0xF == found.length


def recognize(inventory: Path, dol, segments, symbols, covered, relocations, function_exports,
              excluded: frozenset[str]) -> ProcScriptConverter:
    """Convert every label the link needs that opens like a Proc script."""
    converter = ProcScriptConverter(dol, segments, symbols, covered, relocations, function_exports)
    for name in candidate_labels(inventory, symbols, excluded):
        try:
            words, _ = converter.original(name)
        except ValueError:
            continue
        if looks_like_script(words):
            converter.candidates.add(name)
            converter.convert(name, True)
    return converter


@dataclass(frozen=True)
class ScriptCallback:
    """A function a script names in a code operand, with the command that receives it."""
    script: str
    group: int
    opcode: int


def script_callbacks(dol: bytes, segments, symbols, covered, relocations) -> dict[str, set[ScriptCallback]]:
    """Every function named by a code operand of a Proc script of the DOL, whatever the link needs.

    All functions of symbols.txt count as present here: the question is which functions a script
    calls with its procedure, not whether they are compiled.
    """
    functions: frozenset[str] = frozenset(name for name, symbol in symbols.items() if symbol.kind == 'function')
    converter = ProcScriptConverter(dol, segments, symbols, covered, relocations, functions)
    for name, symbol in sorted(symbols.items()):
        if symbol.kind != 'object' or not symbol.size or symbol.section not in SOURCE_SECTIONS:
            continue
        try:
            words, _ = converter.original(name)
        except ValueError:
            continue
        if looks_like_script(words):
            converter.convert(name, True)
    callbacks: dict[str, set[ScriptCallback]] = defaultdict(set)
    for script in converter.scripts.values():
        for index, found in parse_commands(script.words)[0]:
            if found is None:
                continue
            word: int = script.words[index]
            for operand, kind in enumerate(found.operands, index + 1):
                slot: Slot = script.slots[operand]
                if kind == CODE and slot.kind == CODE:
                    callbacks[slot.target].add(ScriptCallback(script.name, (word >> 8) & 7, word & 0xFF))
    return callbacks


def emit(scripts: dict[str, ProcScript], bindings: dict[int, tuple[str, int]]) -> list[str]:
    """C declarations: one pointer per Wii word, roots exported and the scripts they reach static."""
    lines: list[str] = []
    functions = sorted({slot.target for script in scripts.values() for slot in script.slots if slot.kind == CODE})
    lines.extend(f'extern void {name}(void);' for name in functions)
    ordered = sorted(scripts.values(), key=lambda script: script.name)
    for script in ordered:
        lines.append(f'{"" if script.root else "static "}void *{script.name}[{len(script.slots)}];')
    for script in ordered:
        rows = []
        for index, slot in enumerate(script.slots):
            if slot.kind == WORD:
                value = f'(void *)(uintptr_t)0x{slot.value:08X}u'
            elif slot.kind == CODE:
                value = f'(void *){slot.target}'
            elif slot.kind == SCRIPT:
                value = f'&{slot.target}[{slot.value}]'
            else:
                storage, displacement = bindings[slot.value]
                value = f'(void *)({storage} + {displacement})'
            rows.append(f'    {value}, /* +0x{index * 4:03X} */')
        lines.append(f'/* Proc script {script.name}, 0x{script.address:08X}, {script.size} bytes on the console. */')
        lines.append(f'{"" if script.root else "static "}void *{script.name}[{len(script.slots)}] = {{')
        lines.extend(rows)
        lines.append('};')
    return lines
