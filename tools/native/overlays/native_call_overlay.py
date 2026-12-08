"""Adapt frequently misidentified arguments and return values in the native build."""

from pathlib import Path
from typing import Callable


Edit = Callable[[Path, str, str], None]
GAME = Path('src/game')


def automatic(address: str) -> Path:
    return GAME / f'auto/{address[:4]}0000/fn_{address}.c'


def save_stream_edits(edit: Edit) -> None:
    for name in ('8008A1A0', '8008A5AC'):
        edit(automatic(name), '**, 4)', '**, sizeof(void *))')
    for name in ('80106D3C', '8010E914'):
        edit(automatic(name), '(s8 *arg0, s32 arg1) {',
             '(void *record, void *arg1) {\n    s8 *arg0 = record;')
    for relative, declaration in (
        ('rH_80112B48/fn_801213D0.cpp', 'fn_80106D3C(void*, ptr32<const void>);'),
        ('rC2_8005259C/fn_80062AE8.cpp', 'fn_8010E914(void* p, ptr32<const void>);'),
    ):
        edit(GAME / relative, declaration, declaration.replace('ptr32<const void>', 'void*'))

    # This eight-byte record stores the unit reference in its first four bytes.
    edit(automatic('8010E914'), 's32 var_r0;', 'u8 *unit;')
    edit(automatic('8010E914'), 'var_r0 = lbl_804CB810', 'unit = (u8 *)lbl_804CB810')
    edit(automatic('8010E914'), 'var_r0 = 0;', 'unit = NULL;')
    edit(automatic('8010E914'), 'M2C_FIELD(arg0, s32 *, 0) = var_r0;',
         'fe10_native_ptr32_store(arg0, unit);')
    edit(automatic('8010E890'), 'temp_r5 = M2C_FIELD(arg0, s8 **, 0);',
         'temp_r5 = fe10_native_ptr32_load(arg0);')

    edit(automatic('8024CAD0'), 's32 fn_8024CAD0(s32 arg0, s32 *arg1)',
         'void *fn_8024CAD0(void *arg0, s32 *arg1)')
    save_dir = GAME / 'rS_8023FD30'
    parser = automatic('80242BB0')
    reserve = save_dir / 'fn_8024CB10.cpp'
    append = save_dir / 'fn_80242E50.cpp'
    lookup = save_dir / 'fn_80244470.cpp'
    owner = save_dir / 'fn_8024BCAC.cpp'
    for path in (parser, reserve, append, lookup, owner):
        prelude = ('#include "game/auto/m2c_prelude.h"' if path == parser
                   else '#include "game/rS_8023FD30/types.h"')
        edit(path, prelude, prelude + '\n#include "save_name_vector.h"')

    edit(parser, 's32 fn_80242BB0(s32 arg0, s32 arg1)',
         's32 fn_80242BB0(Fe10SaveNameVector *arg0, void *arg1)')
    edit(parser, 'int fn_8024CAD0(int, int *);', 'void *fn_8024CAD0(void *, int *);')
    edit(parser, 'fn_8024CB10(void *, unsigned int);',
         'fn_8024CB10(Fe10SaveNameVector *, unsigned int);')
    edit(append, 'struct VecSet { PVec v[8]; };\n', '')
    for index, (slot, name) in enumerate((
        ('24', '80242E50'), ('20', '80243114'), ('1C', '802433D8'), ('18', '8024369C'),
        ('14', '80243960'), ('10', '80243C24'), ('C', '80243EE8'), ('8', '802441AC'),
    )):
        edit(parser, f's32 sp{slot};', f'char *sp{slot};')
        edit(parser, f'fn_{name}(void *, void **);', f'fn_{name}(Fe10SaveNameVector *, char *);')
        edit(parser, f'fn_{name}(arg0, &sp{slot});', f'fn_{name}(arg0, sp{slot});')
        edit(append, f'fn_{name}(VecSet* s, T const& x) {{ push_back(&s->v[{index}], x); }}',
             f'fn_{name}(Fe10SaveNameVector* s, char* x) {{ push_back(&s[{index}], x); }}')
        if index:
            edit(parser, f'fn_8024CB10(arg0 + 0x{index * 12:X},',
                 f'fn_8024CB10(arg0 + {index},')

    for path in (reserve, append):
        edit(path, '#pragma pool_strings on\nextern "C" void rS_pool0(const char*);\n'
             'void rS_poolDummy() {\n'
             '    rS_pool0("CP_ATKSEQ_LIST");\n'
             '    rS_pool0("CP_MOVSEQ_LIST");\n'
             '    rS_pool0("CP_HEALSEQ_LIST");\n'
             '    rS_pool0("CP_MTYPE_LIST");\n'
             '}\n', '')
        fields = (
            'struct PVec {\n'
            '    T* data;\n'
            '    u32 size;\n'
            '    u32 cap;\n'
            + ('\n' if path == append else '') +
            '    T* begin() { return data; }\n'
            '    T* end() { return data + size; }\n'
            '    static u32 dist(T* const& a, T* const& b) { return b - a; }\n'
            + ('    u32 getCap() { return cap; }\n'
               '    u32 getSize() { return size; }\n' if path == append else '') +
            '};\n'
        )
        edit(path, fields, 'typedef Fe10SaveNameVector PVec;\n')
        edit(path, 'typedef void* T;', 'typedef char* T;\nstatic const u32 maxCount = 0xFFFFFFFFu / sizeof(T);')
        edit(path, '0x3FFFFFFF', 'maxCount')
        edit(path, 'SplitBuffer(u32 z, void* a) {\n        first = (T*)z;\n        size = z;\n'
             '        cap = z;\n        alloc = a;\n        start = z;\n    }',
             'SplitBuffer(void* a) : first(0), size(0), cap(0), alloc(a), start(0) {}')
        edit(path, 'PVec::dist(v->begin(), v->end())', 'v->size')
        edit(path, 'v->begin()', 'v->data')
        start = ' + buf.start' if path == append else ' + buf.size'
        edit(path, f'        memcpy(buf.first{start}, old, cnt * sizeof(T));\n'
             '        memset(old, 0, cnt * sizeof(T));',
             f'        if (cnt) {{\n            memcpy(buf.first{start}, old, cnt * sizeof(T));\n'
             '            memset(old, 0, cnt * sizeof(T));\n        }')
    edit(append, '0x15555555', '(maxCount / 3)')
    edit(append, '0x2AAAAAAA', '((maxCount / 3) * 2)')
    edit(append, 'SplitBuffer buf(0, &v->cap);', 'SplitBuffer buf(&v->cap);')
    edit(reserve, 'Buf3(u32 z) { first = (T*)z; size = z; cap = z; }',
         'Buf3() : first(0), size(0), cap(0) {}')
    edit(reserve, 'Buf3 buf(0);', 'Buf3 buf;')

    edit(owner, 'struct Blob {\n    u8* data;\n    u32 size;\n    u32 cap;\n};',
         'typedef Fe10SaveNameVector Blob;')
    edit(owner, '    u8 own;\n    u8 pad0D[3];', '    u32 sizeHi;\n    u8 own;')
    edit(owner, 'Reader r;', 'Reader r = Reader();')
    edit(owner, 'FE10_PROTO void fn_80242BB0(ptr32<const void>, ptr32<const void>);',
         'FE10_PROTO int fn_80242BB0(Fe10SaveNameVector*, void*);')
    edit(owner, 'fn_80242BB0(t, st);', 'fn_80242BB0(t->v, st);')
    edit(owner, 't = (NameLists*)fn_80079150(0x6C);\n'
         '    if (t) {\n'
         '        u32* w = (u32*)t;\n'
         '        w[0] = 0; w[1] = 0; w[2] = 0; w[3] = 0; w[4] = 0; w[5] = 0; w[6] = 0; w[7] = 0; w[8] = 0;\n'
         '        w[9] = 0; w[10] = 0; w[11] = 0; w[12] = 0; w[13] = 0; w[14] = 0; w[15] = 0; w[16] = 0; w[17] = 0;\n'
         '        w[18] = 0; w[19] = 0; w[20] = 0; w[21] = 0; w[22] = 0; w[23] = 0; w[24] = 0; w[25] = 0; w[26] = 0;\n'
         '    }',
         't = (NameLists*)fn_80079150(sizeof(NameLists));\n'
         '    if (!t) {\n'
         '        return 0;\n'
         '    }\n'
         '    *t = NameLists();')
    edit(owner, 'd->s60.word0 >> 31', 'd->s60.word0 & 1')
    for index, name in enumerate(('persons', 'jobs', 'items', 'skills', 'seq30', 'seq3C', 'seq48', 'seq54')):
        edit(lookup, f' {name})', f' {index})')
    edit(lookup, '    const char** persons;  /* +0x00 */\n'
         '    u8 pad04[8];\n'
         '    const char** jobs;     /* +0x0C */\n'
         '    u8 pad10[8];\n'
         '    const char** items;    /* +0x18 */\n'
         '    u8 pad1C[8];\n'
         '    const char** skills;   /* +0x24 */\n'
         '    u8 pad28[8];\n'
         '    const char** seq30;    /* +0x30 */\n'
         '    u8 pad34[8];\n'
         '    const char** seq3C;    /* +0x3C */\n'
         '    u8 pad40[8];\n'
         '    const char** seq48;    /* +0x48 */\n'
         '    u8 pad4C[8];\n'
         '    const char** seq54;    /* +0x54 */\n'
         '    u8 pad58[8];',
         '    Fe10SaveNameVector v[8];')
    edit(lookup, 't->field[', 't->v[field].data[')
    edit(lookup, '    MslString str;         /* +0x60 */', '    MslString str;')


