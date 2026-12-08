"""A working tree of the public FE10 decompilation, for either revision of RFEE01.

Reference: a checkout of Cenzo239/radiant-dawn-decomp (CC0), at the commit pinned in public-base/upstream.json.
It targets revision 1 of the game. This script makes a working copy of it, with the files of ours it lacks
(public-base/overlay/, named by the addresses of revision 1 like the rest of the project):

  --revision 1  the project as published, the tree we work in; only what the tools need to run here changes
  --revision 0  the same tree moved to the other revision, so that its own chain (docs/BUILD.md: survey,
                tu_analyze, try_units, gen_units, gen_config, ninja) can be run against that main.dol

For revision 0 everything that carries an address is moved:

  tables    config/RFEE01 (symbols.base.txt, splits.base.txt, link_select.txt, config.yml, build.sha1) and
            lib/map.json, lib/verified.json
  names     fn_/lbl_/jumptable_ names embed an address: they are renamed in the tables, in the sources under
            src/game and in the names of the files, as dtk itself names what it finds
  bytes     an address written as four bytes in a source (a table defined by its bytes)
  tools     the address constants of tools/build, tools/lib and tools/check_func.py

How addresses move is read from public-base/revision.json (see public_retarget_revision.py). Then what only
revision 0 needs is applied: the sources whose code differs between the revisions (public-base/rev0/patches)
and the library sources left out of its link. The tree is never edited by hand: staging it again recreates it.

The tools are written for Linux and macOS and are left as published there. On Windows three changes let them
run: no wibo wrapper in front of the compilers, nested Python calls that keep the environment, and worker
pools started through tools/winshim/forkpool.py; tools/winshim/sitecustomize.py makes paths and newlines look
as on Linux.

Nothing is written in the reference checkout. The working copy is its own git repository, one commit per
stage above.
"""

import argparse
from collections import Counter
from dataclasses import dataclass, field
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
from typing import Any

from public_retarget_revision import AUTO_NAME, Revision

ROOT: Path = Path(__file__).resolve().parents[2]
SERIES: Path = ROOT / 'public-base'
DEFAULT_DOL: dict[int, Path] = {0: ROOT / '.local/reconstruction/orig/RFEE01/sys/main.dol',
                                1: ROOT / '.local/orig-rev1/RFEE01/sys/main.dol'}
DEFAULT_COMPILERS: Path = ROOT / '.tools/decomp-toolchains/mwcc'
SHIM: Path = ROOT / 'tools/public_base/public_retarget_shim'
WINDOWS: bool = os.name == 'nt'
SYMBOL_LINE: re.Pattern[str] = re.compile(r'^(\S+) = (\S+):0x([0-9A-F]{8});(.*)$')
ADDRESS_LITERAL: re.Pattern[str] = re.compile(r'\b0x(8[0-9A-Fa-f]{7})\b')
ADDRESS_BYTES: re.Pattern[str] = re.compile(
    r'(?<!\w)0x(80)(\s*,\s*0x)([0-9A-Fa-f]{2})(\s*,\s*0x)([0-9A-Fa-f]{2})(\s*,\s*0x)([0-9A-Fa-f]{2})\b')
STRING_SECTIONS: frozenset[str] = frozenset({'.rodata', '.data', '.sdata', '.sdata2'})  # text is not aligned
SOURCE_SUFFIXES: frozenset[str] = frozenset({'.c', '.cpp', '.h', '.hpp', '.inc', '.json', '.txt'})
IMAGE: range = range(0x80004000, 0x80500000)  # addresses of the program, as opposed to hardware and masks
CONSTANT_FILES: tuple[str, ...] = ('tools/check_func.py', 'tools/check_regs.py', 'tools/build/*.py',
                                   'tools/lib/*.py')


@dataclass
class Report:
    reference_commit: str = ''
    symbols: Counter[str] = field(default_factory=Counter)
    dropped_symbols: list[str] = field(default_factory=list)
    byte_addresses: list[str] = field(default_factory=list)
    byte_values_kept: list[str] = field(default_factory=list)
    renamed_files: int = 0
    translated_identifiers: int = 0
    untranslated_identifiers: Counter[str] = field(default_factory=Counter)
    table_addresses: Counter[str] = field(default_factory=Counter)
    section_alignments: list[str] = field(default_factory=list)
    untranslated_table_addresses: list[str] = field(default_factory=list)
    tool_constants: list[str] = field(default_factory=list)
    tool_patches: Counter[str] = field(default_factory=Counter)
    series: Counter[str] = field(default_factory=Counter)


