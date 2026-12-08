"""How addresses of revision 1 of RFEE01 (the public FE10 decompilation) map to our revision 0.

The relation is kept in public-base/revision.json, so that retargeting needs neither our reconstructed
project nor a second look at the binary:

  text      runs of code that only moved (`from`, `shift`) and functions whose code differs (`from`, `size`,
            `to`, `our_size`: only the start and what lies behind the end have a counterpart); each entry runs
            up to the next one
  data      one shift per section
  sections  the section alignments dtk found in our revision
  hash      the SHA-1 of our main.dol

Run as a script, this file writes that description from the two symbol tables: the public project's and the
one of our reconstructed project. The revisions are aligned by the sizes of their functions. Where a run of
functions has no counterpart, the code either was only cut differently by the two tables (same shift on
both sides: addresses move by that shift) or really differs (functions paired in order).
"""

import argparse
import bisect
from collections import Counter
from dataclasses import dataclass
import difflib
import json
from pathlib import Path
import re
from typing import Any

import public_decomp_trial as game

ROOT: Path = Path(__file__).resolve().parents[2]
PROJECT: Path = ROOT / '.local/reconstruction'
DESCRIPTION: Path = ROOT / 'public-base/revision.json'
AUTO_NAME: re.Pattern[str] = re.compile(r'\b(fn|lbl|jumptable|dtor)_(8[0-9A-F]{7})\b')
DATA_SECTIONS: tuple[str, ...] = ('.ctors', '.dtors', '.rodata', '.data', '.bss', '.sdata', '.sbss', '.sdata2',
                                  '.sbss2')
LONG_BLOCK: int = 8  # functions of equal sizes in a row that make an alignment trustworthy


@dataclass
class Piece:
    """A stretch of their code, up to the next piece."""
    start: int
    shift: int | None  # set: the code only moved
    size: int = 0  # of a function that differs, in their revision
    target: int = 0  # its start in ours
    our_size: int = 0


class Revision:
    """Their address -> our address."""

    def __init__(self, description: dict[str, Any]) -> None:
        self.hash: str = description['hash']
        self.sections: list[str] = description['sections']
        self.zones: list[dict[str, Any]] = description.get('zones', [])
        self.pieces: list[Piece] = [
            Piece(int(entry['from'], 16), int(entry['shift'], 16)) if 'shift' in entry else
            Piece(int(entry['from'], 16), None, int(entry['size'], 16), int(entry['to'], 16),
                  int(entry['our_size'], 16))
            for entry in description['text']]
        self.starts: list[int] = [piece.start for piece in self.pieces]
        self.data_starts: list[int] = [int(entry['from'], 16) for entry in description['data']]
        self.data_shifts: list[int] = [int(entry['shift'], 16) for entry in description['data']]
        self.shifts: dict[str, int] = {entry['section']: int(entry['shift'], 16) for entry in description['data']}
        if self.starts != sorted(self.starts) or self.data_starts != sorted(self.data_starts):
            raise SystemExit('the revision description is not in address order')

    @classmethod
    def load(cls, path: Path = DESCRIPTION) -> 'Revision':
        return cls(json.loads(path.read_text(encoding='utf-8')))

    def inverse(self) -> 'Revision':
        """Our address -> their address: the same pieces, read from the other side."""
        text: list[dict[str, str]] = [
            {'from': f'{piece.start - piece.shift:#x}', 'shift': f'{-piece.shift:#x}'} if piece.shift is not None else
            {'from': f'{piece.target:#x}', 'size': f'{piece.our_size:#x}', 'to': f'{piece.start:#x}',
             'our_size': f'{piece.size:#x}'}
            for piece in self.pieces]
        data: list[dict[str, str]] = [
            {'section': section, 'from': f'{start - shift:#x}', 'shift': f'{-shift:#x}'}
            for section, start, shift in zip(self.shifts, self.data_starts, self.data_shifts)]
        return Revision({'hash': '', 'sections': [], 'text': text, 'data': data})

    def changed_sizes(self) -> dict[int, int]:
        """Their start of each function whose code differs -> its size in our revision."""
        return {piece.start: piece.our_size for piece in self.pieces if piece.shift is None}

    def text(self, address: int) -> int | None:
        index: int = bisect.bisect_right(self.starts, address) - 1
        if index < 0:
            return address  # .init, extab and extabindex sit below the code, at the same place in both
        piece: Piece = self.pieces[index]
        if piece.shift is not None:
            return address - piece.shift
        offset: int = address - piece.start
        if offset == 0:
            return piece.target
        if offset >= piece.size:  # the end of a function that differs, or the padding behind it
            return piece.target + piece.our_size + offset - piece.size
        return None

    def __call__(self, address: int) -> int | None:
        index: int = bisect.bisect_right(self.data_starts, address) - 1
        if index < 0:
            return self.text(address)
        return address - self.data_shifts[index]

    def rename(self, name: str) -> str | None:
        """An address-bearing name at our address; None when the address has no counterpart."""
        found: re.Match[str] | None = AUTO_NAME.fullmatch(name)
        if not found:
            return name
        target: int | None = self(int(found.group(2), 16))
        return None if target is None else f'{found.group(1)}_{target:08X}'


