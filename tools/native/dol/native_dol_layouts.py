"""Measure Windows x64 declarations for the unresolved DOL data labels."""

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import ctypes
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import _paths  # noqa: E402,F401
from _paths import remap_moved_tool_paths  # noqa: E402
from native_compile_public import NATIVE_CPP_SOURCES, source_job, source_jobs


DIRECT = {'octets': 1013, 'scalaires_endian': 481, 'stockage_zero': 973}
TARGET = 'x86_64-w64-windows-gnu'


def relocation_labels(inventory: Path) -> dict[str, dict[str, str]]:
    with inventory.open(encoding='utf-8', newline='') as stream:
        rows = [row for row in csv.DictReader(stream, delimiter='\t')
                if row['nouveau_lien'] == '1' and row['classe'] == 'adresses_a_relocaliser']
    labels = {row['label']: row for row in rows}
    if len(labels) != len(rows):
        raise ValueError(f'{inventory}: repeated data relocation label')
    return labels


def direct_labels(inventory: Path) -> dict[str, dict[str, str]]:
    with inventory.open(encoding='utf-8', newline='') as stream:
        rows = [row for row in csv.DictReader(stream, delimiter='\t')
                if row['nouveau_lien'] == '1' and row['classe'] in DIRECT]
    labels = {row['label']: row for row in rows}
    if len(labels) != len(rows) or any(sum(row['classe'] == kind for row in rows) != count
                                       for kind, count in DIRECT.items()):
        raise ValueError(f'{inventory}: expected the 2,467 distinct RFEE01 data candidates')
    return labels


def object_references(nm: Path, objects: list[Path], labels: set[str], cwd: Path):
    with tempfile.TemporaryDirectory() as directory:
        rsp = Path(directory) / 'objects.rsp'
        rsp.write_text(''.join(f'"{path.as_posix()}"\n' for path in objects), encoding='utf-8')
        output = subprocess.run([str(nm), '--undefined-only', '--print-file-name',
                                 '--format=posix', f'@{rsp}'], cwd=cwd,
                                capture_output=True, check=True, text=True, encoding='utf-8').stdout
    result = defaultdict(set)
    for line in output.splitlines():
        path, sep, values = line.rpartition(': ')
        fields = values.split()
        if sep and fields and fields[0] in labels:
            result[Path(path).resolve()].add(fields[0])
    return result


class LlvmLayouts:
    def __init__(self, clang: Path):
        names = sorted(clang.parent.glob('libLLVM-*.dll'))
        if len(names) != 1:
            raise ValueError(f'Expected a single LLVM shared library next to {clang}')
        self.dll_directory = os.add_dll_directory(str(clang.parent))
        llvm = ctypes.CDLL(str(names[0]))
        ptr = ctypes.c_void_p
        out = ctypes.POINTER(ptr)
        integer = ctypes.c_uint
        size = ctypes.c_size_t

        def bind(name, result, *args):
            function = getattr(llvm, name)
            function.restype, function.argtypes = result, args
            setattr(self, name, function)

        bind('LLVMContextCreate', ptr)
        bind('LLVMContextDispose', None, ptr)
        bind('LLVMCreateMemoryBufferWithMemoryRangeCopy', ptr, ctypes.c_char_p, size, ctypes.c_char_p)
        bind('LLVMParseIRInContext', ctypes.c_int, ptr, ptr, out, out)
        bind('LLVMDisposeMessage', None, ptr)
        bind('LLVMDisposeModule', None, ptr)
        bind('LLVMGetModuleDataLayout', ptr, ptr)
        bind('LLVMGetFirstGlobal', ptr, ptr)
        bind('LLVMGetNextGlobal', ptr, ptr)
        bind('LLVMGetValueName2', ptr, ptr, ctypes.POINTER(size))
        bind('LLVMGlobalGetValueType', ptr, ptr)
        bind('LLVMTypeIsSized', ctypes.c_int, ptr)
        bind('LLVMABISizeOfType', ctypes.c_ulonglong, ptr, ptr)
        bind('LLVMABIAlignmentOfType', integer, ptr, ptr)
        bind('LLVMGetAlignment', integer, ptr)
        bind('LLVMPrintTypeToString', ptr, ptr)

    def measure(self, ir: bytes, names: set[str]):
        context = self.LLVMContextCreate()
        module = ctypes.c_void_p()
        message = ctypes.c_void_p()
        try:
            buffer = self.LLVMCreateMemoryBufferWithMemoryRangeCopy(ir, len(ir), b'Clang output')
            if self.LLVMParseIRInContext(context, buffer, ctypes.byref(module), ctypes.byref(message)):
                error = ctypes.string_at(message).decode('utf-8', errors='replace')
                self.LLVMDisposeMessage(message)
                raise ValueError(error)
            layout = self.LLVMGetModuleDataLayout(module)
            value = self.LLVMGetFirstGlobal(module)
            measured = {}
            name_size = ctypes.c_size_t()
            while value:
                address = self.LLVMGetValueName2(value, ctypes.byref(name_size))
                name = ctypes.string_at(address, name_size.value).decode('utf-8')
                if name in names:
                    value_type = self.LLVMGlobalGetValueType(value)
                    if self.LLVMTypeIsSized(value_type):
                        type_name = self.LLVMPrintTypeToString(value_type)
                        measured[name] = (
                            self.LLVMABISizeOfType(layout, value_type),
                            max(self.LLVMABIAlignmentOfType(layout, value_type), self.LLVMGetAlignment(value)),
                            ctypes.string_at(type_name).decode('utf-8'),
                        )
                        self.LLVMDisposeMessage(type_name)
                value = self.LLVMGetNextGlobal(value)
            return measured
        finally:
            if module:
                self.LLVMDisposeModule(module)
            self.LLVMContextDispose(context)