def run(command: list[str], cwd: Path) -> str:
    done: subprocess.CompletedProcess[str] = subprocess.run(command, cwd=cwd, capture_output=True, text=True,
                                                            encoding='utf-8', errors='replace')
    if done.returncode:
        raise SystemExit(f'{" ".join(command)} failed in {cwd}:\n{done.stdout}{done.stderr}')
    return done.stdout


def commit(work: Path, message: str) -> None:
    identity: list[str] = ['-c', 'user.name=public_retarget', '-c', 'user.email=public_retarget@localhost',
                           '-c', 'core.autocrlf=false', '-c', 'core.safecrlf=false']
    run(['git', *identity, 'add', '-A'], work)
    run(['git', *identity, 'commit', '-q', '-m', message], work)


def pinned_commit() -> str:
    """The commit of the public project our results were checked on (public-base/upstream.json)."""
    return json.loads((SERIES / 'upstream.json').read_text(encoding='utf-8'))['commit']


def checkout(reference: Path, work: Path, commit_ish: str) -> str:
    """The reference at one commit, in a repository of its own. What the clone has checked out is ignored."""
    found: subprocess.CompletedProcess[str] = subprocess.run(
        ['git', 'rev-parse', '--verify', '--quiet', f'{commit_ish}^{{commit}}'], cwd=reference,
        capture_output=True, text=True)
    if found.returncode:
        raise SystemExit(f'{reference} has no commit {commit_ish}: fetch the public project first')
    head: str = found.stdout.strip()
    archive: bytes = subprocess.run(['git', '-c', 'core.autocrlf=false', 'archive', '--format=tar', head],
                                    cwd=reference, capture_output=True, check=True).stdout
    work.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(work, filter='data')
    run(['git', 'init', '-q'], work)
    commit(work, f'Cenzo239/radiant-dawn-decomp at {head}')
    return head


def translate_names(text: str, revisions: Revision, report: Report) -> str:
    def replace(found: re.Match[str]) -> str:
        renamed: str | None = revisions.rename(found.group(0))
        if renamed is None:
            report.untranslated_identifiers[found.group(0)] += 1
            return found.group(0)
        report.translated_identifiers += 1
        return renamed
    return AUTO_NAME.sub(replace, text)


MACRO: re.Pattern[str] = re.compile(r'^[ \t]*#[ \t]*define[ \t]+(\w+)\(([^)\n]*)\)((?:[^\n]*\\\n)*[^\n]*)', re.M)
PASTE: re.Pattern[str] = re.compile(r'\b(?:fn|lbl|jumptable)_([0-9A-F]*)[ \t]*##[ \t]*(\w+)')


def call_arguments(text: str, start: int) -> list[tuple[int, int]] | None:
    """The spans of the arguments of a macro call whose opening parenthesis is at `start`."""
    spans: list[tuple[int, int]] = []
    depth: int = 0
    begin: int = start + 1
    for position in range(start, min(len(text), start + 20000)):
        character: str = text[position]
        if character in '([{':
            depth += 1
        elif character in ')]}':
            depth -= 1
            if depth == 0:
                spans.append((begin, position))
                return spans
        elif character == ',' and depth == 1:
            spans.append((begin, position))
            begin = position + 1
    return None


