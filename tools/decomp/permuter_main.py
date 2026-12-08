"""decomp-permuter's entry point, for this machine: no GNU cpp, so base.c is read as it is.

tools/decomp/permuter_prepare.py writes base.c already preprocessed for pycparser; the permuter would otherwise run
`cpp -P` on it. Same arguments as permuter.py:

    .tools\\decomp-toolchains\\decomp-permuter\\venv\\Scripts\\python.exe tools\\decomp\\permuter_main.py <dir> -j 8 --stop-on-zero
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / '.tools/decomp-toolchains/decomp-permuter'))

from src import main as permuter_main  # noqa: E402


def read_as_is(filename, cpp_args=()):
    return Path(filename).read_text(encoding='utf-8')


permuter_main.preprocess = read_as_is

if __name__ == "__main__":
    if not sys.flags.utf8_mode:  # sources hold non-ASCII text; Windows would write them in cp1252
        import subprocess as _sp
        raise SystemExit(_sp.call([sys.executable, "-X", "utf8", *sys.argv]))
    permuter_main.main()
