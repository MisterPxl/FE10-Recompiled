"""Strict PE link for the Windows x64 game objects, with optional DOL data labels."""

import argparse
import csv
import json
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _paths  # noqa: E402,F401
from native_audio_sdk_overlay import write_audio_alias_object
from native_ax_mixer import compile_ax_mixer
from native_dol_aliases import alias_candidates
from native_dol_data import ROOT, dol_string_candidates, stage_dol_data
from native_dol_layouts import TARGET, direct_labels, probe_layouts, relocation_labels
from native_nw4r_aliases import nw4r_aliases
from native_nw4r_overlay import is_nw4r_unit, nw4r_include_flags
from native_nw4r_sap_approximation import SAP_FLAGS_FROM, SAP_SOURCE


def build_inputs(source_dir: Path, fallback_dir: Path):
    build = json.loads((source_dir / 'summary.json').read_bytes())
    run, = build['runs']
    if run['errors'] or not (build['emit_objects'] and build['native_port'] and run['target'] == TARGET):
        raise ValueError('The source run must have a successful Windows x64 native compile')
    objects = sorted((source_dir / 'objects' / TARGET).rglob('*.obj'))
    if len(objects) != run['objects_emitted'] or len(objects) != run['units']:
        raise ValueError('The source directory does not contain every compiled object')
    manifest = json.loads((fallback_dir / 'manifest.json').read_bytes())
    if not manifest or any(entry['status'] != 'ok' for entry in manifest):
        raise ValueError('The fallback run has missing or unverified exports')
    replacements = sorted({Path(entry['object']).resolve() for entry in manifest})
    for path in [*objects, *replacements]:
        with path.open('rb') as stream:
            if stream.read(2) != b'\x64\x86':
                raise ValueError(f'{path}: expected a COFF AMD64 object')
    return Path(build['tree']), Path(run['command'][0]), objects, replacements


def nw4r_native_flags(source_dir: Path, tree: Path) -> list[str]:
    """The flags the compile gave the SoundArchivePlayer approximation (a sibling nw4r unit's own flags, the
    Bluetooth include directories, then the run's common flags: prelude, defines, overlay)."""
    from native_compile_public import source_job, unit_jobs
    build = json.loads((source_dir / 'summary.json').read_bytes())
    run, = build['runs']
    command = run['command']
    common = command[command.index('<flags of each unit>') + 1:-1]
    entries = json.loads((tree / 'compile_commands.json').read_text(encoding='utf-8'))
    library = {job.source: job for job in unit_jobs(tree, entries, TARGET)}
    job = source_job(SAP_SOURCE, [*library[SAP_FLAGS_FROM].flags, *nw4r_include_flags(tree)], 'c++')
    return [*job.flags, *common]