def translate_pasted(text: str, revisions: Revision, report: Report) -> str:
    """Addresses given as bare digits to a macro that builds a name from them: `OPEN(8023FD30, ...)` with
    `#define OPEN(addr, query) int fn_##addr(void)`, or `HAS(u, 63C)` with `lbl_804CA##k`."""
    pasting: dict[str, dict[int, str]] = {}  # macro -> argument index -> digits already written in its body
    bodies: dict[str, tuple[list[str], str]] = {}
    for found in MACRO.finditer(text):
        parameters: list[str] = [name.strip() for name in found.group(2).split(',')]
        bodies[found.group(1)] = (parameters, found.group(3))
        for prefix, parameter in PASTE.findall(found.group(3)):
            if parameter in parameters:
                pasting.setdefault(found.group(1), {})[parameters.index(parameter)] = prefix
    grown: bool = bool(pasting)
    while grown:  # a macro that hands its own parameter to a pasting macro pastes it too
        grown = False
        for name, (parameters, body) in bodies.items():
            for inner, indexes in list(pasting.items()):
                for call in re.finditer(rf'\b{re.escape(inner)}\(', body):
                    spans: list[tuple[int, int]] | None = call_arguments(body, call.end() - 1)
                    for index, prefix in indexes.items():
                        if spans and index < len(spans):
                            passed: str = body[spans[index][0]:spans[index][1]].strip()
                            if passed in parameters and parameters.index(passed) not in pasting.get(name, {}):
                                pasting.setdefault(name, {})[parameters.index(passed)] = prefix
                                grown = True
    edits: list[tuple[int, int, str]] = []
    for name, indexes in pasting.items():
        for call in re.finditer(rf'\b{re.escape(name)}\(', text):
            spans = call_arguments(text, call.end() - 1)
            for index, prefix in indexes.items():
                if not spans or index >= len(spans):
                    continue
                begin, end = spans[index]
                digits: str = text[begin:end].strip()
                if not re.fullmatch(r'[0-9A-F]+', digits) or len(prefix + digits) != 8:
                    continue
                target: int | None = revisions(int(prefix + digits, 16))
                moved: str = '' if target is None else f'{target:08X}'
                if not moved.startswith(prefix):
                    report.untranslated_identifiers[f'{name}({prefix}##{digits})'] += 1
                    continue
                offset: int = begin + text[begin:end].index(digits)
                edits.append((offset, offset + len(digits), moved[len(prefix):]))
                report.translated_identifiers += 1
    for begin, end, replacement in sorted(set(edits), reverse=True):
        text = text[:begin] + replacement + text[end:]
    return text


def translate_bytes(text: str, revisions: Revision, symbols: dict[int, str], relative: str, report: Report) -> str:
    """An address written as four bytes (`0x80, 0x36, 0x65, 0xB0` in a table defined by its bytes). Four bytes
    are taken for an address only when their value is the address of a symbol of the public table, and not
    when that symbol is itself a guess: dtk makes a label out of any constant that looks like an address, so
    the colour 0x804020FF became an odd-addressed label in .bss."""
    def replace(found: re.Match[str]) -> str:
        value: int = int(found.group(1) + found.group(3) + found.group(5) + found.group(7), 16)
        section: str | None = symbols.get(value)
        if section is None:
            return found.group(0)
        if value % 4 and section not in STRING_SECTIONS:
            report.byte_values_kept.append(f'{relative}: {value:#010x} ({section}, not word-aligned)')
            return found.group(0)
        target: int | None = revisions(value)
        if target is None or target == value:
            return found.group(0)
        report.byte_addresses.append(f'{relative}: {value:#010x} -> {target:#010x}')
        digits: str = f'{target:08x}' if any(letter in 'abcdef' for letter in found.group(0)) else f'{target:08X}'
        return (f'0x{digits[0:2]}{found.group(2)}{digits[2:4]}{found.group(4)}{digits[4:6]}'
                f'{found.group(6)}{digits[6:8]}')
    return ADDRESS_BYTES.sub(replace, text)


def translate_symbols(path: Path, revisions: Revision, report: Report) -> dict[int, str]:
    """symbols.base.txt at our addresses. A function whose code differs takes its size in our revision.
    Returns the addresses the table names, as published, with their section."""
    changed: dict[int, int] = revisions.changed_sizes()
    published: dict[int, str] = {}
    lines: list[str] = []
    for line in path.read_text(encoding='utf-8').splitlines():
        found: re.Match[str] | None = SYMBOL_LINE.match(line)
        if not found:
            lines.append(line)
            continue
        name, section, address, rest = found.group(1), found.group(2), int(found.group(3), 16), found.group(4)
        published.setdefault(address, section)
        target: int | None = revisions(address)
        renamed: str | None = revisions.rename(name)
        if target is None or renamed is None:
            report.dropped_symbols.append(line)
            continue
        if address in changed and section == '.text' and 'type:function' in rest:
            rest = re.sub(r'size:0x[0-9A-F]+', f'size:0x{changed[address]:X}', rest)
            report.symbols['functions resized to ours'] += 1
        lines.append(f'{renamed} = {section}:0x{target:08X};{rest}')
        report.symbols['kept'] += 1
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
    return published


