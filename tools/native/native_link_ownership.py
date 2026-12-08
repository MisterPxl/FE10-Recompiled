"""Keep a single external definition for each game function in the native build."""

import re
from pathlib import Path

from native_compile_trial import code_only, find_functions


PRIVATE_HELPERS = re.compile(
    r'(?m)^([ \t]*)(?:extern "C" )?((?:const char\s*\*|void)\s*'
    r'(?:StringPool|poolOrder|dumS|dummy1|pool_(?:707c|72a0|74b4|7ba4|7d50)|rD12_strpool_8009C76C)\s*\()'
)

# The retained definitions use the selected fallback, the generated TU's source,
# or the native version of an accessor when the reference build uses assembly.
REDUNDANT_SOURCES = {
    'auto/800A0000/fn_800AE774.c': ('fn_800AE774',),
    'auto/80110000/fn_8011799C.c': ('fn_8011799C',),
    'auto/80110000/fn_80117A0C.c': ('fn_80117A0C',),
    'auto/80120000/fn_8012486C.c': ('fn_8012486C',),
    'auto/80120000/fn_8012C448.c': ('fn_8012C448',),
    'auto/80120000/fn_8012C9BC.c': ('fn_8012C9BC',),
    'auto/801A0000/fn_801AC7AC.c': ('fn_801AC7AC',),
    'auto/80230000/fn_80238EDC.c': ('fn_80238EDC',),
    'auto/80230000/fn_80238FB0.c': ('fn_80238FB0',),
    'rF_8017F400/fn_801D820C.cpp': ('fn_801D820C',),
    'rG_800A3D88/fn_800C9084.cpp': ('fn_800C8000',),
    'rG_800A3D88/fn_800C9230.cpp': ('fn_800C92CC',),
    'rI_801DD7D4/fn_801E32C8.cpp': ('fn_801E32C8',),
    'rI_801DD7D4/fn_801E8A84.cpp': ('fn_801E8A84',),
    'rN_8025EEF0/fn_8028B84C.cpp': ('fn_8028B720',),
}

REDUNDANT_FALLBACK_EXPORTS = {
    'fn_8002230C': ('fn_8001E44C',),
    'fn_800437D0': ('fn_80043BAC',),
    'fn_8005840C': ('fn_800581F4',),
    'fn_80246E68': ('fn_80244D90', 'fn_80246100', 'fn_80247578'),
}


def keep_declarations(source: str, names: tuple[str, ...]) -> str:
    if not names:
        return source
    definitions = [function for function in find_functions(source) if function.name in names]
    if sorted(function.name for function in definitions) != sorted(names):
        raise ValueError(f'Cannot locate all duplicate definitions of {", ".join(names)}')
    lines = source.splitlines(keepends=True)
    for function in reversed(definitions):
        first, end = function.first_line - 1, function.last_line
        body = ''.join(lines[first:end])
        code = code_only(body)
        opening = code.index('{')
        closing = code.rindex('}')
        lines[first:end] = [body[:opening].rstrip() + ';' + body[closing + 1:]]
    return ''.join(lines)


def native_fallback_ownership(name: str, source: str) -> str:
    source = PRIVATE_HELPERS.sub(r'\1static \2', source)
    return keep_declarations(source, REDUNDANT_FALLBACK_EXPORTS.get(name, ()))


def native_source_ownership(tree: Path, edits: dict[Path, str]) -> None:
    game = Path('src/game')
    # These are source-local helpers used to reproduce the Wii compiler's string pools.
    for folder in ('rA_800068A0', 'rD_8008E3B4', 'rE_800E5DE4', 'rF_8017F400',
                   'rH_80112B48', 'rI_801DD7D4', 'rJ_800799AC', 'rK_800CF8BC',
                   'rN_8025EEF0', 'rR_80175E5C'):
        region = tree / game / folder
        for path in sorted([*region.glob('*.c'), *region.glob('*.cpp'), *region.glob('strpool.h')]):
            relative = path.relative_to(tree)
            source = edits.get(relative) or path.read_text(encoding='utf-8')
            updated = PRIVATE_HELPERS.sub(r'\1static \2', source)
            if updated != source:
                edits[relative] = updated

    for path, names in REDUNDANT_SOURCES.items():
        relative = game / path
        source = edits.get(relative) or (tree / relative).read_text(encoding='utf-8')
        edits[relative] = keep_declarations(source, names)

    # Export both accessors from the reference-counting unit with the shared x64 archive layout.
    relative = game / 'rI_801DD7D4/fn_80238EDC.cpp'
    source = edits.get(relative) or (tree / relative).read_text(encoding='utf-8')
    source = source.replace('''struct FE {
    u8 p0[0x50];
    u32 flags;
    u16 rc;
    u8 p56[6];
    FE* parent;
};''', '#include "archive_entry.h"')
    source = source.replace('inline int fn_80238EDC', 'int fn_80238EDC')
    edits[relative] = source.replace('inline FE* fn_80238FB0', 'FE* fn_80238FB0')
