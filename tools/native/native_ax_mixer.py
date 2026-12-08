"""Compilation of the native AX mixer (native-port/ax_mixer: Recharged's mixer, CC0, and the port's glue)."""

from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
AX_MIXER = ROOT / 'native-port/ax_mixer'
AX_MIXER_FLAGS: tuple[str, ...] = (
    '-std=c++20', '-O2', '-DTARGET_PC', '-DMSCHARGED_NATIVE',
    '-I', str(AX_MIXER), '-I', str(AX_MIXER / 'include'),
)


def compile_ax_mixer(clang: Path, target: str, output: Path) -> list[Path]:
    """Compiles every C++ source of native-port/ax_mixer into `output` and returns the objects."""
    output.mkdir(parents=True, exist_ok=True)
    objects = []
    for source in sorted(AX_MIXER.rglob('*.cpp')):
        obj = output / f'ax_mixer_{source.stem}.obj'
        subprocess.run([str(clang), f'--target={target}', *AX_MIXER_FLAGS, '-c', str(source), '-o', str(obj)],
                       check=True)
        objects.append(obj)
    return objects