def translate_splits(path: Path, revisions: Revision, report: Report) -> None:
    """splits.base.txt at our addresses. The section alignments are those of our revision: the padding
    between sections is not the same in both (.ctors and .bss sit on coarser boundaries in ours)."""
    def replace(found: re.Match[str]) -> str:
        target: int | None = revisions(int(found.group(2), 16))
        if target is None:
            raise SystemExit(f'{path.name}: no address of ours for {found.group(0)}')
        report.table_addresses[path.name] += 1
        return f'{found.group(1)}0x{target:08X}'
    text: str = re.sub(r'\b(start:|end:)0x([0-9A-F]{8})', replace, path.read_text(encoding='utf-8'))
    found: re.Match[str] | None = re.match(r'Sections:\n((?:\t[^\n]*\n)+)', text)
    if not found:
        raise SystemExit(f'{path.name} does not start with its Sections block')
    theirs: list[str] = found.group(1).rstrip('\n').split('\n')
    report.section_alignments = [f'{old.strip()} -> {new.strip()}'
                                 for old, new in zip(theirs, revisions.sections) if old != new]
    text = 'Sections:\n' + '\n'.join(revisions.sections) + '\n' + text[found.end():]
    path.write_text(text, encoding='utf-8', newline='\n')


def translate_selection(path: Path, revisions: Revision, report: Report) -> None:
    """link_select.txt: `game START-END options`, where the options name functions and labels."""
    lines: list[str] = []
    for line in path.read_text(encoding='utf-8').splitlines():
        found: re.Match[str] | None = re.match(r'game ([0-9A-F]{8})-([0-9A-F]{8})(.*)$', line)
        if not found:
            lines.append(line)
            continue
        start: int | None = revisions(int(found.group(1), 16))
        end: int | None = revisions(int(found.group(2), 16))
        if start is None or end is None:
            report.untranslated_table_addresses.append(f'{path.name}: {line[:60]}')
            continue
        report.table_addresses[path.name] += 2
        lines.append(f'game {start:08X}-{end:08X}{translate_names(found.group(3), revisions, report)}')
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8', newline='\n')


def translate_json(value: Any, revisions: Revision, report: Report, table: str) -> Any:
    """Every number that is an address of the program, anywhere in a JSON table."""
    if isinstance(value, dict):
        return {key: translate_json(item, revisions, report, table) for key, item in value.items()}
    if isinstance(value, list):
        return [translate_json(item, revisions, report, table) for item in value]
    if isinstance(value, int) and not isinstance(value, bool) and value in IMAGE:
        target: int | None = revisions(value)
        if target is None:
            report.untranslated_table_addresses.append(f'{table}: {value:#x}')
            return value
        report.table_addresses[table] += 1
        return target
    return value


def translate_sources(work: Path, revisions: Revision, symbols: dict[int, str], report: Report) -> None:
    """Names and byte-written addresses inside the per-function sources, then the names of the files."""
    generated: Path = work / 'src/tu'
    if generated.exists():
        shutil.rmtree(generated)  # the units the reference generated for its revision; gen_units.py rewrites them
    files: list[Path] = sorted(path for path in (work / 'src').rglob('*') if path.is_file())
    for path in files:
        if path.suffix in SOURCE_SUFFIXES:
            text: str = path.read_text(encoding='utf-8', errors='surrogateescape')
            # Pasted addresses first: they are found by the digits a macro body already holds, which the
            # renaming changes.
            translated: str = translate_names(translate_pasted(text, revisions, report), revisions, report)
            if path.suffix != '.json':
                translated = translate_bytes(translated, revisions, symbols,
                                             path.relative_to(work).as_posix(), report)
            if translated != text:
                path.write_text(translated, encoding='utf-8', errors='surrogateescape', newline='')
    for path in files:
        renamed: str = AUTO_NAME.sub(lambda found: revisions.rename(found.group(0)) or found.group(0), path.name)
        if renamed != path.name:
            target: Path = path.with_name(renamed)
            if target.exists():
                raise SystemExit(f'two files would be named {target}')
            path.rename(target)
            report.renamed_files += 1


