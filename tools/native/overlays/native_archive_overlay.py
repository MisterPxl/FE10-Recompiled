"""Native edits for the archive address words and their boundary conversions."""

from collections.abc import Callable
from pathlib import Path
import re


ARCHIVE = Path('src/game/rI_801DD7D4')
ALLOCATION_FILES = ('fn_802396CC.cpp', 'fn_8023AC14.cpp', 'fn_8023A0BC.cpp')
ADDRESS = 'fe10_native_archive_decode'


def archive_copy_edits(edit: Callable[[Path, str, str], None]) -> None:
    # Keep guest words in the command. Decode them at the worker's native memory calls.
    path = ARCHIVE / 'fn_8023825C.cpp'
    edit(path, '#pragma auto_inline off', '#pragma auto_inline off\n#include "archive_copy.h"')
    edit(path, 'static u8 sQ1[0x20];', '__attribute__((aligned(8))) u8 fe10_archive_copy_pending[0x40];')
    edit(path, 'static u8 sQ2[0x20];', '__attribute__((aligned(8))) u8 fe10_archive_copy_free[0x40];')
    edit(path, 'sQ1,', 'fe10_archive_copy_pending,')
    edit(path, 'sQ2,', 'fe10_archive_copy_free,')
    edit(path, 'struct Cmd { int a, b, c, d, e, f; };', 'typedef FE10ArchiveCopyCommand Cmd;')
    edit(path, 'n * 0x18', 'n * sizeof(Cmd)')
    edit(path, 'n * 4,', 'n * sizeof(void*),')
    edit(path, 'int fn_8023835C(int a, int b, int c, int d, int e, int f)',
         'int fn_8023835C(u32 a, u32 b, u32 c, int d, FE10ArchiveCopyCallback cb, void* context)')
    for member, value in zip(('destination', 'source', 'size', 'priority', 'callback', 'context'), 'abcdef'):
        edit(path, f'm->{value} = {value};',
             f'm->{member} = ' + {'e': 'cb', 'f': 'context'}.get(value, value) + ';')

    path = Path('src/game/auto/80230000/fn_802381C8.c')
    edit(path, '#include "game/auto/m2c_prelude.h"',
         '#include "game/auto/m2c_prelude.h"\n#include "archive_copy.h"')
    edit(path, 'M2C_UNK DCInvalidateRange();', 'void DCInvalidateRange(void *, u32);')
    edit(path, 'M2C_UNK memmove();', 'void *memmove(void *, const void *, __SIZE_TYPE__);')
    edit(path, 's8 *sp8;\n    M2C_UNK (*temp_r12)(s32, s32, s32, s32);', 'FE10ArchiveCopyCommand *sp8;')
    edit(path, 'lbl_80423120, &sp8', 'fe10_archive_copy_pending, &sp8')
    edit(path, 'lbl_80423140, sp8', 'fe10_archive_copy_free, sp8')
    edit(path, 'DCInvalidateRange(M2C_FIELD(sp8, s32 *, 0), M2C_FIELD(sp8, s32 *, 8));',
         f'DCInvalidateRange({ADDRESS}(sp8->destination), sp8->size);')
    edit(path, 'memmove(M2C_FIELD(sp8, s32 *, 0), M2C_FIELD(sp8, s32 *, 4), M2C_FIELD(sp8, s32 *, 8));',
         f'memmove({ADDRESS}(sp8->destination), {ADDRESS}(sp8->source), sp8->size);')
    edit(path, '    temp_r12 = M2C_FIELD(sp8, M2C_UNK (**)(s32, s32, s32, s32), 0x10);\n'
         '    if (temp_r12 != NULL) {\n'
         '        temp_r12(M2C_FIELD(sp8, s32 *, 0), M2C_FIELD(sp8, s32 *, 4), M2C_FIELD(sp8, s32 *, 8), M2C_FIELD(sp8, s32 *, 0x14));',
         '    if (sp8->callback != NULL) {\n'
         '        sp8->callback(sp8->destination, sp8->source, sp8->size, sp8->context);')

    for name in (*ALLOCATION_FILES, 'fn_8023BF78.cpp', 'fn_8023C9C8.cpp'):
        path = ARCHIVE / name
        edit(path, '#include "game/rI_801DD7D4/fn_fe.h"',
             '#include "game/rI_801DD7D4/fn_fe.h"\n#include "archive_copy.h"')
    for name in ALLOCATION_FILES:
        edit(ARCHIVE / name, 'fn_8023835C(u32, u32, u32, int, ptr32<const void>, ptr32<const void>);',
             'fn_8023835C(u32, u32, u32, int, FE10ArchiveCopyCallback, void*);')
    path = ARCHIVE / 'fn_8023A0BC.cpp'
    edit(path, 'int (*cb)(u32, u32, u32, int, void*, FE*)', 'FE10ArchiveCopyCallback cb')
    edit(path, 'z1, e->a56, (void*)cb, e)', 'z1, e->a56, cb, e)')
    for name in ('fn_8023BF78.cpp', 'fn_8023C9C8.cpp'):
        path = ARCHIVE / name
        edit(path, 'fn_8023A0BC(FE*, const char*, FE*, u32, void*);',
             'fn_8023A0BC(FE*, const char*, FE*, u32, FE10ArchiveCopyCallback);')
        edit(path, 'fn_8023BE08(ptr32<const void>, ptr32<const void>, ptr32<const void>, ptr32<const void>);',
             'fn_8023BE08(u32, u32, u32, void*);')


