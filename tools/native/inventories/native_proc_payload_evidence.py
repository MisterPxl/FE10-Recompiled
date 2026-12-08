"""How the console code uses one word of a procedure's data: as a pointer, or as a number.

Used by native_proc_payload_overlay.py to settle the groups where one view declares a pointer and another a
number at the same offset. The evidence comes from the DOL, not from the decompiled sources, which disagree.

For each callback of the group's scripts (each one receives the procedure in r3), the PowerPC code is read
in order. The registers that hold the procedure (r3, and its copies made by `mr`) are followed, then every
word loaded from the procedure at the offset, its copies and the word plus a constant:

- pointer: the word is the base of a memory access, the base of an indexed access whose index is a scaled
  number, or goes to ctr or lr; a stored word is a constant in the DOL's address range (lis/addi of a symbol);
- number: the word is compared with a constant other than zero, multiplied, divided, shifted, extended from 8
  or 16 bits, stored in 8 or 16 bits; a stored word is a small constant other than zero.

Calls are followed (CALL_DEPTH deep) when the procedure or the word is one of the arguments r3..r10, so that
`strcmp(proc->name, ...)` counts as a pointer use. The reading is linear: branches are not followed, a register
keeps its meaning until it is written or a call clobbers it. Each fact keeps its function, address and
instruction so that it can be checked by hand.
"""

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import re

from capstone import CS_ARCH_PPC, CS_MODE_32, CS_MODE_BIG_ENDIAN, Cs
from capstone.ppc import PPC_OP_IMM, PPC_OP_MEM, PPC_OP_REG

SYMBOL = re.compile(r'^(\S+)\s*=\s*\.(?:text|init):0x([0-9A-Fa-f]+);.*?type:function\b.*?size:0x([0-9A-Fa-f]+)',
                    re.M)
DOL_RANGE = range(0x80000000, 0x81800000)
STORES = frozenset({'stw', 'stwu', 'stwx', 'stwux', 'sth', 'sthu', 'sthx', 'stb', 'stbu', 'stbx', 'stfs', 'stfsu',
                    'stfd', 'stfdu', 'stfsx', 'stfdx', 'stmw', 'psq_st', 'psq_stu', 'stwbrx', 'sthbrx'})
NARROW_STORES = frozenset({'sth', 'sthu', 'sthx', 'stb', 'stbu', 'stbx'})
NO_DESTINATION = frozenset({'cmpw', 'cmpwi', 'cmplw', 'cmplwi', 'cmp', 'cmpi', 'cmpl', 'cmpli', 'mtctr', 'mtlr',
                            'mtspr', 'mtcrf', 'b', 'bl', 'blr', 'bctr', 'bctrl', 'beq', 'bne', 'blt', 'bgt', 'ble',
                            'bge', 'bdnz', 'bdz', 'beqlr', 'bnelr', 'fcmpu', 'fcmpo', 'sync', 'isync', 'dcbf',
                            'dcbst', 'dcbt', 'dcbz', 'icbi', 'twi', 'tw', 'crclr', 'crset', 'crxor'})
NUMERIC = frozenset({'mullw', 'mulli', 'mulhw', 'mulhwu', 'divw', 'divwu', 'srawi', 'sraw', 'extsh', 'extsb',
                     'slwi', 'slw', 'srwi', 'srw'})
SCALING = frozenset({'slwi', 'mulli', 'mullw', 'rlwinm', 'clrlslwi'})
VOLATILE = frozenset({'r0', *(f'r{n}' for n in range(3, 13))})
ARGUMENTS = tuple(f'r{n}' for n in range(3, 11))
CALL_DEPTH = 3


@dataclass(frozen=True)
class Fact:
    kind: str        # 'pointer' or 'number'
    function: str
    address: int
    instruction: str

    def __str__(self) -> str:
        return f'{self.kind} {self.function}+0x{self.address:X} `{self.instruction}`'


@lru_cache(maxsize=None)
def program(tree: Path) -> tuple[bytes, list[tuple[int, int, int]], dict[str, tuple[int, int]]]:
    from native_dol_label_inventory import read_dol
    data = (tree / 'orig/RFEE01/sys/main.dol').read_bytes()
    segments, _ = read_dol(data)
    text = (tree / 'config/RFEE01/symbols.txt').read_text(encoding='utf-8')
    functions = {m[1]: (int(m[2], 16), int(m[3], 16)) for m in SYMBOL.finditer(text)}
    return data, [(s.address, s.size, s.offset) for s in segments], functions


@lru_cache(maxsize=None)
def function_names(tree: Path) -> dict[int, str]:
    return {start: name for name, (start, _) in program(tree)[2].items()}


def code_of(tree: Path, name: str) -> tuple[int, bytes] | None:
    data, segments, functions = program(tree)
    if name not in functions:
        return None
    address, size = functions[name]
    for start, length, offset in segments:
        if start <= address and address + size <= start + length:
            return address, data[offset + address - start:offset + address - start + size]
    return None


def destination(insn) -> str | None:
    mnemonic = insn.mnemonic.rstrip('.+-')
    if mnemonic in NO_DESTINATION or mnemonic in STORES or not insn.operands:
        return None
    first = insn.operands[0]
    return insn.reg_name(first.reg) if first.type == PPC_OP_REG else None