def translate_constants(work: Path, revisions: Revision, report: Report) -> None:
    """The address constants of the tools (section bounds, small-data bases, the range of the game code)."""
    for pattern in CONSTANT_FILES:
        for path in sorted(work.glob(pattern)):
            relative: str = path.relative_to(work).as_posix()

            def replace(found: re.Match[str]) -> str:
                value: int = int(found.group(1), 16)
                target: int | None = revisions(value) if value in IMAGE else value
                if target is None:
                    raise SystemExit(f'{relative}: no address of ours for {found.group(0)}')
                if target != value:
                    report.tool_constants.append(f'{relative}: {value:#010x} -> {target:#010x}')
                return f'0x{target:08X}'
            text: str = path.read_text(encoding='utf-8')
            translated: str = ADDRESS_LITERAL.sub(replace, text)
            if translated != text:
                path.write_text(translated, encoding='utf-8', newline='\n')


@dataclass
class ToolPatch:
    label: str
    files: str
    old: str  # a regular expression; it must be found, or the reference has changed
    new: str
    windows_only: bool = True


TOOL_PATCHES: tuple[ToolPatch, ...] = (
    ToolPatch('no wibo wrapper', 'tools/**/*.py', r'\[(?:\w+\.)?WIBO,\s*', '['),
    ToolPatch('nested Python keeps the environment', 'tools/build/*.py', r'sys\.executable, "-I", ',
              'sys.executable, '),
    ToolPatch('pool of try_units.py', 'tools/build/try_units.py',
              r'cf\.ProcessPoolExecutor\(j, mp_context=multiprocessing\.get_context\("fork"\)\)',
              '__import__("forkpool").executor(j)'),
    ToolPatch('pool of gen_units.py', 'tools/build/gen_units.py',
              r'cf\.ProcessPoolExecutor\(a\.j, mp_context=multiprocessing\.get_context\("fork"\)\)',
              '__import__("forkpool").executor(a.j)'),
    # The reference added a ninja rule that chains two commands; dtk-template's own rules put `cmd /c` in
    # front of such a chain on Windows, and quote with double quotes there.
    ToolPatch('ninja rule that chains commands', 'tools/project.py',
              r'mwcc_drop_cmd = f"\{mwcc_cmd\} && ', 'mwcc_drop_cmd = f"{CHAIN}{mwcc_cmd} && '),
    ToolPatch('ninja rule quotes names', 'tools/project.py',
              r'shlex\.quote\(x\) for x in obj\.options\["drop_functions"\]',
              '(f\'"{x}"\' if is_windows() else shlex.quote(x)) for x in obj.options["drop_functions"]'),
    # On every platform: as published, protos.py looks for src/game one folder above the project and finds
    # nothing. It writes docs/signatures/CATALOG.tsv, which try_units.py reads; the published copy of that
    # table names functions by their revision 1 address, so it is rewritten from the retargeted sources.
    ToolPatch('protos.py finds the project', 'tools/protos.py',
              r'ROOT = os\.path\.dirname\(os\.path\.dirname\(os\.path\.dirname\(os\.path\.abspath\(__file__\)\)\)\)',
              'ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))', windows_only=False),
)


def patch_tools(work: Path, report: Report) -> None:
    """What the tools need to run here; on Linux and macOS they stay as published, but for protos.py."""
    for patch in TOOL_PATCHES:
        if patch.windows_only and not WINDOWS:
            continue
        for path in sorted(work.glob(patch.files)):
            text: str = path.read_text(encoding='utf-8')
            patched, count = re.subn(patch.old, patch.new, text)
            if count:
                path.write_text(patched, encoding='utf-8', newline='\n')
                report.tool_patches[patch.label] += count
        if not report.tool_patches[patch.label]:
            raise SystemExit(f'the reference tools changed, nothing to patch for: {patch.label}')
    if WINDOWS:
        target: Path = work / 'tools/winshim'
        target.mkdir()
        for name in ('sitecustomize.py', 'forkpool.py'):
            shutil.copyfile(SHIM / name, target / name)