def text_functions(symbols: list[game.Symbol]) -> list[game.Symbol]:
    return sorted((s for s in symbols if s.function and s.section == '.text'), key=lambda s: s.address)


def align(theirs: list[game.Symbol], ours: list[game.Symbol]) -> tuple[list[dict[str, str]], list[dict[str, Any]]]:
    """The `text` entries of the description, and the zones the size alignment left without a counterpart."""
    matcher: difflib.SequenceMatcher = difflib.SequenceMatcher(
        None, [s.size for s in theirs], [s.size for s in ours], autojunk=False)
    # their index, our index, length, shift of the first pair, shift of the last pair. The shift can grow
    # inside a block: the linker aligns some objects, and padding is not a function.
    blocks: list[tuple[int, int, int, int, int]] = [
        (first, second, length, theirs[first].address - ours[second].address,
         theirs[first + length - 1].address - ours[second + length - 1].address)
        for first, second, length in matcher.get_matching_blocks() if length]
    anchors: list[tuple[int, int, int, int, int]] = []
    for index, block in enumerate(blocks):
        before: int | None = next((b[4] for b in reversed(blocks[:index]) if b[2] >= LONG_BLOCK), None)
        after: int | None = next((b[3] for b in blocks[index + 1:] if b[2] >= LONG_BLOCK), None)
        # Two functions of the same size prove nothing alone: a short block counts only when it moves like
        # the long block next to it.
        if block[2] >= LONG_BLOCK or block[3] == before or block[4] == after:
            anchors.append(block)
    pieces: dict[int, Piece] = {}  # their function index -> what becomes of it
    for first, second, length, _, _ in anchors:
        for offset in range(length):
            their: game.Symbol = theirs[first + offset]
            pieces[first + offset] = Piece(their.address, their.address - ours[second + offset].address)
    zones: list[dict[str, Any]] = []
    edges: list[tuple[int, int, int, int, int]] = [(0, 0, 0, 0, 0), *anchors, (len(theirs), len(ours), 0, 0, 0)]
    for (first, second, length, _, before), (next_first, next_second, _, after, _) in zip(edges, edges[1:]):
        their_gap: range = range(first + length, next_first)
        our_gap: range = range(second + length, next_second)
        if not their_gap and not our_gap:
            continue
        recut: bool = before == after and next_first < len(theirs)
        zones.append({'kind': 'recut' if recut else 'changed',
                      'theirs': [f'{theirs[i].name} {theirs[i].address:08X} +{theirs[i].size:#x}' for i in their_gap],
                      'ours': [f'{ours[i].name} {ours[i].address:08X} +{ours[i].size:#x}' for i in our_gap]})
        if recut:
            for index in their_gap:
                pieces[index] = Piece(theirs[index].address, before)
        elif len(their_gap) == len(our_gap):
            for index, ours_index in zip(their_gap, our_gap):
                their, our = theirs[index], ours[ours_index]
                pieces[index] = (Piece(their.address, their.address - our.address) if their.size == our.size else
                                 Piece(their.address, None, their.size or 0, our.address, our.size or 0))
        else:
            raise SystemExit(f'cannot pair the functions of a zone that differs: {zones[-1]}')
    entries: list[dict[str, str]] = []
    last_shift: int | None = None
    for index in range(len(theirs)):
        piece: Piece = pieces[index]
        if piece.shift is None:
            entries.append({'from': f'0x{piece.start:08X}', 'size': f'0x{piece.size:X}',
                            'to': f'0x{piece.target:08X}', 'our_size': f'0x{piece.our_size:X}'})
        elif piece.shift != last_shift:
            entries.append({'from': f'0x{piece.start:08X}', 'shift': f'{piece.shift:#x}'})
        last_shift = piece.shift
    return entries, zones