def write_link_reports(output: str, report: Path, status: int, inputs: dict) -> None:
    unresolved = {}
    for match in re.finditer(r'undefined symbol: (.+)\n((?:>>>[^\n]*\n)*)', output):
        symbol, references = match.groups()
        unresolved.setdefault(symbol, []).extend(
            line.removeprefix('>>> referenced by ') for line in references.splitlines()
            if line.startswith('>>> referenced by '))
    duplicates = sorted(set(re.findall(r'duplicate symbol: (.+)', output)))
    with (report / 'unresolved.tsv').open('w', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream, delimiter='\t')
        writer.writerow(['symbol', 'referenced_by'])
        writer.writerows((symbol, ' | '.join(dict.fromkeys(refs))) for symbol, refs in sorted(unresolved.items()))
    (report / 'duplicates.txt').write_text(''.join(f'{name}\n' for name in duplicates), encoding='utf-8')
    summary = inputs | {
        'link_exit_code': status, 'duplicates': len(duplicates), 'undefined_symbols': len(unresolved),
        'undefined_lbl_symbols': sum(symbol.startswith('lbl_') for symbol in unresolved),
    }
    (report / 'link-summary.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    print(f'Link exit code {status}, {len(unresolved)} unresolved symbols, {len(duplicates)} duplicate symbols')


def existing_exports(clang: Path, paths: list[Path], report: Path) -> tuple[frozenset[str], frozenset[str]]:
    arguments = report / 'dol-target-objects.rsp'
    arguments.write_text(''.join(f'"{path.as_posix()}"\n' for path in paths), encoding='utf-8')
    nm = subprocess.run([str(clang.with_name('llvm-nm.exe')), '--defined-only', '--extern-only',
                         '--format=posix', f'@{arguments}'], check=True, capture_output=True,
                        text=True, encoding='utf-8')
    data, functions = set(), set()
    for line in nm.stdout.splitlines():
        fields = line.split()
        if len(fields) < 2:
            continue
        name, kind = fields[:2]
        if kind in ('B', 'D', 'R') and re.fullmatch(r'lbl_[0-9A-F]{8}', name):
            data.add(name)
        if kind in ('T', 'W'):
            functions.add(name)
    return frozenset(data), frozenset(functions)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources', type=Path, required=True)
    parser.add_argument('--fallbacks', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--dol-inventory', type=Path, help='Generate the direct labels from this inventory')
    parser.add_argument('--dol-layouts', type=Path, help='Reuse the declaration sizes from native_dol_layouts.py')
    parser.add_argument('--dol-relocations', action='store_true', help='Add data relocations with verified layouts')
    parser.add_argument('--dol-relocation-layouts', type=Path, help='Reuse the measured relocation declarations')
    parser.add_argument('--aurora-import-library', type=Path,
                        help='Link the Windows GX/DVD bridge built in native-port/aurora')
    parser.add_argument('--jobs', type=int, default=8, help='Parallel jobs for measuring declarations')
    args = parser.parse_args()
    if args.dol_layouts and not args.dol_inventory:
        parser.error('--dol-layouts requires --dol-inventory')
    if args.dol_relocations and not args.dol_inventory:
        parser.error('--dol-relocations requires --dol-inventory')
    if args.dol_relocation_layouts and not args.dol_relocations:
        parser.error('--dol-relocation-layouts requires --dol-relocations')
    source_dir, fallback_dir, report = args.sources.resolve(), args.fallbacks.resolve(), args.report.resolve()
    if args.aurora_import_library and not args.aurora_import_library.is_file():
        parser.error('--aurora-import-library must name an existing import library')
    tree, clang, game, replacements = build_inputs(source_dir, fallback_dir)
    report.mkdir(parents=True, exist_ok=True)
    native = []
    sources = ['memory_ranges.c', 'pointer_slots.c', 'array_runtime.cpp',
               'windows_os.c', 'windows_boot.c', 'windows_arenas.c', 'windows_threads.c',
               'windows_font.c', 'windows_msl.c', 'windows_audio.c', 'windows_mtx.c', 'windows_tpl.c', 'windows_hbm.c',
               'windows_audio_out.c', 'windows_native_memory.c', 'windows_nand.c', 'windows_card.c']
    if args.aurora_import_library:
        sources.append('windows_aurora.c')
    for source in sources:
        path = report / Path(source).with_suffix('.obj')
        flags = ['-DFE10_AURORA_GAME_ENTRY'] if source == 'windows_aurora.c' else []
        subprocess.run([str(clang), f'--target={TARGET}', *flags, '-c', str(ROOT / 'native-port' / source),
                        '-o', str(path)], check=True)
        native.append(path)
    native.extend(compile_ax_mixer(clang, TARGET, report))
    # The nw4r objects of the sound manager, with the flags and overlay of the nw4r units (their layouts).
    sound_objects = report / 'nw4r_sound_objects.obj'
    subprocess.run([str(clang), *nw4r_native_flags(source_dir, tree), '-c',
                    str(ROOT / 'native-port' / 'nw4r_sound_objects.cpp'), '-o', str(sound_objects)],
                   check=True, cwd=tree)
    native.append(sound_objects)
    # The game calls the audio SDK and nw4r by their DOL names (fn_802BDC48 for AXInit): aliases to the native
    # objects, and from what those leave undefined to the game's DOL names (native_nw4r_aliases.py).
    objects_root = (source_dir / 'objects' / TARGET).resolve()
    nw4r_objects = [path for path in game
                    if is_nw4r_unit(path.relative_to(objects_root).as_posix().removesuffix('.obj'))
                    or path.name == Path(SAP_SOURCE).name + '.obj']
    library_objects = [path for path in game
                       if path.relative_to(objects_root).as_posix().startswith('lib/')]
    nw4r = nw4r_aliases(tree, clang, nw4r_objects, [*library_objects, sound_objects],
                        [*game, *replacements, *native], report)
    aliases = report / 'audio-aliases.obj'
    alias_count = write_audio_alias_object(tree / 'config/RFEE01/units.json', clang, TARGET, aliases, nw4r)
    native.append(aliases)
    print(f'{alias_count} audio aliases ({len(nw4r)} nw4r)')

    data_objects = []
    libraries = []
    if args.aurora_import_library:
        libraries.append(args.aurora_import_library.resolve().as_posix())
    if args.dol_inventory:
        layouts_path = args.dol_layouts
        if not layouts_path:
            layouts_path = report / 'layouts.json'
            labels = direct_labels(args.dol_inventory)
            layouts = probe_layouts(source_dir, fallback_dir, set(labels), args.jobs)
            layouts_path.write_text(json.dumps(layouts, indent=2) + '\n', encoding='utf-8')
        relocation_path = args.dol_relocation_layouts
        exports = function_exports = frozenset()
        if args.dol_relocations:
            if not relocation_path:
                relocation_path = report / 'relocation-layouts.json'
                labels = relocation_labels(args.dol_inventory)
                layouts = probe_layouts(source_dir, fallback_dir, set(labels), args.jobs)
                relocation_path.write_text(json.dumps(layouts, indent=2) + '\n', encoding='utf-8')
            exports, function_exports = existing_exports(clang, [*game, *replacements], report)
        byte_names = set(alias_candidates(args.dol_inventory)) | dol_string_candidates(args.dol_inventory, tree / 'orig/RFEE01/sys/main.dol').keys()
        byte_layouts = probe_layouts(source_dir, fallback_dir, byte_names, args.jobs) if byte_names else {}
        (report / 'byte-layouts.json').write_text(json.dumps(byte_layouts, indent=2) + '\n', encoding='utf-8')
        data_objects = stage_dol_data(tree, args.dol_inventory, layouts_path, report, clang,
                                      relocation_path, exports, function_exports, byte_layouts)
        libraries.append('-lbcrypt')

    exe = report / 'fe10-rd-rev1.exe'
    if exe.exists():
        parser.error(f'{exe} already exists, use a fresh report directory')
    command = [f'--target={TARGET}', '-fuse-ld=lld', '-Wl,--error-limit=0,--no-demangle,--no-gc-sections',
               *(['-Wl,--wrap=main'] if args.aurora_import_library else []),
               *(path.as_posix() for path in [*game, *replacements, *native, *data_objects]),
               *libraries, '-o', exe.as_posix()]
    rsp = report / 'fe10-rd-rev1.rsp'
    rsp.write_text(''.join(f'"{argument}"\n' for argument in command), encoding='utf-8')
    link = subprocess.run([str(clang.with_name('clang++.exe')), f'@{rsp}'], stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, encoding='utf-8', errors='replace')
    (report / 'fe10-rd-rev1.log').write_text(link.stdout, encoding='utf-8')
    write_link_reports(link.stdout, report, link.returncode, {
        'game_objects': len(game), 'fallback_objects': len(replacements),
        'support_objects': len(native), 'dol_objects': len(data_objects),
    })
    return link.returncode


if __name__ == '__main__':
    sys.exit(main())
