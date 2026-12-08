"""Audit unresolved native labels against a local DOL and its DTK split objects.

The columns and class names of labels-dol.tsv (`classe`, `nouveau_lien`, `adresses_de_code`, ...) are the ones of the
inventories already written under .local/, which native_dol_*.py read; they are kept as they are.
"""

import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import struct

from elftools.elf.elffile import ELFFile
from elftools.elf.relocation import RelocationSection


SYMBOL = re.compile(r'^(\S+) = (\S+):0x([\dA-Fa-f]+);(?:\s*//\s*(.*))?$')
ADDRESS_NAME = re.compile(r'(?:^lbl_|^gap_\d+_)([\dA-Fa-f]{8})(?:_|$)')
DATA_SECTIONS = {'.data', '.sdata', '.sdata2', '.rodata', '.ctors', '.dtors'}
ZERO_SECTIONS = {'.bss', '.sbss', '.sbss2'}
PPC_ADDR32 = 1


@dataclass(frozen=True)
class Symbol:
    section: str
    address: int
    size: int
    data_type: str
    kind: str


@dataclass(frozen=True)
class Segment:
    offset: int
    address: int
    size: int
    executable: bool

    def contains(self, address: int, size: int = 1) -> bool:
        return self.address <= address and address + size <= self.address + self.size


def read_symbols(path: Path) -> dict[str, Symbol]:
    symbols = {}
    for line in path.read_text(encoding='utf-8').splitlines():
        if match := SYMBOL.match(line):
            name, section, address, attributes = match.groups()
            fields = dict(re.findall(r'(\w+):(\S+)', attributes or ''))
            symbols[name] = Symbol(section, int(address, 16), int(fields.get('size', '0'), 0),
                                   fields.get('data', ''), fields.get('type', ''))
    return symbols


def read_dol(data: bytes) -> tuple[list[Segment], Segment]:
    table = [struct.unpack_from('>18I', data, offset) for offset in (0, 72, 144)]
    segments = [Segment(offset, address, size, index < 7)
                for index, (offset, address, size) in enumerate(zip(*table)) if size]
    if any(segment.offset < 0x100 or segment.offset + segment.size > len(data) for segment in segments):
        raise ValueError('DOL segment outside the file')
    address, size = struct.unpack_from('>2I', data, 216)
    return segments, Segment(0, address, size, False)


def split_evidence(tree: Path, data: bytes, segments: list[Segment], symbols: dict[str, Symbol]):
    """Map split data sections back to the DOL, checking bytes outside relocation words."""
    manifest = json.loads((tree / 'build/RFEE01/config.json').read_bytes())
    covered = []
    relocations = {}
    unmatched = Counter()
    for unit in manifest['units']:
        with (tree / unit['object']).open('rb') as stream:
            elf = ELFFile(stream)
            anchors = defaultdict(set)
            relocations_by_section = defaultdict(list)
            for entry in elf.get_section_by_name('.symtab').iter_symbols():
                index = entry['st_shndx']
                if not isinstance(index, int):
                    continue
                known = symbols.get(entry.name)
                if known:
                    anchors[index].add(known.address - entry['st_value'])
                elif match := ADDRESS_NAME.match(entry.name):
                    anchors[index].add(int(match[1], 16) - entry['st_value'])
            for section in elf.iter_sections():
                if isinstance(section, RelocationSection):
                    relocations_by_section[section['sh_info']].extend(section.iter_relocations())
            for index, section in enumerate(elf.iter_sections()):
                if section.name not in DATA_SECTIONS or not section['sh_size']:
                    continue
                if len(anchors[index]) != 1:
                    unmatched[f'{section.name}: address'] += 1
                    continue
                base, = anchors[index]
                size = section['sh_size']
                segment = next((segment for segment in segments if segment.contains(base, size)), None)
                if segment is None:
                    unmatched[f'{section.name}: range'] += 1
                    continue
                offset = segment.offset + base - segment.address
                original = data[offset:offset + size]
                split = section.data()
                entries = relocations_by_section[index]
                if any(entry['r_info_type'] != PPC_ADDR32 for entry in entries):
                    unmatched[f'{section.name}: relocation type'] += 1
                    continue
                sites = sorted({entry['r_offset'] for entry in entries})
                previous = 0
                for site in [*sites, size]:
                    if site < previous or original[previous:site] != split[previous:site]:
                        unmatched[f'{section.name}: bytes'] += 1
                        break
                    previous = site + 4
                else:
                    covered.append((base, base + size))
                    for site in sites:
                        relocations[base + site], = struct.unpack_from('>I', original, site)
    return covered, relocations, unmatched


def link_labels(path: Path) -> set[str]:
    with path.open(encoding='utf-8', newline='') as stream:
        return {row['symbol'] for row in csv.DictReader(stream, delimiter='\t')
                if row['symbol'].startswith('lbl_')}