def sections_of(splits: Path) -> list[str]:
    """The lines of the `Sections:` block of a splits file."""
    found: re.Match[str] | None = re.match(r'Sections:\n((?:\t[^\n]*\n)+)', splits.read_text(encoding='utf-8'))
    if not found:
        raise SystemExit(f'{splits} does not start with its Sections block')
    return found.group(1).rstrip('\n').split('\n')


def describe(theirs: list[game.Symbol], ours: list[game.Symbol], project: Path) -> dict[str, Any]:
    text, zones = align(text_functions(theirs), text_functions(ours))
    data: list[dict[str, str]] = []
    for section in DATA_SECTIONS:
        their_start: int = min((s.address for s in theirs if s.section == section), default=0)
        our_start: int = min((s.address for s in ours if s.section == section), default=0)
        if their_start and our_start:
            data.append({'section': section, 'from': f'0x{their_start:08X}', 'shift': f'{their_start - our_start:#x}'})
    found: re.Match[str] | None = re.search(r'^hash: ([0-9a-f]{40})$',
                                            (project / 'config/RFEE01/config.yml').read_text(encoding='utf-8'), re.M)
    if not found:
        raise SystemExit('no hash in the config.yml of our project')
    return {'hash': found.group(1), 'sections': sections_of(project / 'config/RFEE01/splits.txt'), 'text': text,
            'data': data, 'zones': zones}


def cross_check(revision: Revision, theirs: list[game.Symbol], ours: list[game.Symbol]) -> dict[str, Counter[str]]:
    """Per section and kind of symbol: does a symbol of ours sit where theirs lands?"""
    places: dict[str, set[int]] = {}
    for symbol in ours:
        places.setdefault(symbol.section, set()).add(symbol.address)
    tally: dict[str, Counter[str]] = {}
    for symbol in theirs:
        target: int | None = revision(symbol.address)
        outcome: str = ('no address of ours' if target is None else
                        'ours has one there' if target in places.get(symbol.section, set()) else
                        'ours has none there')
        tally.setdefault(f'{symbol.section} {"function" if symbol.function else "other"}', Counter())[outcome] += 1
    return tally


def main() -> None:
    parser: argparse.ArgumentParser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--reference', type=Path, required=True, help='checkout of the public decompilation')
    parser.add_argument('--out', type=Path, default=DESCRIPTION)
    args: argparse.Namespace = parser.parse_args()
    theirs: list[game.Symbol] = game.load_symbols(args.reference.resolve() / 'config/RFEE01/symbols.base.txt')
    ours: list[game.Symbol] = game.load_symbols(PROJECT / 'config/RFEE01/symbols.txt')
    description: dict[str, Any] = describe(theirs, ours, PROJECT)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(description, indent=1) + '\n', encoding='utf-8', newline='\n')
    print(f'{args.out}: {len(description["text"])} text entries, {len(description["data"])} data sections')
    for zone in description['zones']:
        print(f"zone {zone['kind']}: theirs {zone['theirs']} | ours {zone['ours']}")
    for kind, counts in cross_check(Revision(description), theirs, ours).items():
        print(f'{kind:22} {dict(counts)}')


if __name__ == '__main__':
    main()