def archive_edits(tree: Path, edit: Callable[[Path, str, str], None]) -> None:
    path = ARCHIVE / 'fn_fe.h'
    entry = (tree / path).read_text(encoding='utf-8').split('struct FE {', 1)[1].split('};', 1)[0]
    edit(path, 'struct FE {' + entry + '};', '#include "archive_entry.h"')
    for name in ALLOCATION_FILES:
        path = ARCHIVE / name
        original = (tree / path).read_text(encoding='utf-8')
        for line in original.splitlines():
            found = re.fullmatch(r'(\s*)p = \(int\)(fn_(?:80078D28|8030E344)\([^;]+\));', line)
            if found:
                # The caller's scratch slot keeps the guest address. Return the allocation directly.
                indentation, allocation = found.groups()
                edit(path, line.strip(), f'void* allocation = {allocation};\n{indentation}'
                     'p = fe10_native_archive_encode(allocation);')
        edit(path, 'fn_8030E344(ptr32<const void>, u32, int);', 'fn_8030E344(void*, u32, int);')
        edit(path, 'return (void*)p;', 'return allocation;')
        edit(path, 'e->data = (u32)p;', 'e->data = fe10_native_archive_encode(p);')
        edit(path, '*(u8*)(size + ((u32)p + 0x40000000)) = 0;', '((u8*)p)[size] = 0;')
        # A word of padding follows size bytes, including when the byte count is not aligned.
        edit(path, '((u32*)((u32)p + 0x40000000))[size] = 0;',
             '__builtin_memset((u8*)p + size, 0, sizeof(u32));')

    path = ARCHIVE / 'fn_802396CC.cpp'
    edit(path, 'int fn_802F6BA8(void*, u32, u32, int, void*, int);',
         'int fn_802F6BA8(void*, void*, u32, int, void (*)(int, void*), int);')
    edit(path, 'fn_802F6BA8(task, e->data,', f'fn_802F6BA8(task, {ADDRESS}(e->data),')
    edit(path, 'void fn_8023BB70(void* p, void* arg);', 'void fn_8023BB70(int result, void* arg);')

    path = ARCHIVE / 'fn_8023AC14.cpp'
    edit(path, 'FE10_PROTO void fn_8023BD70(ptr32<const void>, void* arg);',
         'FE10_PROTO void fn_8023BD70(int, void* arg);')
    edit(path, 'FE10_PROTO void fn_8025F598(void*, const char*, p32arg, void*, void*);',
         'FE10_PROTO int fn_8025F598(void*, const char*, void*, void (*)(int, void*), void*);')
    edit(path, 'fn_8025F598(ctx, e->name, e->data,', f'fn_8025F598(ctx, e->name, {ADDRESS}(e->data),')

    path = ARCHIVE / 'fn_8023BF78.cpp'
    edit(path, 'u32 fn_8023BF78(const char* name, u32 fl)', 'void* fn_8023BF78(const char* name, u32 fl)')
    edit(path, 'return e->data;', f'return {ADDRESS}(e->data);')

    path = ARCHIVE / 'fn_8023EF74.cpp'
    edit(path, 'fn_80078E24(p32arg);', 'fn_80078E24(void*);')
    edit(path, 'fn_8030E3F4(ptr32<const void>, p32arg);', 'fn_8030E3F4(void*, void*);')
    edit(path, 'fn_80078E24(q);', f'fn_80078E24({ADDRESS}(q));')
    edit(path, 'fn_8030E3F4(lbl_804CBF90, q);', f'fn_8030E3F4(lbl_804CBF90, {ADDRESS}(q));')
    edit(path, 'void fn_8023F1A8(u32 data) {',
         'void fn_8023F1A8(const void* pointer) {\n    if (!pointer) return;\n'
         '    u32 data = fe10_native_archive_encode(pointer);')

    # Archive headers store big-endian offsets, even after relocation. The entry stays 16 bytes.
    path = ARCHIVE / 'fn_802383F4.cpp'
    edit(path, 'struct Ent { int a0; char* name; u32 data; u32 size; };',
         'struct Ent { int a0; u32 name; u32 data; u32 size; };')
    edit(path, '(Hdr*)e->data', f'(Hdr*){ADDRESS}(e->data)')
    edit(path, 'h->count', '((u32)((const u8*)h)[4] << 8 | ((const u8*)h)[5])')
    edit(path, 'n->name = (char*)((u32)n->name + (u32)h);',
         'u32 name = fe10_native_archive_add(e->data, fe10_ld32(&n->name));\n'
         '            fe10_st32(&n->name, name);\n'
         f'            const char* entry_name = (const char*){ADDRESS}(name);')
    edit(path, 'n->data = n->data + (u32)h;',
         'fe10_st32(&n->data, fe10_native_archive_add(e->data, fe10_ld32(&n->data)));')
    edit(path, 'strcpy(p + 1, n->name);', 'strcpy(p + 1, entry_name);')
    edit(path, 'strcpy(buf, n->name);', 'strcpy(buf, entry_name);')
    edit(path, 'c->data = n->data;', 'c->data = fe10_ld32(&n->data);')
    edit(path, 'c->size = n->size;', 'c->size = fe10_ld32(&n->size);')
    edit(path, 'c->pos = n->size;', 'c->pos = c->size;')
    edit(path, 'd = n->data;', 'd = fe10_ld32(&n->data);')
    edit(path, 'd = h->ent[0].data;', 'd = fe10_ld32(&h->ent[0].data);')
    # Names are lower-cased with the C locale's upper-case class. The locale tables of the DOL hold guest
    # pointers, so the class is the ASCII range here.
    edit(path, 'return bad(c) ? 0 : lbl_80393728.c->cls[c] & 0x200;', "return !bad(c) && c >= 'A' && c <= 'Z';")
    edit(path, 'return bad(c) ? c : lbl_80393728.c->lower[c];', "return !bad(c) && c >= 'A' && c <= 'Z' ? c + ('a' - 'A') : c;")
    edit(path, 'fn_80075AC0(p32arg);', 'fn_80075AC0(void*);')
    edit(path, 'fn_80075AC0(e->data);', f'fn_80075AC0({ADDRESS}(e->data));')
    edit(path, 'fn_8023DCC0(p32arg);', 'fn_8023DCC0(const char*);')
    edit(path, 'int fn_8023F8B8(u32 k)', 'int fn_8023F8B8(const char* k)')
    for signature in ('char* fn_8023F92C(u32 d)', 'u32 fn_8023FB24(u32 d)'):
        edit(path, signature + ' {', signature.replace('u32 d', 'const void* pointer') + ' {\n'
             '    u32 d = fe10_native_archive_encode(pointer);')
    path = Path('src/game/auto/80010000/fn_80018094.c')
    edit(path, 's32 fn_8023F8B8(M2C_UNK);', 's32 fn_8023F8B8(const char *);')
    edit(path, 'FE10_PROTO char * fn_8023F92C(M2C_UNK);', 'FE10_PROTO char * fn_8023F92C(const void *);')
    # Existing uncompressed callers already pass host pointers, including the C callers.
    for candidate in (tree / 'src/game').rglob('*'):
        relative = candidate.relative_to(tree)
        if candidate.suffix not in ('.h', '.c', '.cpp') or {'equiv', 'wip'}.intersection(relative.parts):
            continue
        source = candidate.read_text(encoding='utf-8', errors='replace')
        for declaration in (
            'fn_8023F1A8(ptr32<const void>);', 'fn_8023F1A8(unsigned int);', 'fn_8023FB24(ptr32<const void>);',
        ):
            if declaration in source:
                edit(relative, declaration, declaration.split('(', 1)[0] + '(const void*);')
    path = ARCHIVE / 'fn_802383F4.cpp'
    edit(path, '#include "game/rI_801DD7D4/fn_thp.h"\n#include "game/rI_801DD7D4/vobj.h"',
         '#include "game/rI_801DD7D4/fn_fe.h"\n#include "archive_copy.h"')
    duplicate = (tree / path).read_text(encoding='utf-8').split('struct FE {', 1)[1].split('};', 1)[0]
    edit(path, 'struct FE {' + duplicate + '};\n', '')
    for symbol, wii_size, native_size in (
        ('sA', 'C', '20'), ('sB', 'C', '20'), ('sPad', 'C', '20'), ('sLock', '1C', '40'),
        ('sQ1', '20', '40'), ('sQ2', '20', '40'), ('sThread', '318', '400'), ('sStack', '2000', '2000'),
    ):
        edit(path, f'static u8 {symbol}[0x{wii_size}];',
             f'__attribute__((aligned(8))) u8 {symbol}[0x{native_size}];')
    edit(path, 'struct Lmsg { u8 kind; u8 p[3]; int a4; int a8; };', 'typedef FE10ArchiveMessage Lmsg;')
    edit(path, '0xc00, 0x40', '0x100 * sizeof(Lmsg), 0x40')
    edit(path, '0x400, 0x40', '0x100 * sizeof(void*), 0x40')
    edit(path, 'off += 0xc', 'off += sizeof(Lmsg)')
    edit(path, 'fn_8030EC9C(0xa8, 0x400, 4)', 'fn_8030EC9C(sizeof(FE), 0x400, 8)')
    edit(path, 'n, 0xa8, 4, 4)', 'n, sizeof(FE), 8, 4)')
    for name in ('8023BE08', '8023BE80'):
        edit(path, f'void fn_{name}(int, int b, int, int a)', f'void fn_{name}(u32, u32 b, u32, void* a)')
    edit(path, 'm->a4 = a;', 'm->entry = a;')
    edit(path, 'm->a8 = b;', 'm->payload = b;')
    # The entries chain through their two 32-bit words after the table pointer, which is eight bytes here.
    for symbol in ('sA', 'sB', 'sPad'):
        edit(path, f'fn_802BC1B0({symbol}, 4);', f'fn_802BC1B0({symbol}, __builtin_offsetof(FE, a4));')
    # The task is a native DVDFileInfo: the user pointer is a host pointer and the length sits at its own offset.
    for name in ('fn_802396CC.cpp', 'fn_8023AC14.cpp'):
        edit(ARCHIVE / name, '((FI*)task)->user = e;', '((FE10ArchiveFile*)task)->user = e;')
    edit(ARCHIVE / 'fn_802396CC.cpp', '((DI*)task)->a34', '((FE10ArchiveFile*)task)->length')
    path = Path('src/game/auto/80230000/fn_8023BD70.c')
    edit(path, '#include "game/auto/m2c_prelude.h"',
         '#include "game/auto/m2c_prelude.h"\n#include "archive_copy.h"\n#include "archive_entry.h"')
    edit(path, 'extern u8 lbl_804254B8[0x20];\nextern u8 lbl_804254D8[0x2338];',
         'extern u8 fe10_fe_sQ1[0x40];\nextern u8 fe10_fe_sQ2[0x40];')
    edit(path, 's8 *sp8;', 'FE10ArchiveMessage *sp8;')
    edit(path, 's8 *temp_r31;', 'FE *temp_r31;')
    edit(path, 'temp_r31 = M2C_FIELD(arg1, s8 **, 0x2C);', 'temp_r31 = ((FE10ArchiveFile *)arg1)->user;')
    edit(path, 'lbl_804254D8, &sp8', 'fe10_fe_sQ2, &sp8')
    edit(path, 'lbl_804254B8, sp8', 'fe10_fe_sQ1, sp8')
    edit(path, 'M2C_FIELD(sp8, s8 *, 0) = 0;', 'sp8->kind = 0;')
    edit(path, 'M2C_FIELD(sp8, s8 **, 4) = temp_r31;', 'sp8->entry = temp_r31;')
    edit(path, 'M2C_FIELD(sp8, s32 *, 8) = arg0;', 'sp8->payload = arg0;')
    edit(path, 'M2C_FIELD(temp_r31, s32 *, 0x50) = (s32) (M2C_FIELD(temp_r31, s32 *, 0x50) | 0x20000);',
         'temp_r31->flags |= 0x20000;')
    edit(path, 'M2C_FIELD(temp_r31, s32 *, 0x68) = (s32) M2C_FIELD(temp_r31, s32 *, 0x64);',
         'temp_r31->pos = temp_r31->size;')
    path = Path('src/game/auto/80230000/fn_8023BEF8.c')
    edit(path, '#include "game/auto/m2c_prelude.h"',
         '#include "game/auto/m2c_prelude.h"\n#include "archive_copy.h"\n#include "archive_entry.h"')
    edit(path, 'extern u8 lbl_804254B8[0x20];\nextern u8 lbl_804254D8[0x2338];',
         'extern u8 fe10_fe_sQ1[0x40];\nextern u8 fe10_fe_sQ2[0x40];')
    edit(path, 's8 *arg0, void *arg1', 'void *entry, void *arg1, void *destination')
    edit(path, '    s8 *sp8;', '    (void)destination;\n    FE *arg0 = entry;\n    FE10ArchiveMessage *sp8;')
    edit(path, 'lbl_804254D8, &sp8', 'fe10_fe_sQ2, &sp8')
    edit(path, 'lbl_804254B8, sp8', 'fe10_fe_sQ1, sp8')
    edit(path, 'M2C_FIELD(sp8, s8 *, 0) = 3;', 'sp8->kind = 3;')
    edit(path, 'M2C_FIELD(sp8, s8 **, 4) = arg0;', 'sp8->entry = arg0;')
    edit(path, 'M2C_FIELD(sp8, s32 *, 8) = arg1;', 'sp8->payload = fe10_native_archive_encode(arg1);')
    edit(path, 'M2C_FIELD(arg0, s32 *, 0x68) = (s32) M2C_FIELD(arg0, s32 *, 0x64);', 'arg0->pos = arg0->size;')
    archive_copy_edits(edit)

    masks = re.compile(r'\((\w+(?:->data)?) & 0xF0000000\) (==|!=) 0x90000000')
    for name in ('fn_802383F4.cpp', 'fn_8023EF74.cpp', 'fn_8023BF78.cpp', 'fn_8023C9C8.cpp'):
        path = ARCHIVE / name
        for match in {m[0]: m for m in masks.finditer((tree / path).read_text(encoding='utf-8'))}.values():
            value, comparison = match.groups()
            negate = '!' if comparison == '!=' else ''
            edit(path, match[0], f'{negate}fe10_native_archive_is_mem2({value})')