def call_edits(edit: Edit) -> None:
    # Deleting destructors receive and return the object pointer.
    for name in ('80024D60', '80175114', '801D577C', '801D57BC', '801D5894', '801D58D4',
                 '80201FF4', '8020206C', '80204904', '80204960', '80241B68', '80241BA8'):
        edit(automatic(name), f's32 fn_{name}(s32 arg0, s32 arg1)',
             f'void *fn_{name}(void *arg0, s32 arg1)')
    edit(automatic('80241EE4'), 's32 fn_80241EE4(s32 a, s32 b)', 'void *fn_80241EE4(void *a, s32 b)')

    # Menu callbacks and their forwarding wrappers take the parent Proc directly.
    for name in ('80025A08', '8004A9B4', '8004A9C8', '8004A9DC', '8004AADC', '8004AAF0',
                 '8004AB04', '8004AB18', '8004AB2C', '8004AB54', '8004AF00', '8023FC40',
                 '80025950', '800CD8D0'):
        edit(automatic(name), f'fn_{name}(s32 arg0)', f'fn_{name}(void *arg0)')
    edit(automatic('80025950'), 'FE10_PROTO void fn_8004AAF0(int);', 'FE10_PROTO void fn_8004AAF0(void *);')
    edit(automatic('800CD8D0'), 'M2C_UNK fn_8004AB04(s32);', 'void fn_8004AB04(void *);')
    for path, name in (('rC2_8005259C/fn_80052B64.cpp', '80025A08'),
                       ('rC_8004BE18/decls.h', '8023FC40')):
        edit(GAME / path, f'fn_{name}(ptr32<const void>);', f'fn_{name}(void*);')

    # The skill list is embedded in the unit at 0x12C.
    for name in ('80172748', '801C6F48', '801C6FB8'):
        edit(automatic(name), f'fn_{name}(s32 arg0', f'fn_{name}(u8 *arg0')
    edit(automatic('80172748'), 's32 fn_80172748(u8 *arg0)', 's8 fn_80172748(u8 *arg0)')
    edit(GAME / 'rM_8014C9F8/ai.h', 'fn_80172748(ptr32<const void>);', 'fn_80172748(Unit*);')

    save_stream_edits(edit)