def classify(name, symbols, aliases, data, segments, bss, covered, relocations, sites, starts):
    symbol = symbols.get(name)
    match = ADDRESS_NAME.match(name)
    address = symbol.address if symbol else int(match[1], 16) if match else None
    size = symbol.size if symbol else 0
    segment = next((segment for segment in segments if address is not None and
                    segment.contains(address, size or 1)), None)
    offset = segment.offset + address - segment.address if segment else None
    same = sorted(set(aliases.get(address, ())) - {name})
    enclosed = []
    if address is not None:
        for start in starts[:bisect_left(starts, address)]:
            for parent in aliases[start]:
                if start + symbols[parent].size > address:
                    enclosed.append(parent)
    local = sites[bisect_left(sites, address):bisect_left(sites, address + size)] if size else []
    code_refs = sum(any(seg.executable and seg.contains(relocations[site]) for seg in segments) for site in local)
    unexplained = 0
    if offset is not None and size:
        for relative in range((-address) % 4, size - 3, 4):
            value, = struct.unpack_from('>I', data, offset + relative)
            if address + relative not in relocations and (
                    value in aliases or any(seg.contains(value) for seg in segments) or bss.contains(value)):
                unexplained += 1

    checked = bool(size and any(start <= address and address + size <= end for start, end in covered))
    if not symbol or not size:
        kind = 'alias_sans_taille' if same or enclosed else 'adresse_sans_taille' if segment or (
            address is not None and bss.contains(address)) else 'absent'
    elif symbol.section in ZERO_SECTIONS and segment is None and bss.contains(address, size):
        kind = 'stockage_zero'
    elif symbol.kind != 'object' or symbol.section not in DATA_SECTIONS or segment is None or segment.executable:
        kind = 'hors_donnees'
    elif code_refs or symbol.section in ('.ctors', '.dtors'):
        kind = 'adresses_de_code'
    elif local:
        kind = 'adresses_a_relocaliser'
    elif not checked:
        kind = 'couverture_dtk_a_verifier'
    elif unexplained and symbol.data_type not in ('string', 'byte', 'float', 'double'):
        kind = 'mots_adresse_a_verifier'
    elif symbol.data_type in ('2byte', '4byte', '8byte', 'float', 'double'):
        kind = 'scalaires_endian'
    elif symbol.data_type in ('string', 'byte'):
        kind = 'octets'
    else:
        kind = 'format_a_confirmer'
    return {
        'label': name, 'classe': kind, 'section': symbol.section if symbol else '',
        'adresse_wii': f'0x{address:08X}' if address is not None else '',
        'offset_dol': f'0x{offset:X}' if offset is not None else '', 'taille_wii': size or '',
        'type': symbol.data_type if symbol else '', 'couverture_dtk': int(checked),
        'relocations_dtk': len(local), 'vers_code': code_refs, 'mots_adresse_non_confirmes': unexplained,
        'alias_meme_adresse': ','.join(same), 'symbole_englobant': ','.join(enclosed),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--before', type=Path, required=True)
    parser.add_argument('--after', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    config = args.tree / 'config/RFEE01'
    data = (args.tree / 'orig/RFEE01/sys/main.dol').read_bytes()
    digest = hashlib.sha1(data).hexdigest()
    expected = (config / 'build.sha1').read_text(encoding='utf-8').split()[0]
    if digest != expected:
        parser.error(f'DOL SHA-1 {digest} does not match {expected}')
    symbols = read_symbols(config / 'symbols.txt')
    aliases = defaultdict(list)
    for name, symbol in symbols.items():
        aliases[symbol.address].append(name)
    segments, bss = read_dol(data)
    covered, relocations, unmatched = split_evidence(args.tree, data, segments, symbols)
    before, after = link_labels(args.before), link_labels(args.after)
    sites, starts = sorted(relocations), sorted(aliases)
    rows = [classify(name, symbols, aliases, data, segments, bss, covered, relocations, sites, starts)
            | {'ancien_lien': int(name in before), 'nouveau_lien': int(name in after)}
            for name in sorted(before | after)]
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / 'labels-dol.tsv').open('w', encoding='utf-8', newline='') as stream:
        fields = list(rows[0]) if rows else ['label', 'classe', 'ancien_lien', 'nouveau_lien']
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter='\t')
        writer.writeheader()
        writer.writerows(rows)
    summary = {
        'dol_sha1': digest, 'split_data_ranges': len(covered), 'split_relocations': len(relocations),
        'unverified_split_sections': dict(unmatched),
        'before': dict(Counter(row['classe'] for row in rows if row['ancien_lien'])),
        'after': dict(Counter(row['classe'] for row in rows if row['nouveau_lien'])),
        'resolved_labels': sorted(before - after), 'new_unresolved_labels': sorted(after - before),
    }
    (args.out / 'labels-dol.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: value for key, value in summary.items() if not isinstance(value, list)}, indent=2))


if __name__ == '__main__':
    main()