ARCHIVE_FALLBACKS = frozenset({'fn_8023BB70', 'fn_802384F0', 'fn_80238FB8', 'fn_8017F4C8'})


def archive_fallback_source(name: str, source: str) -> str:
    def change(old: str, new: str) -> None:
        nonlocal source
        if old not in source:
            raise ValueError(f'{name}: archive fallback edit no longer applies to {old!r}')
        source = source.replace(old, new)

    if name == 'fn_8023BB70':
        change('struct Msg { s8 type; u8 p1[3]; FE* e; int a8; };', 'typedef FE10ArchiveMessage Msg;')
        change('int fn_802F6BA8(FI*, u32, u32, u32, void*, int);',
               'int fn_802F6BA8(FI*, void*, u32, int, void (*)(int, void*), int);')
        change('fn_8023BB70(int res, FI* fi);', 'fn_8023BB70(int res, void* context);')
        change('fn_8023BB70(int res, FI* fi) {', 'fn_8023BB70(int res, void* context) {\n    FI* fi = (FI*)context;')
        change('e->data + e->pos', 'fe10_native_archive_add(e->data, e->pos)')
        change('fn_802F6BA8(fi, a,', f'fn_802F6BA8(fi, {ADDRESS}(a),')
        change('fn_802F6BA8(fi, fe10_native_archive_add(e->data, e->pos),',
               f'fn_802F6BA8(fi, {ADDRESS}(fe10_native_archive_add(e->data, e->pos)),')
        change('(void *)fn_8023BB70', 'fn_8023BB70')
        change('FE* e = fi->user;', 'FE* e = (FE*)((FE10ArchiveFile*)fi)->user;')
        change('m->type = 0;', 'm->kind = 0;')
        change('m->e = e;', 'm->entry = e;')
        change('m->a8 = res;', 'm->payload = res;')
    elif name == 'fn_802384F0':
        change('int fn_8023A0BC(FE*, const char*, FE*, int, void*);',
               'int fn_8023A0BC(FE*, const char*, FE*, u32, FE10ArchiveCopyCallback);')
        change('void fn_8023BE80(int, int, int, int);', 'void fn_8023BE80(u32, u32, u32, void*);')
        change('void fn_8023BEF8(void* p, void* arg);', 'void fn_8023BEF8(void*, void*, void*);')
        change('u32 fn_8017F658(u32);', 'int fn_8017F658(u8*);')
        change('void fn_8017FBCC(u32, u32, void*, FE*);',
               'void fn_8017FBCC(void*, void*, void (*)(void*, void*, void*), void*);')
        change('void fn_80078E24(u32);', 'void fn_80078E24(void*);')
        change('void fn_8030E3F4(void*, u32);', 'void fn_8030E3F4(void*, void*);')
        change('void DCFlushRange(u32, u32);', 'void DCFlushRange(void*, u32);')
        change('ptr32<void>(p).offset', 'fe10_native_archive_encode(p)')
        change('((u32*)p)[size] = 0;', '__builtin_memset((u8*)p + size, 0, sizeof(u32));')
        change('fn_8017F658(src)', f'fn_8017F658((u8*){ADDRESS}(src))')
        change('fn_8017FBCC(src, e->data, (void *)fn_8023BEF8, e);',
               f'fn_8017FBCC({ADDRESS}(src), {ADDRESS}(e->data), fn_8023BEF8, e);')
        change('fn_80078E24(q);', f'fn_80078E24({ADDRESS}(q));')
        change('fn_8030E3F4(lbl_804CBF90, q);', f'fn_8030E3F4(lbl_804CBF90, {ADDRESS}(q));')
        change('(void *)fn_8023BE80', 'fn_8023BE80')
        change('DCFlushRange(e->data, e->size);', f'DCFlushRange({ADDRESS}(e->data), e->size);')
    elif name == 'fn_8017F4C8':
        # The decompressor writes through a host pointer. The workshop source takes the destination as a
        # 32-bit word, which cuts a native address.
        change('int fn_8017F4C8(void *source, unsigned int dest)', 'int fn_8017F4C8(void *source, void *dest)')
    elif name == 'fn_80238FB8':
        entry = source.split('typedef struct FE10Entry8F10 {', 1)[1].split('} FE10Entry8F10;', 1)[0]
        change('typedef struct FE10Entry8F10 {' + entry + '} FE10Entry8F10;', 'typedef FE FE10Entry8F10;')
        change('typedef struct FE10Request8F10 { signed char kind; unsigned char pad[3]; FE10Entry8F10 *entry; void *arg; } FE10Request8F10;',
               'typedef FE10ArchiveMessage FE10Request8F10;')
        change('fn_802384F0(FE10Entry8F10 *, void *);', 'fn_802384F0(FE10Entry8F10 *);')
        change('unsigned int fn_8017F658(unsigned int);', 'int fn_8017F658(unsigned char *);')
        change('void fn_8017FBCC(unsigned int, unsigned int, void (*)(char *, void *), void *);',
               'void fn_8017FBCC(void *, void *, void (*)(void *, void *, void *), void *);')
        change('void fn_8023BEF8(char *self, void *value);', 'void fn_8023BEF8(void *, void *, void *);')
        change('e->archive', 'e->a98')
        change('fn_8031D34C(lbl_804254B8, &req, 1);', 'fn_8031D34C(fe10_fe_sQ1, &req, 1);')
        change('fn_8031D284(lbl_804254D8, req, 1);', 'fn_8031D284(fe10_fe_sQ2, req, 1);')
        change('fn_802384F0(e, req->arg);', 'fn_802384F0(e);')
        change('void *p = req->arg;', f'void *p = {ADDRESS}(req->payload);')
        change('((unsigned int)p & 0xF0000000) != 0x90000000',
               '!fe10_native_archive_is_mem2(fe10_native_archive_encode(p))')
        change('e->data = (unsigned int)p;', 'e->data = fe10_native_archive_encode(p);')
        change('((unsigned int *)((unsigned int)p + 0x40000000))[size] = 0;',
               '__builtin_memset((unsigned char *)p + size, 0, sizeof(unsigned int));')
        change('fn_8017F658(src)', f'fn_8017F658({ADDRESS}(src))')
        change('fn_8017FBCC(src, e->data, fn_8023BEF8, e);',
               f'fn_8017FBCC({ADDRESS}(src), {ADDRESS}(e->data), fn_8023BEF8, e);')
        for value in ('e->data', 'a->data'):
            change(f'(void *){value}', f'{ADDRESS}({value})')
        source = ('#include "archive_entry.h"\nextern unsigned char fe10_fe_sQ1[0x40];\n'
                  'extern unsigned char fe10_fe_sQ2[0x40];\n' + source)
    if name == 'fn_8017F4C8':
        return source
    return '#include "archive_copy.h"\n' + source