def configure(work: Path, revisions: Revision | None, dol: Path, compilers: Path) -> None:
    """The hash, main.dol, the compilers, and a build that starts with no unit linked from source.
    Without `revisions` the tree stays on the revision it was published for."""
    config: Path = work / 'config/RFEE01'
    text: str = (config / 'config.yml').read_text(encoding='utf-8')
    published: re.Match[str] | None = re.search(r'^hash: ([0-9a-f]{40})$', text, re.M)
    if published is None:
        raise SystemExit('no hash in the config.yml of the reference')
    wanted: str = revisions.hash if revisions is not None else published.group(1)
    found: str = hashlib.sha1(dol.read_bytes()).hexdigest()
    if found != wanted:
        raise SystemExit(f'{dol} has SHA-1 {found}; this tree is for {wanted}')
    if revisions is not None:
        text = text.replace(published.group(0), f'hash: {wanted}').replace('(USA, Rev 1)', '(USA, Rev 0)')
        (config / 'config.yml').write_text(text, encoding='utf-8', newline='\n')
        (config / 'build.sha1').write_text(f'{wanted}  build/RFEE01/main.dol\n', encoding='utf-8', newline='\n')
    (config / 'units.json').write_text(json.dumps({'generated_by': 'tools/build/gen_units.py', 'units': []},
                                                  indent=1), encoding='utf-8', newline='\n')
    for name in ('splits', 'symbols'):
        shutil.copyfile(config / f'{name}.base.txt', config / f'{name}.txt')
    game_files: Path = work / 'orig/RFEE01/sys'
    game_files.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(dol, game_files / 'main.dol')
    (work / 'build').mkdir(exist_ok=True)
    if WINDOWS:  # elsewhere the build downloads the compilers and wibo itself, as published
        run(['cmd', '/c', 'mklink', '/J', str(work / 'build/compilers'), str(compilers)], work)


def add_our_files(work: Path, report: Report) -> None:
    """The files of ours the public project lacks, for both revisions (public-base/overlay/)."""
    overlay: Path = SERIES / 'overlay'
    for source in sorted(path for path in overlay.rglob('*') if path.is_file()):
        target: Path = work / source.relative_to(overlay)
        if target.exists():  # the overlay only adds files; a change to a public file is a patch
            raise SystemExit(f'{source.relative_to(overlay).as_posix()} now exists in the public project: '
                             'compare the two and drop ours if theirs is exact')
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        report.series['files added'] += 1


def apply_revision_0(work: Path, report: Report) -> None:
    """What only revision 0 needs, once the tree is at its addresses."""
    overrides: dict[str, Any] = json.loads((SERIES / 'overrides.json').read_text(encoding='utf-8'))
    excluded: list[dict[str, str]] = overrides.get('exclude_libraries_in_revision_0', [])
    if excluded:
        with (work / 'config/RFEE01/lib_exclude.txt').open('a', encoding='utf-8', newline='\n') as handle:
            for entry in excluded:
                handle.write(f"# revision 0: {entry['why']}\n{entry['source']}\n")
                report.series['library sources excluded'] += 1
    for patch in sorted((SERIES / 'rev0/patches').glob('*.patch')):
        done: subprocess.CompletedProcess[str] = subprocess.run(
            ['git', '-c', 'core.autocrlf=false', 'apply', '--whitespace=nowarn', str(patch)], cwd=work,
            capture_output=True, text=True, encoding='utf-8', errors='replace')
        if done.returncode:
            raise SystemExit(f'{patch.name} no longer applies to the retargeted tree:\n{done.stderr}')
        report.series['revision patches'] += 1


def remove(work: Path) -> None:
    if WINDOWS:
        compilers: Path = work / 'build/compilers'
        if compilers.exists():
            compilers.rmdir()  # a junction to our compilers: removed as a link, never followed
        run(['cmd', '/c', 'rmdir', '/s', '/q', str(work)], ROOT)
    else:
        shutil.rmtree(work)


