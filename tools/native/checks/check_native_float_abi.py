"""Unit tests and local clang runtime probes for bridge and game-to-game float ABI detection and overlay."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import _paths  # noqa: E402,F401
from native_float_abi_inventory import (
    Signature,
    classes_of,
    extract_definitions,
    game_definitions,
    game_inventory,
    game_truth,
    mask_comments,
    tree_sources,
)
from native_float_abi_overlay import Report, float_abi_edits, float_abi_source


def test_classes_of() -> None:
    assert classes_of('void') == ''
    assert classes_of('') is None
    assert classes_of('int, float, ...') is None
    assert classes_of('void *ctx, f32 vol, s32 track') == 'IFI'
    assert classes_of('const float *min, const double *max, f32 arr[4], const f32& ref, f64 scale') == 'IIIIF'
    assert classes_of('/* comment */ float a, /* c */ int b') == 'FI'


def test_mask_comments() -> None:
    src = 'extern "C" void fn_80100000(f32 x); // fn_80100000(1.0f)\n/*\nvoid fn_80100000(int);\n*/\nconst char *s = "fn_80100000(a, b)";\n'
    masked = mask_comments(src)
    assert len(masked) == len(src)
    assert masked.count('\n') == src.count('\n')
    assert 'extern "C"' in masked
    assert 'fn_80100000(1.0f)' not in masked
    assert 'fn_80100000(int)' not in masked
    assert 'fn_80100000(a, b)' not in masked


def test_extract_definitions() -> None:
    src = '''
static void fn_80100001(f32 x) { (void)x; }
inline void fn_80100002(f32 x) { (void)x; }
#if !TARGET_PC
void fn_80100003(f32 a, void *b) { (void)a; (void)b; }
#else
void fn_80100003(void *b, f32 a) { (void)a; (void)b; }
#endif
extern "C" int fn_80100004(unsigned char *p, float t)
{
    return (int)t + (p != 0);
}
void *fn_80100005(
    void *ctx,
    f64 scale,
    int flags
) {
    (void)ctx; (void)scale; (void)flags;
    return 0;
}
/* void fn_80100006(f32 x) { } */
'''
    found = dict(extract_definitions(src, 'test.cpp', exclude={'fn_80100005'}))
    assert set(found) == {'fn_80100003', 'fn_80100004'}
    assert found['fn_80100003'].signature.classes == 'IF'
    assert found['fn_80100004'].signature.classes == 'IF'


def test_game_inventory() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / 'callee.c').write_text(
            'void fn_80251838(void *ctx, float vol, int track) {\n'
            '    (void)ctx; (void)vol; (void)track;\n'
            '}\n'
            'void fn_80251840(void *ctx, int id) {\n'
            '    (void)ctx; (void)id;\n'
            '}\n',
            encoding='utf-8',
        )
        (root / 'caller_order.c').write_text(
            'void fn_80251838(float, void *, int);\n'
            'void fn_80251840(void *, float);\n'
            'void fn_80251899(float, int);\n'
            'void fn_80251900(void *p) {\n'
            '    fn_80251838(0.5f, p, 2);\n'
            '}\n',
            encoding='utf-8',
        )
        (root / 'caller_unproto.c').write_text(
            'void fn_80251838();\n'
            'void fn_80251899(int, float);\n'
            'void fn_80251904(void *p) {\n'
            '    fn_80251838(p, 1.0f, 3);\n'
            '}\n',
            encoding='utf-8',
        )
        (root / 'conflict_a.c').write_text(
            'void fn_80251850(void *a, float b) { (void)a; (void)b; }\n',
            encoding='utf-8',
        )
        (root / 'conflict_b.c').write_text(
            'void fn_80251850(float b, void *a) { (void)a; (void)b; }\n',
            encoding='utf-8',
        )

        sources = tree_sources(root)
        defs, conflicts = game_definitions(sources)
        assert 'fn_80251838' in defs
        assert 'fn_80251850' in conflicts
        assert 'fn_80251850' not in defs

        truth = game_truth(sources)
        assert set(truth) == {'fn_80251838'}

        result = game_inventory(sources)
        assert set(result['game_functions_with_floats']) == {'fn_80251838'}
        by_fn_kind = {(row['function'], row['kind']) for row in result['mismatches']}
        assert ('fn_80251838', 'order') in by_fn_kind
        assert ('fn_80251838', 'unprototyped') in by_fn_kind
        assert ('fn_80251840', 'arity_or_classes') in by_fn_kind
        assert 'fn_80251850' in result['definition_conflicts']
        assert 'fn_80251899' in result['conflicting_declarations']
        unproto_row = [row for row in result['mismatches'] if row['kind'] == 'unprototyped'][0]
        assert unproto_row['call_arities'] == [3]
        assert unproto_row['defined_in'].endswith('callee.c')


def test_float_abi_source_rewrites_and_guards() -> None:
    truth = {'fn_80251838': Signature('IFI', 'fn_80251838(void *ctx, float vol, int track)')}

    # Basic reorder + string literal with comma/paren inside argument + comment ignored
    src = (
        'void fn_80251838(float, const char *, int);\n'
        'void fn_80251900(void) {\n'
        '    // fn_80251838(bad)\n'
        '    fn_80251838(0.75f, "a, b)", 7);\n'
        '}\n'
    )
    updated, functions, reason = float_abi_source(src, truth)
    assert reason is None
    assert functions == ['fn_80251838']
    assert 'void fn_80251838(const char *, float, int);' in updated
    assert 'fn_80251838("a, b)", 0.75f, 7);' in updated
    assert '#if TARGET_PC\n' in updated and '#else\n' in updated and '#endif' in updated

    # Conflicting declarations in same file -> skipped
    conflict_src = (
        'void fn_80251838(float, void *, int);\n'
        'void fn_80251838(void *, float, int);\n'
        'void fn_80251900(void *p) { fn_80251838(1.0f, p, 1); }\n'
    )
    _, funcs, reason = float_abi_source(conflict_src, truth)
    assert funcs == []
    assert reason is not None and 'two orders' in reason

    # Wrong call arity (0 args) -> skipped
    arity_src = (
        'void fn_80251838(float, void *, int);\n'
        'void fn_80251900(void) { fn_80251838(); }\n'
    )
    _, funcs, reason = float_abi_source(arity_src, truth)
    assert funcs == []
    assert reason is not None and '0 arguments' in reason

    # Call in macro -> skipped
    macro_src = (
        'void fn_80251838(float, void *, int);\n'
        '#define CALL_IT(p) \\\n'
        '    fn_80251838(1.0f, (p), 2)\n'
    )
    _, funcs, reason = float_abi_source(macro_src, truth)
    assert funcs == []
    assert reason is not None and 'macro' in reason


def test_float_abi_edits_and_clang_runtime() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp)
        game = tree / 'src/game'
        (game / 'audio').mkdir(parents=True)
        (game / 'ui').mkdir(parents=True)
        (game / 'wip').mkdir(parents=True)

        # Callee definitions (truth)
        (game / 'audio/fn_80251838.c').write_text(
            '#include <math.h>\n'
            'int fn_80251838(void *ctx, float vol, int track) {\n'
            '    int *tag = (int *)ctx;\n'
            '    return (*tag == 0x1234 && fabsf(vol - 0.75f) < 1e-6f && track == 7) ? 1 : 0;\n'
            '}\n'
            'int fn_80251900(int id, float x, void *ptr, float y) {\n'
            '    int *tag = (int *)ptr;\n'
            '    return (id == 42 && *tag == 0x5678 && fabsf(x - 1.5f) < 1e-6f && fabsf(y - 2.5f) < 1e-6f) ? 1 : 0;\n'
            '}\n',
            encoding='utf-8',
        )

        # Caller with local wrong-order declaration
        (game / 'ui/fn_80260000.c').write_text(
            'int fn_80251838(float, void *, int);\n'
            'int fn_80260000(void *ctx) {\n'
            '    return fn_80251838(0.75f, ctx, 7);\n'
            '}\n',
            encoding='utf-8',
        )

        # Shared header with wrong-order declaration + C++ caller including it without redeclaring
        (game / 'ui/shared.h').write_text(
            '#ifdef __cplusplus\n'
            'extern "C" {\n'
            '#endif\n'
            'int fn_80251900(float, float, int, void *);\n'
            '#ifdef __cplusplus\n'
            '}\n'
            '#endif\n',
            encoding='utf-8',
        )
        (game / 'ui/fn_80260010.cpp').write_text(
            '#include "shared.h"\n'
            'extern "C" int fn_80260010(void *ptr) {\n'
            '    return fn_80251900(1.5f, 2.5f, 42, ptr);\n'
            '}\n',
            encoding='utf-8',
        )

        # Non-calling file including shared.h (should not be edited)
        (game / 'ui/unused.c').write_text(
            '#include "shared.h"\n'
            'int fn_80260020(void) { return 0; }\n',
            encoding='utf-8',
        )

        # Skipped folder (should not be edited)
        (game / 'wip/scratch.c').write_text(
            'int fn_80251838(float, void *, int);\n'
            'int fn_80260030(void *p) { return fn_80251838(0.75f, p, 7); }\n',
            encoding='utf-8',
        )

        edits: dict[Path, str] = {}
        report = float_abi_edits(tree, edits, Report())
        assert not report.skipped, f'unexpected skipped files: {report.skipped}'
        assert 'src/game/ui/fn_80260000.c' in report.rewritten
        assert 'src/game/ui/shared.h' in report.rewritten
        assert 'src/game/ui/fn_80260010.cpp' in report.rewritten
        assert 'src/game/ui/unused.c' not in report.rewritten
        assert 'src/game/wip/scratch.c' not in report.rewritten

        # Verify inventory CLI reports 0 game mismatches after applying edits
        patched_root = tree / 'patched'
        for path in game.rglob('*'):
            if path.is_file():
                rel = path.relative_to(tree)
                dest = patched_root / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(edits.get(rel, path.read_text(encoding='utf-8')), encoding='utf-8')

        report_dir = tree / 'inv_report'
        cli = subprocess.run(
            [sys.executable,
             str(Path(__file__).resolve().parents[1] / 'inventories/native_float_abi_inventory.py'),
             '--tree', str(patched_root / 'src/game'),
             '--scope', 'game',
             '--report', str(report_dir)],
            capture_output=True, text=True, check=True,
        )
        inv_data = json.loads((report_dir / 'inventory.json').read_text(encoding='utf-8'))
        assert inv_data['game_mismatches'] == [], f'unexpected mismatches: {inv_data["game_mismatches"]}'
        assert set(inv_data['game_functions_with_floats']) == {'fn_80251838', 'fn_80251900'}

        # If clang is available locally, compile and run with -DTARGET_PC=1
        clang = shutil.which('clang')
        clangxx = shutil.which('clang++')
        if clang and clangxx:
            harness = patched_root / 'main.c'
            harness.write_text(
                '#include <stdio.h>\n'
                'int fn_80260000(void *ctx);\n'
                'int fn_80260010(void *ptr);\n'
                'int main(void) {\n'
                '    int a = 0x1234;\n'
                '    int b = 0x5678;\n'
                '    int r1 = fn_80260000(&a);\n'
                '    int r2 = fn_80260010(&b);\n'
                '    if (r1 != 1 || r2 != 1) {\n'
                '        fprintf(stderr, "FAIL: r1=%d r2=%d\\n", r1, r2);\n'
                '        return 1;\n'
                '    }\n'
                '    return 0;\n'
                '}\n',
                encoding='utf-8',
            )
            obj_callee = patched_root / 'callee.o'
            obj_c = patched_root / 'caller_c.o'
            obj_cpp = patched_root / 'caller_cpp.o'
            obj_main = patched_root / 'main.o'
            exe = patched_root / 'probe'
            subprocess.run([clang, '-DTARGET_PC=1', '-c', str(patched_root / 'src/game/audio/fn_80251838.c'), '-o', str(obj_callee)], check=True)
            subprocess.run([clang, '-DTARGET_PC=1', '-c', str(patched_root / 'src/game/ui/fn_80260000.c'), '-o', str(obj_c)], check=True)
            subprocess.run([clangxx, '-DTARGET_PC=1', '-c', str(patched_root / 'src/game/ui/fn_80260010.cpp'), '-o', str(obj_cpp)], check=True)
            subprocess.run([clang, '-DTARGET_PC=1', '-c', str(harness), '-o', str(obj_main)], check=True)
            subprocess.run([clangxx, str(obj_callee), str(obj_c), str(obj_cpp), str(obj_main), '-o', str(exe)], check=True)
            subprocess.run([str(exe)], check=True)
            print('clang runtime probe: PASS')
        else:
            print('clang not found; skipped runtime probe')


def main() -> int:
    test_classes_of()
    test_mask_comments()
    test_extract_definitions()
    test_game_inventory()
    test_float_abi_source_rewrites_and_guards()
    test_float_abi_edits_and_clang_runtime()
    print('check_native_float_abi: ALL PASS')
    return 0


if __name__ == '__main__':
    sys.exit(main())