def probe_layouts(sources: Path, fallbacks: Path, labels: set[str], jobs: int):
    build = json.loads((sources / 'summary.json').read_bytes())
    run, = build['runs']
    if not (build['emit_objects'] and build['native_port'] and run['target'] == TARGET):
        raise ValueError('Expected a native Windows x64 source run with emitted objects')
    tree = Path(build['tree'])
    clang, _, flags, *extra = run['command']
    if flags != '<flags of each unit>' or extra.pop() != '-c':
        raise ValueError('Unexpected command in the source build report')
    clang = Path(clang)
    nm = clang.with_name('llvm-nm.exe')
    root = sources / 'objects' / TARGET
    objects = sorted(root.rglob('*.obj'))
    manifest = json.loads((fallbacks / 'manifest.json').read_bytes())
    if any(entry['status'] != 'ok' for entry in manifest):
        raise ValueError('The fallback run has compilation errors')
    replacements = {Path(entry['object']).resolve(): entry for entry in manifest}
    references = object_references(nm, [*objects, *replacements], labels, tree)
    commands = {}
    entries = json.loads((tree / 'compile_commands.json').read_bytes())
    for job in source_jobs(tree, entries, TARGET, build['all_sources']):
        obj = root / (job.source + '.obj')
        if obj not in references:
            continue
        if job.source in NATIVE_CPP_SOURCES:
            job = source_job(job.source, job.flags, 'c++')
        commands[obj] = ([str(clang), *job.flags, *extra], job.source, job.source)
    for obj, entry in replacements.items():
        if obj in references:
            command = remap_moved_tool_paths(entry['command'])
            if command[-4] != '-c' or command[-2] != '-o':
                raise ValueError(f'{entry["source"]}: unexpected fallback compile command')
            commands[obj] = ([str(clang), *command[1:-4]], command[-3], entry['name'])
    if commands.keys() != references.keys() or set().union(*references.values()) != labels:
        raise ValueError('Could not trace every candidate reference to its native compile command')

    llvm = LlvmLayouts(clang)

    def compile_reference(obj):
        command, source, tag = commands[obj]
        ir = subprocess.run([*command, '-w', '-S', '-emit-llvm', source, '-o', '-'],
                            cwd=tree, capture_output=True, timeout=90)
        if ir.returncode:
            raise RuntimeError(f'{tag}: {ir.stderr.decode("utf-8", errors="replace")}')
        return tag, references[obj], llvm.measure(ir.stdout, references[obj])

    result = {name: [] for name in sorted(labels)}
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        for origin, expected, measured in pool.map(compile_reference, commands):
            for name in sorted(expected):
                result[name].append([origin, *measured.get(name, (0, 0, ''))])
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inventory', type=Path, required=True)
    parser.add_argument('--sources', type=Path, required=True)
    parser.add_argument('--fallbacks', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--relocations', action='store_true', help='Measure labels with data relocations')
    parser.add_argument('--jobs', type=int, default=8)
    args = parser.parse_args()
    labels = relocation_labels(args.inventory) if args.relocations else direct_labels(args.inventory)
    measurements = probe_layouts(args.sources.resolve(), args.fallbacks.resolve(), set(labels), args.jobs)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(measurements, indent=2) + '\n', encoding='utf-8')
    print(f'Measured {len(labels)} labels across {len({item[0] for rows in measurements.values() for item in rows})} units')


if __name__ == '__main__':
    main()
