"""objdump of one function, made comparable between the unit's original object and a permuter candidate.

decomp-permuter calls it through settings.toml (objdump_command), for the target and for every candidate:

    <python> tools/decomp/permuter_objdump.py <function> <object.o>

and prints what `powerpc-eabi-objdump -dr --disassemble=<function>` prints, with two changes, because the
original object holds the whole unit while a candidate holds only the code up to the function:

- branch targets inside the object become offsets from the function's start;
- a float constant loaded by lfs/lfd is named by its value, not its symbol: the original object refers to
  `lbl_<address>` (undefined there; the value is read from the workshop's main.dol), the candidate to a
  local `@<n>` of its own .sdata2/.rodata. objdiff compares these constants by value too.
"""

from functools import lru_cache
from pathlib import Path
import re
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
OBJDUMP = ROOT / '.tools/decomp-toolchains/gc-wii-binutils/powerpc-eabi-objdump.exe'
DOL = ROOT / '.local/reconstruction/orig/RFEE01/sys/main.dol'
FLOAT_SIZE = {'lfs': 4, 'lfsu': 4, 'lfd': 8, 'lfdu': 8, 'psq_l': 8}


@lru_cache(maxsize=1)
def dol():
    data = DOL.read_bytes()
    offs = struct.unpack('>18I', data[0:0x48])
    addrs = struct.unpack('>18I', data[0x48:0x90])
    sizes = struct.unpack('>18I', data[0x90:0xD8])
    return data, [(a, o, s) for a, o, s in zip(addrs, offs, sizes) if s]


def dol_bytes(addr: int, n: int) -> bytes | None:
    data, secs = dol()
    for a, o, s in secs:
        if a <= addr and addr + n <= a + s:
            return data[o + addr - a:o + addr - a + n]
    return None


def local_values(obj: str) -> dict[str, tuple[str, int]]:
    """Local data symbols of the object: name -> (section, offset)."""
    out = subprocess.run([str(OBJDUMP), '-t', obj], capture_output=True, text=True).stdout
    syms = {}
    for line in out.splitlines():
        m = re.match(r'([0-9a-f]{8}) l\s+O (\.\S+)\s+[0-9a-f]{8} (\S+)$', line)
        if m:
            syms[m.group(3)] = (m.group(2), int(m.group(1), 16))
    return syms


def section_bytes(obj: str, section: str) -> bytes:
    out = subprocess.run([str(OBJDUMP), '-s', '-j', section, obj], capture_output=True, text=True).stdout
    data = bytearray()
    for line in out.splitlines():
        m = re.match(r' ([0-9a-f]{4,8}) ((?:[0-9a-f]{2,8} ?){1,4})', line)
        if m:
            data += bytes.fromhex(m.group(2).replace(' ', ''))
    return bytes(data)


def main():
    name, obj = sys.argv[1], sys.argv[2]
    text = subprocess.run([str(OBJDUMP), '-dr', '-EB', '-mpowerpc', '-M', 'broadway', f'--disassemble={name}', obj],
                          capture_output=True, text=True, check=True).stdout
    lines = text.splitlines()
    start = None
    for line in lines:
        m = re.match(r'([0-9a-f]+) <' + re.escape(name) + r'>:', line)
        if m:
            start = int(m.group(1), 16)
            break
    locals_, sections = None, {}
    out, last_mnemonic = [], ''
    for line in lines:
        m = re.match(r'(\s*[0-9a-f]+:\s+(?:[0-9a-f]{2} ){4}\s*)(\S+)(\s+)(.*)$', line)
        if m and start is not None:
            last_mnemonic = m.group(2)
            args = m.group(4)
            b = re.match(r'(?:(?:cr\d|[0-9]+),)*([0-9a-f]+)(\s*<.*>)?$', args)
            if m.group(2).startswith('b') and b:
                rel = int(b.group(1), 16) - start
                args = args[:b.start(1)] + format(rel, 'x')
            out.append(m.group(1) + m.group(2) + m.group(3) + args)
            continue
        r = re.match(r'(\s*[0-9a-f]+: R_PPC_\S+\s+)(\S+?)(\+0x[0-9a-f]+)?$', line)
        if r and last_mnemonic in FLOAT_SIZE:
            sym, size, value = r.group(2), FLOAT_SIZE[last_mnemonic], None
            add = int(r.group(3)[3:], 16) if r.group(3) else 0
            a = re.fullmatch(r'lbl_([0-9A-Fa-f]{8})', sym)
            if a:
                value = dol_bytes(int(a.group(1), 16) + add, size)
            else:
                if locals_ is None:
                    locals_ = local_values(obj)
                if sym in locals_:
                    sec, off = locals_[sym]
                    if sec not in sections:
                        sections[sec] = section_bytes(obj, sec)
                    value = sections[sec][off + add:off + add + size] or None
            if value is not None:
                line = r.group(1) + '=' + value.hex()
        out.append(line)
    sys.stdout.write('\n'.join(out) + '\n')


if __name__ == '__main__':
    main()
