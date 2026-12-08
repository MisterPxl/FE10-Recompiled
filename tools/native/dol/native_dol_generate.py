"""Regenerate the RFEE01 DOL label inventory and x64 layout files from scratch.

Produces the three inputs consumed by tools/native/native_link_public.py:
  - labels-dol.tsv          (plus labels-dol.json summary)
  - layouts.json            (direct DOL data label x64 declarations)
  - relocation-layouts.json (relocated DOL data label x64 declarations)

Pipeline:
  1. Run a bootstrap PE link with tools/native/native_link_public.py without any
     --dol-* arguments to collect every unresolved lbl_* symbol in unresolved.tsv.
  2. Run tools/native/inventories/native_dol_label_inventory.py using that
     bootstrap unresolved.tsv for both --before and --after, classifying each
     unresolved lbl_* symbol against main.dol, symbols.txt, and DTK split objects.
  3. Measure x64 Clang IR declarations for all direct and relocation data labels
     in a single probe_layouts() pass and write layouts.json and
     relocation-layouts.json.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import _paths  # noqa: E402,F401
from native_dol_layouts import direct_labels, probe_layouts, relocation_labels  # noqa: E402

ROOT: Path = Path(__file__).resolve().parents[3]
LINK_SCRIPT: Path = ROOT / 'tools/native/native_link_public.py'
INVENTORY_SCRIPT: Path = ROOT / 'tools/native/inventories/native_dol_label_inventory.py'


def validate_inputs(tree: Path, sources: Path, fallbacks: Path,
                    aurora_import_library: Path | None) -> None:
    """Verify that the required input directories and key files exist and match."""
    required_tree_files: tuple[Path, ...] = (
        tree / 'orig/RFEE01/sys/main.dol',
        tree / 'config/RFEE01/build.sha1',
        tree / 'config/RFEE01/symbols.txt',
        tree / 'build/RFEE01/config.json',
        tree / 'compile_commands.json',
    )
    for path in required_tree_files:
        if not path.is_file():
            raise FileNotFoundError(f'Missing required file in --tree: {path}')

    summary_path: Path = sources / 'summary.json'
    if not summary_path.is_file():
        raise FileNotFoundError(f'Missing summary.json in --sources: {summary_path}')
    summary: dict[str, object] = json.loads(summary_path.read_bytes())
    source_tree: Path = Path(str(summary['tree'])).resolve()
    if source_tree != tree:
        raise ValueError(f'--tree ({tree}) does not match --sources summary tree ({source_tree})')

    manifest_path: Path = fallbacks / 'manifest.json'
    if not manifest_path.is_file():
        raise FileNotFoundError(f'Missing manifest.json in --fallbacks: {manifest_path}')

    if aurora_import_library is not None and not aurora_import_library.is_file():
        raise FileNotFoundError(f'Missing --aurora-import-library: {aurora_import_library}')


def run_bootstrap_link(sources: Path, fallbacks: Path, bootstrap_dir: Path,
                       aurora_import_library: Path | None) -> tuple[Path, dict[str, int]]:
    """Run native_link_public.py without DOL data to capture unresolved lbl_* symbols."""
    command: list[str] = [
        sys.executable,
        str(LINK_SCRIPT),
        '--sources', str(sources),
        '--fallbacks', str(fallbacks),
        '--report', str(bootstrap_dir),
    ]
    if aurora_import_library is not None:
        command.extend(['--aurora-import-library', str(aurora_import_library)])

    process: subprocess.CompletedProcess[str] = subprocess.run(
        command,
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding='utf-8',
        errors='replace',
    )
    summary_path: Path = bootstrap_dir / 'link-summary.json'
    unresolved_path: Path = bootstrap_dir / 'unresolved.tsv'
    if not summary_path.is_file() or not unresolved_path.is_file():
        raise RuntimeError(
            f'Bootstrap link failed before producing link reports (exit {process.returncode}):\n'
            f'{process.stdout}'
        )

    summary: dict[str, int] = json.loads(summary_path.read_bytes())
    if summary.get('duplicates', 0) != 0:
        raise RuntimeError(
            f'Bootstrap link reported {summary["duplicates"]} duplicate symbol(s); '
            f'inspect {bootstrap_dir / "duplicates.txt"}'
        )
    if summary.get('link_exit_code') not in (0, 1):
        raise RuntimeError(
            f'Unexpected bootstrap link exit code {summary.get("link_exit_code")}:\n'
            f'{process.stdout}'
        )
    return unresolved_path, summary


def run_inventory(tree: Path, unresolved_path: Path, out: Path) -> tuple[Path, dict[str, object]]:
    """Run native_dol_label_inventory.py on the bootstrap link's unresolved.tsv."""
    command: list[str] = [
        sys.executable,
        str(INVENTORY_SCRIPT),
        '--tree', str(tree),
        '--before', str(unresolved_path),
        '--after', str(unresolved_path),
        '--out', str(out),
    ]
    process: subprocess.CompletedProcess[str] = subprocess.run(
        command,
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding='utf-8',
        errors='replace',
    )
    if process.returncode != 0:
        raise RuntimeError(
            f'DOL label inventory failed (exit {process.returncode}):\n{process.stdout}'
        )
    inventory_path: Path = out / 'labels-dol.tsv'
    summary_path: Path = out / 'labels-dol.json'
    if not inventory_path.is_file() or not summary_path.is_file():
        raise RuntimeError(f'Inventory step did not produce expected outputs in {out}')
    summary: dict[str, object] = json.loads(summary_path.read_bytes())
    return inventory_path, summary