def immediate(insn) -> int:
    return next((o.imm for o in insn.operands if o.type == PPC_OP_IMM), 0)


def facts(tree: Path, function: str, offset: int) -> tuple[Fact, ...]:
    """Facts of `function`, which receives the procedure in r3, and of the functions it calls with the
    procedure or the word as an argument."""
    return traced(tree, function, offset, frozenset({'r3'}), frozenset(), CALL_DEPTH)


@lru_cache(maxsize=None)
def traced(tree: Path, function: str, offset: int, entry_bases: frozenset[str], entry_words: frozenset[str],
           depth: int) -> tuple[Fact, ...]:
    found = code_of(tree, function)
    if found is None:
        return ()
    address, code = found
    names = function_names(tree)
    disassembler = Cs(CS_ARCH_PPC, CS_MODE_32 | CS_MODE_BIG_ENDIAN)
    disassembler.detail = True
    bases: set[str] = set(entry_bases)      # registers holding the procedure
    words: set[str] = set(entry_words)      # registers holding the word, a copy or the word plus a constant
    indices: set[str] = set()               # registers holding a scaled number
    constants: dict[str, int] = {}
    result: list[Fact] = []

    def fact(kind: str, insn) -> None:
        result.append(Fact(kind, function, insn.address - address, f'{insn.mnemonic} {insn.op_str}'))

    for insn in disassembler.disasm(code, address):
        mnemonic = insn.mnemonic.rstrip('.+-')
        regs = [insn.reg_name(o.reg) for o in insn.operands if o.type == PPC_OP_REG]
        memory = next((o for o in insn.operands if o.type == PPC_OP_MEM), None)
        base = insn.reg_name(memory.mem.base) if memory is not None and memory.mem.base else None
        indexed = mnemonic.endswith('x') and (mnemonic.startswith('l') or mnemonic in STORES) and len(regs) == 3
        sources = regs[1:] if destination(insn) else regs

        # Uses of the word.
        if base in words:
            fact('pointer', insn)
        if indexed and ((regs[1] in words and (regs[2] in indices or regs[2] in constants)) or
                        (regs[2] in words and (regs[1] in indices or regs[1] in constants))):
            fact('pointer', insn)
        if mnemonic in ('mtctr', 'mtlr') and regs and regs[0] in words:
            fact('pointer', insn)
        if mnemonic in ('cmpwi', 'cmplwi') and regs and regs[-1] in words and immediate(insn) != 0:
            fact('number', insn)
        if mnemonic in NUMERIC and any(r in words for r in sources):
            fact('number', insn)
        if mnemonic in NARROW_STORES and regs and regs[0] in words:
            fact('number', insn)

        # Stores to the word.
        if mnemonic in ('stw', 'stwu') and base in bases and memory.mem.disp == offset and regs \
                and regs[0] in constants:
            constant = constants[regs[0]] & 0xFFFFFFFF
            if constant in DOL_RANGE:
                fact('pointer', insn)
            elif constant != 0:
                fact('number', insn)

        # Calls.
        if mnemonic in ('bl', 'bctrl', 'blrl'):
            if mnemonic == 'bl':
                callee = names.get(immediate(insn) & 0xFFFFFFFF)
                call_bases = frozenset(r for r in ARGUMENTS if r in bases)
                call_words = frozenset(r for r in ARGUMENTS if r in words)
                if callee and depth > 0 and (call_bases or call_words):
                    result.extend(traced(tree, callee, offset, call_bases, call_words, depth - 1))
            for state in (bases, words, indices):
                state -= VOLATILE
            for register in VOLATILE:
                constants.pop(register, None)
            continue

        # Definitions.
        written = destination(insn)
        if written is None:
            continue
        is_word = is_base = is_index = False
        constant: int | None = None
        if mnemonic in ('lwz', 'lwzu') and base in bases and memory.mem.disp == offset:
            is_word = True
        elif mnemonic in ('mr', 'or') and len(regs) >= 2 and all(r == regs[1] for r in regs[1:]):
            is_word, is_base, is_index = regs[1] in words, regs[1] in bases, regs[1] in indices
            constant = constants.get(regs[1])
        elif mnemonic in ('addi', 'subi', 'addic') and len(regs) >= 2:
            is_word = regs[1] in words
            if regs[1] in constants:
                constant = constants[regs[1]] + (immediate(insn) if mnemonic != 'subi' else -immediate(insn))
        elif mnemonic == 'li':
            constant = immediate(insn)
        elif mnemonic == 'lis':
            constant = (immediate(insn) << 16) & 0xFFFFFFFF
        elif mnemonic == 'ori' and len(regs) >= 2 and regs[1] in constants:
            constant = constants[regs[1]] | immediate(insn)
        elif mnemonic in SCALING and len(regs) >= 2 and not any(r in words for r in regs[1:]):
            is_index = True
        for state in (bases, words, indices):
            state.discard(written)
        constants.pop(written, None)
        if is_word:
            words.add(written)
        if is_base:
            bases.add(written)
        if is_index:
            indices.add(written)
        if constant is not None:
            constants[written] = constant
    return tuple(result)


def verdict(found: list[Fact]) -> str:
    kinds = {f.kind for f in found}
    if kinds == {'pointer'}:
        return 'pointer'
    if kinds == {'number'}:
        return 'number'
    return 'contradictory' if kinds else 'no_evidence'