def archive_lock_edits(edit: Callable[[Path, str, str], None]) -> None:
    # The original builds the lock of the entry lists in a static constructor that no caller names. It
    # writes the table pointer and initializes the mutex 4 bytes in. The native lock is the shared
    # object of the archive manager, so the constructor builds that one, at start-up like the console's
    # constructor table runs it, after the DOL data is loaded (constructor 101).
    path = Path('src/game/auto/80230000/fn_8023FC24.c')
    edit(path, 'extern u8 lbl_8042549C[0x100];\n', 'extern u8 fe10_fe_sLock[0x40];\n')
    edit(path, 'void fn_8023FC24(void) {\n    M2C_FIELD(lbl_8042549C, u8 **, 0) = lbl_80380888;\n'
               '    fn_8031DD0C(lbl_8042549C + 4, lbl_80380888);\n}',
         '__attribute__((constructor(110))) void fn_8023FC24(void) {\n'
         '    M2C_FIELD(fe10_fe_sLock, u8 **, 0) = lbl_80380888;\n'
         '    fn_8031DD0C(fe10_fe_sLock + 4);\n}')

    # Auto-decompiled FE accessors read Wii offsets (+0x50 flags, +0x54 rc, +0x60 data, +0x64 size).
    # On x64, FE (archive_entry.h) has an 8-byte vptr so +0x50 is hash, not flags.
    auto = Path('src/game/auto/80230000')
    path = auto / 'fn_8023F7B8.c'
    edit(path, '#include "game/auto/m2c_prelude.h"', '#include "game/auto/m2c_prelude.h"\n#include "archive_entry.h"')
    edit(path, 'FE10_PROTO s8 * fn_8023DCC0(char *);', 'FE10_PROTO FE * fn_8023DCC0(char *);')
    edit(path, '    s8 *temp_r3;', '    FE *temp_r3;')
    edit(path, 'return M2C_FIELD(temp_r3, s32 *, 0x50);', 'return (s32)temp_r3->flags;')

    path = auto / 'fn_8023F7EC.c'
    edit(path, '#include "game/auto/m2c_prelude.h"', '#include "game/auto/m2c_prelude.h"\n#include "archive_entry.h"')
    edit(path, 'u8* fn_8023DCC0(const char*);', 'FE* fn_8023DCC0(const char*);')
    edit(path, '    u8 *t = fn_8023DCC0(a);', '    FE *t = fn_8023DCC0(a);')
    edit(path, '        r = *(s32*)(t + 0x50) | arg1;\n        *(s32*)(t + 0x50) = r;',
         '        r = (s32)t->flags | arg1;\n        t->flags = (u32)r;')

    path = auto / 'fn_8023F838.c'
    edit(path, '#include "game/auto/m2c_prelude.h"', '#include "game/auto/m2c_prelude.h"\n#include "archive_entry.h"')
    edit(path, 'FE10_PROTO s8 * fn_8023DCC0(char *);', 'FE10_PROTO FE * fn_8023DCC0(char *);')
    edit(path, '    s8 *temp_r3;', '    FE *temp_r3;')
    edit(path, 'var_r3 = M2C_FIELD(temp_r3, s32 *, 0x50) & 0x200000;',
         'var_r3 = (s32)(temp_r3->flags & 0x200000U);')

    path = auto / 'fn_8023F880.c'
    edit(path, '#include "game/auto/m2c_prelude.h"', '#include "game/auto/m2c_prelude.h"\n#include "archive_entry.h"')
    edit(path, 's8 * fn_8023DCC0(void *);', 'FE * fn_8023DCC0(void *);')
    edit(path, '    s8 *temp_r3;', '    FE *temp_r3;')
    edit(path, 'return ((u32) M2C_FIELD(temp_r3, u32 *, 0x50) >> 0x15U) & 1;',
         'return (s32)((temp_r3->flags >> 0x15U) & 1U);')

    path = auto / 'fn_8023F8EC.c'
    edit(path, '#include "game/auto/m2c_prelude.h"',
         '#include "game/auto/m2c_prelude.h"\n#include "archive_entry.h"\n#include "archive_copy.h"')
    edit(path, 'FE10_PROTO s8 * fn_8023DCC0(char *);', 'FE10_PROTO FE * fn_8023DCC0(char *);')
    edit(path, 's32 fn_8023F8EC(', 'void *fn_8023F8EC(')
    edit(path, '    s8 *temp_r3;', '    FE *temp_r3;')
    edit(path, '    if ((temp_r3 == NULL) || ((s32) M2C_FIELD(temp_r3, u16 *, 0x54) == 0)) {\n        return 0;\n    }\n'
               '    return M2C_FIELD(temp_r3, s32 *, 0x60);',
         '    if ((temp_r3 == NULL) || (temp_r3->rc == 0)) {\n        return NULL;\n    }\n'
         f'    return {ADDRESS}(temp_r3->data);')

    path = auto / 'fn_8023FAF0.c'
    edit(path, '#include "game/auto/m2c_prelude.h"', '#include "game/auto/m2c_prelude.h"\n#include "archive_entry.h"')
    edit(path, 'FE10_PROTO s8 * fn_8023DCC0(char *);', 'FE10_PROTO FE * fn_8023DCC0(char *);')
    edit(path, '    s8 *temp_r3;', '    FE *temp_r3;')
    edit(path, 'return M2C_FIELD(temp_r3, s32 *, 0x64);', 'return (s32)temp_r3->size;')