def write_layouts(inventory_path: Path, sources: Path, fallbacks: Path, out: Path,
                  jobs: int) -> tuple[int, int, int]:
    """Measure x64 Clang IR declarations for direct and relocation DOL labels."""
    direct: dict[str, dict[str, str]] = direct_labels(inventory_path)
    relocations: dict[str, dict[str, str]] = relocation_labels(inventory_path)
    if not direct.keys().isdisjoint(relocations.keys()):
        raise ValueError('Direct and relocation label sets overlap in the inventory')

    all_labels: set[str] = set(direct) | set(relocations)
    measured: dict[str, list[list[object]]] = probe_layouts(sources, fallbacks, all_labels, jobs)

    direct_layouts: dict[str, list[list[object]]] = {
        name: measured[name] for name in sorted(direct)
    }
    relocation_layouts: dict[str, list[list[object]]] = {
        name: measured[name] for name in sorted(relocations)
    }

    (out / 'layouts.json').write_text(
        json.dumps(direct_layouts, indent=2) + '\n', encoding='utf-8'
    )
    (out / 'relocation-layouts.json').write_text(
        json.dumps(relocation_layouts, indent=2) + '\n', encoding='utf-8'
    )
    unit_count: int = len({item[0] for rows in measured.values() for item in rows})
    return len(direct_layouts), len(relocation_layouts), unit_count


def generate(tree: Path, sources: Path, fallbacks: Path, out: Path,
             aurora_import_library: Path | None = None, jobs: int = 8,
             bootstrap_dir: Path | None = None) -> dict[str, object]:
    """Run the full bootstrap pipeline and write all generated DOL files into out."""
    tree_resolved: Path = tree.resolve()
    sources_resolved: Path = sources.resolve()
    fallbacks_resolved: Path = fallbacks.resolve()
    out_resolved: Path = out.resolve()
    aurora_resolved: Path | None = (
        aurora_import_library.resolve() if aurora_import_library is not None else None
    )

    validate_inputs(tree_resolved, sources_resolved, fallbacks_resolved, aurora_resolved)
    out_resolved.mkdir(parents=True, exist_ok=True)

    if bootstrap_dir is not None:
        bootstrap_resolved: Path = bootstrap_dir.resolve()
        bootstrap_resolved.mkdir(parents=True, exist_ok=True)
        unresolved_path, link_summary = run_bootstrap_link(
            sources_resolved, fallbacks_resolved, bootstrap_resolved, aurora_resolved
        )
        print(
            f'Bootstrap link: {link_summary["undefined_symbols"]} unresolved '
            f'({link_summary["undefined_lbl_symbols"]} lbl_*), '
            f'{link_summary["duplicates"]} duplicates'
        )
        inventory_path, inventory_summary = run_inventory(
            tree_resolved, unresolved_path, out_resolved
        )
    else:
        with tempfile.TemporaryDirectory(prefix='fe10-dol-bootstrap-') as temp_dir:
            unresolved_path, link_summary = run_bootstrap_link(
                sources_resolved, fallbacks_resolved, Path(temp_dir), aurora_resolved
            )
            print(
                f'Bootstrap link: {link_summary["undefined_symbols"]} unresolved '
                f'({link_summary["undefined_lbl_symbols"]} lbl_*), '
                f'{link_summary["duplicates"]} duplicates'
            )
            inventory_path, inventory_summary = run_inventory(
                tree_resolved, unresolved_path, out_resolved
            )

    after_counts: dict[str, int] = inventory_summary['after']  # type: ignore[assignment]
    total_labels: int = sum(after_counts.values())
    print(f'Inventory: {total_labels} unresolved lbl_* labels classified into {inventory_path}')

    direct_count, relocation_count, unit_count = write_layouts(
        inventory_path, sources_resolved, fallbacks_resolved, out_resolved, jobs
    )
    print(
        f'Layouts: {direct_count} direct labels (layouts.json), '
        f'{relocation_count} relocation labels (relocation-layouts.json) '
        f'across {unit_count} units'
    )

    return {
        'bootstrap_link': link_summary,
        'inventory_classes': after_counts,
        'inventory_total': total_labels,
        'direct_layouts': direct_count,
        'relocation_layouts': relocation_count,
        'probed_units': unit_count,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True,
                        help='Retargeted public-base tree (e.g. .local/retarget/rd-rev1)')
    parser.add_argument('--sources', type=Path, required=True,
                        help='Native compile output directory (summary.json and objects/)')
    parser.add_argument('--fallbacks', type=Path, required=True,
                        help='Fallback lot directory (manifest.json and obj/)')
    parser.add_argument('--aurora-import-library', type=Path, default=None,
                        help='Optional Windows Aurora bridge import library')
    parser.add_argument('--out', type=Path, required=True,
                        help='Output directory for labels-dol.tsv, layouts.json, relocation-layouts.json')
    parser.add_argument('--jobs', type=int, default=8,
                        help='Parallel workers for Clang IR layout probing (default: 8)')
    parser.add_argument('--bootstrap-dir', type=Path, default=None,
                        help='Optional directory to retain the intermediate bootstrap link report')
    return parser.parse_args()


def main() -> int:
    args: argparse.Namespace = parse_args()
    generate(
        tree=args.tree,
        sources=args.sources,
        fallbacks=args.fallbacks,
        out=args.out,
        aurora_import_library=args.aurora_import_library,
        jobs=args.jobs,
        bootstrap_dir=args.bootstrap_dir,
    )
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