def main() -> None:
    parser: argparse.ArgumentParser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--reference', type=Path, required=True, help='checkout of the public decompilation')
    parser.add_argument('--work', type=Path, required=True, help='working copy to create')
    parser.add_argument('--commit', help='commit of the public project to stage (default: the pinned one, '
                                         'public-base/upstream.json); give another to try an update')
    parser.add_argument('--revision', type=int, choices=(0, 1), default=1,
                        help='revision of RFEE01 the tree is for (default: 1, the one the public project targets)')
    parser.add_argument('--dol', type=Path, help='main.dol of that revision (default: where we keep ours)')
    parser.add_argument('--compilers', type=Path, default=DEFAULT_COMPILERS,
                        help='folder of the CodeWarrior compilers (Windows; elsewhere the build downloads them)')
    parser.add_argument('--force', action='store_true', help='replace an existing working copy')
    args: argparse.Namespace = parser.parse_args()
    reference: Path = args.reference.resolve()
    work: Path = args.work.resolve()
    if ROOT / '.local' not in work.parents:
        raise SystemExit('the working copy holds a copy of main.dol: keep it under .local/')
    if work.exists():
        if not args.force:
            raise SystemExit(f'{work} exists; pass --force to replace it')
        remove(work)

    report: Report = Report()
    report.reference_commit = checkout(reference, work, args.commit or pinned_commit())
    dol: Path = (args.dol or DEFAULT_DOL[args.revision]).resolve()
    add_our_files(work, report)
    if report.series:
        commit(work, f"Add our files: {report.series['files added']}")
    if args.revision == 1:
        shutil.rmtree(work / 'src/tu')  # regenerated by the chain, with our files in
        patch_tools(work, report)
        configure(work, None, dol, args.compilers.resolve())
        commit(work, 'Start with no unit linked from source' + (', tools able to run on Windows' if WINDOWS else ''))
        print(f'reference {report.reference_commit[:8]} -> {work}, revision 1')
        print('tool patches:', dict(report.tool_patches), '| our files:', dict(report.series))
        return
    revisions: Revision = Revision.load()
    config: Path = work / 'config/RFEE01'
    symbols: dict[int, str] = translate_symbols(config / 'symbols.base.txt', revisions, report)
    translate_splits(config / 'splits.base.txt', revisions, report)
    translate_selection(config / 'link_select.txt', revisions, report)
    for table in ('lib/map.json', 'lib/verified.json'):
        content: Any = json.loads((work / table).read_text(encoding='utf-8'))
        (work / table).write_text(json.dumps(translate_json(content, revisions, report, table)), encoding='utf-8',
                                  newline='\n')
    translate_sources(work, revisions, symbols, report)
    translate_constants(work, revisions, report)
    patch_tools(work, report)
    configure(work, revisions, dol, args.compilers.resolve())
    commit(work, 'Retarget to revision 0 of RFEE01' + (' and let the tools run on Windows' if WINDOWS else ''))
    apply_revision_0(work, report)
    if run(['git', 'status', '--porcelain'], work).strip():
        commit(work, 'Apply what only revision 0 needs: ' + ', '.join(
            f'{count} {what}' for what, count in report.series.items() if what != 'files added'))

    summary: dict[str, Any] = {
        'reference_commit': report.reference_commit,
        'data_shifts': {section: f'{shift:#x}' for section, shift in revisions.shifts.items()},
        'zones': revisions.zones, 'symbols': dict(report.symbols), 'dropped_symbols': report.dropped_symbols,
        'renamed_files': report.renamed_files, 'translated_identifiers': report.translated_identifiers,
        'untranslated_identifiers': dict(report.untranslated_identifiers), 'byte_addresses': report.byte_addresses,
        'byte_values_kept': report.byte_values_kept,
        'table_addresses': dict(report.table_addresses), 'section_alignments': report.section_alignments,
        'untranslated_table_addresses': report.untranslated_table_addresses,
        'tool_constants': report.tool_constants, 'tool_patches': dict(report.tool_patches),
        'series': dict(report.series)}
    work.with_name(work.name + '.report.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(f'reference {report.reference_commit[:8]} -> {work}, revision 0')
    print('symbols:', dict(report.symbols), '| dropped:', len(report.dropped_symbols))
    print('identifiers translated:', report.translated_identifiers, '| not translated:',
          dict(report.untranslated_identifiers))
    print('addresses written as bytes:', report.byte_addresses, '| values left alone:', report.byte_values_kept)
    print('files renamed:', report.renamed_files, '| table addresses:', dict(report.table_addresses),
          '| not translated:', len(report.untranslated_table_addresses))
    print('section alignments of our revision:', report.section_alignments)
    print('tool constants moved:', len(report.tool_constants), '| tool patches:', dict(report.tool_patches))
    print('our series:', dict(report.series))


if __name__ == '__main__':
    main()
