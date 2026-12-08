"""Save data on the native layout: the name table of the root save block, its serializer, the file headers and
the memory stream copies.

The root save block lbl_80427820 keeps its console layout (0x1BE0 bytes): the 0x300 conversation names are
32-bit window offsets, so the hashes stay at 0xC3C and the flags at 0x183C. The console embeds small objects
with a vtable (0x1C, 0x28, 0x189C, 0x18B0, 0x18C4, 0x18D0, 0x18DC) whose methods copy their 8 or 16 data bytes
raw; on PC the vtable slot stays a 32-bit hole and the data words are written big-endian, which gives the bytes
of the console file. The log (0x18F8) is written field by field for the same reason.

File headers (magic, date, CRC, use count) are big-endian in the files and are read and written as such.
Readers and writers use the native layout of MemStream (data 0, cur 8, size 0x10, owned 0x18, vtable 0x20).

fn_80246E68 (file creation) and fn_8024A410 (slot write at 0x94000) are only present as fallback objects
built from the console layouts; the save worker starts native versions instead.

The slot sections (console_format_edits) write every number big-endian through the integer stream methods and
copy only byte arrays raw. Words declared as bit fields (options, item flags) are written as their numeric value:
clang lays bit fields out from the low bit, MWCC from the high bit, so code using the declared fields sees other
bits on PC until that is settled for the whole port.
"""

from pathlib import Path

GAME = Path('src/game')
RS = GAME / 'rS_8023FD30'


def pc(old: str, new: str) -> str:
    """The original lines in the #else branch of a TARGET_PC block. Both end with a newline."""
    return f'#if TARGET_PC\n{new}#else\n{old}#endif\n'


def line_edit(edit, path: Path, indent: str, old: str, new: str) -> None:
    edit(path, f'\n{indent}{old}\n', '\n' + pc(f'{indent}{old}\n', f'{indent}{new}\n'))


def name_table_edits(edit) -> None:
    names = RS / 'fn_80245104.cpp'
    old_struct = ('struct SaveNames {\n'
                  '    u8 pad00[0x3C];\n'
                  '    const char* names[0x300];\n'
                  '    u32 hashes[0x300];\n'
                  '    u8 bits[0x60];\n'
                  '};\n')
    edit(names, old_struct, pc(old_struct,
         '/* Names are window offsets (fe10_c32): the table keeps its place in lbl_80427820. */\n'
         'struct SaveNames {\n'
         '    u8 pad00[0x3C];\n'
         '    u32 names[0x300];\n'
         '    u32 hashes[0x300];\n'
         '    u8 bits[0x60];\n'
         '};\n'
         'typedef char SaveNamesHashes[__builtin_offsetof(SaveNames, hashes) == 0xC3C ? 1 : -1];\n'
         'typedef char SaveNamesBits[__builtin_offsetof(SaveNames, bits) == 0x183C ? 1 : -1];\n'))
    old_find = ('static inline int findName(SaveNames* s, const char* name) {\n'
                '    u32 h = fn_80076D18(name);\n'
                '    SaveNames* q = s;\n'
                '    for (int i = 0; i < 0x300; i++) {\n'
                '        if (h == *(u32*)((u8*)q + 0xC3C) && fn_80291188(*(const char**)((u8*)q + 0x3C), name) == 0) {\n'
                '            return i;\n'
                '        }\n'
                '        q = (SaveNames*)((u8*)q + 4);\n'
                '    }\n'
                '    return -1;\n'
                '}\n')
    edit(names, old_find, pc(old_find,
         'static inline int findName(SaveNames* s, const char* name) {\n'
         '    u32 h = fn_80076D18(name);\n'
         '    for (int i = 0; i < 0x300; i++) {\n'
         '        if (h == s->hashes[i] && s->names[i] != 0 &&\n'
         '            fn_80291188((const char*)fe10_p32(s->names[i]), name) == 0) {\n'
         '            return i;\n'
         '        }\n'
         '    }\n'
         '    return -1;\n'
         '}\n'))
    line_edit(edit, names, '                ', 's->names[i] = name;', 's->names[i] = fe10_c32(name);')

    # The conversation tables are relocated data: big-endian counts and window offsets.
    conversations = GAME / 'rI_801DD7D4/fn_801E75B0.cpp'
    line_edit(edit, conversations, '        ', 'n = *p;', 'n = fe10_ld32(p);')
    line_edit(edit, conversations, '        ', 'n2 = *p;', 'n2 = fe10_ld32(p);')
    for offset in ('0xc', '0x20', '0x24', '0x28'):
        line_edit(edit, conversations, '            ', f'fn_8024519C(s, *(int*)(e + {offset}));',
                  f'fn_8024519C(s, FE10_PTRINT(fe10_p32(fe10_ld32(e + {offset}))));')


ROOT_CREATE = '''
#if TARGET_PC
extern "C" {
extern char lbl_80380928[];
extern char lbl_80380940[];
s64 OSGetTime(void);
void* fn_80079958(u32, u32);
void fn_80079978(void*);
void fn_80078E24(void*);
void fn_80245888(void*, void*);
s32 fn_80313A38(const char*, u8, u8);
s32 fn_8031490C(const char*, void*, u8, void*, u32);
s32 fn_80313D74(void*, const void*, u32);
s32 fn_80314C40(void*);
int fn_802465E0(void*);
int fn_80247D88(void);
}
struct SaveStream {
    void* data;
    void* cur;
    u32 size;
    u32 sizeHi;
    u8 own;
    void* vt;
};
static u32 saveCrc(const u8* p, int n) {
    u32* t = (u32*)fn_80079958(0x400, 0x40);
    for (u32 i = 0; i < 0x100; i++) {
        u32 c = i;
        for (int j = 0; j < 8; j++) {
            c = (c & 1) ? (c >> 1) ^ 0xEDB88320 : c >> 1;
        }
        t[i] = c;
    }
    u32 c = 0xFFFFFFFF;
    for (int i = 0; i < n; i++) {
        c = (c >> 8) ^ t[(c ^ p[i]) & 0xFF];
    }
    fn_80079978(t);
    return c ^ 0xFFFFFFFF;
}
/* fn_80246E68: creates the save file with an empty system block, then the banner. */
extern "C" int fe10_native_80246E68(void* arg) {
    u32 info[0x24];
    char tmp[0x40];
    char name[0x40];
    SaveR* s = &lbl_80427820;
    ROOT_INIT(*s, PTS_B, FOR_B)
    *(u64*)s = 0x4645313041535953ULL;
    s->v8 = 0x20061002;
    s->vC = 7;
    *(s64*)&s->v10 = OSGetTime();
    u8* buf = (u8*)fn_80079958(0x124000, 0x40);
    void* work = fn_80079958(0x2000, 0x40);
    fn_8017F44C(buf, -1, 0x124000);
    SaveStream w = {buf, buf, 0x4000, 0, 0, lbl_80380928};
    fn_80245888(s, &w);
    if (fe10_ld32(buf) == 0x46453130 && fe10_ld32(buf + 4) == 0x41535953 && fe10_ld32(buf + 8) == 0x20061002) {
        fe10_st32(buf + 0x18, 0);
        fe10_st32(buf + 0x18, saveCrc(buf, 0x4000));
    }
    s32 err;
    do {
        err = fn_80315C6C(tmp);
        if (err != 0) goto done;
        err = fn_80315A5C(tmp);
        if (err != 0) goto done;
        fn_80290D04(name, 0x40, lbl_80372B4C + 0x70, lbl_804CAAB0, lbl_804CAAB8);
        err = fn_80313B24(name);
        if (err != 0 && err != -0xC) goto done;
        err = fn_80313A38(name, 0x3C, 0);
        if (err != 0) goto done;
        err = fn_8031490C(name, info, 2, work, 0x2000);
        if (err != 0) goto done;
        err = fn_80313D74(info, buf, 0x124000);
        if (err != 0x124000) {
            if (err == 0) {
                err = -8;
            }
            fn_80314C40(info);
            goto done;
        }
        err = fn_80314C40(info);
        if (err != 0) goto done;
        fn_802465E0(arg);
        err = lbl_804CBFCC;
        if (err != 0) goto done;
        fn_80247D88();
        err = lbl_804CBFCC;
    done:
        lbl_804CBFCC = err;
    } while (err == -3);
    fn_80079978(buf);
    fn_80079978(work);
    w.vt = lbl_80380940;
    if (w.own) {
        fn_80078E24(w.data);
        w.data = 0;
        w.own = 0;
    }
    return 0;
}
#endif
'''


def root_block_edits(edit) -> None:
    root = RS / 'fn_80244D90.cpp'
    edit(root, '    const char* names[0x300];\n    u32 hashes[0x300];\n',
         pc('    const char* names[0x300];\n', '    u32 names[0x300];\n') + '    u32 hashes[0x300];\n')
    edit(root, '    u8 v1BC8;\n    s8 v1BC9;\n};\n',
         '    u8 v1BC8;\n    s8 v1BC9;\n};\n'
         '#if TARGET_PC\n'
         'typedef char SaveRootNames[__builtin_offsetof(SaveR, hashes) == 0xC3C ? 1 : -1];\n'
         'typedef char SaveRootBits[__builtin_offsetof(SaveR, bits) == 0x183C ? 1 : -1];\n'
         'typedef char SaveRootLog[__builtin_offsetof(SaveR, log) == 0x18F8 ? 1 : -1];\n'
         'typedef char SaveRootTail[__builtin_offsetof(SaveR, v1BC8) == 0x1BC8 ? 1 : -1];\n'
         '#endif\n')
    tail = ('    done:\n        lbl_804CBFCC = err;\n    } while (err == -3);\n    return 0;\n}\n}\n')
    edit(root, tail, tail + ROOT_CREATE)


SAVE_ROOT = '''class SObj {
public:
    virtual void wr(void*);
    virtual void rd(void*);
};
struct SaveRoot {
    u64 magic;
    u32 date;
    u32 ver;
    u64 v10;
    u32 v18;
    SObj o1C;
    u8 pad20[8];
    SObj o28;
    u8 pad2C[0x183C - 0x2C];
    u8 a183C[0x60];
    SObj o189C;
    u8 pad18A0[0x10];
    SObj o18B0;
    u8 pad18B4[0x10];
    SObj o18C4;
    u8 pad18C8[8];
    SObj o18D0;
    u8 pad18D4[8];
    SObj o18DC;
    u8 pad18E0[8];
'''

SAVE_ROOT_PC = '''/* The vtable slots of the embedded bit sets stay 32-bit holes: the block keeps its console layout. */
struct SaveRoot {
    u64 magic;
    u32 date;
    u32 ver;
    u64 v10;
    u32 v18;
    u32 vt1C;
    u32 bits20[2];
    u32 vt28;
    u32 bits2C[4];
    u8 pad3C[0x183C - 0x3C];
    u8 a183C[0x60];
    u32 vt189C;
    u32 bits18A0[4];
    u32 vt18B0;
    u32 bits18B4[4];
    u32 vt18C4;
    u32 bits18C8[2];
    u32 vt18D0;
    u32 bits18D4[2];
    u32 vt18DC;
    u32 bits18E0[2];
'''

SAVE_ROOT_HELPERS = '''#if TARGET_PC
typedef char SaveRootWords[__builtin_offsetof(SaveRoot, v18E8) == 0x18E8 ? 1 : -1];
typedef char SaveRootLog[__builtin_offsetof(SaveRoot, a18F8) == 0x18F8 ? 1 : -1];
typedef char SaveRootBanner[__builtin_offsetof(SaveRoot, v1BCC) == 0x1BCC ? 1 : -1];
struct SaveLogEntry {
    u64 id;
    s8 type;
    u8 sub;
    u16 v;
    u32 a;
    u64 x;
};
typedef char SaveLogEntrySize[sizeof(SaveLogEntry) == 0x18 ? 1 : -1];
static inline void putWords(void* st, const u32* w, int n) {
    for (int i = 0; i < n; i++) {
        fn_8008A5E4(st, w[i]);
    }
}
static inline void getWords(void* st, u32* w, int n) {
    for (int i = 0; i < n; i++) {
        w[i] = fn_8008A1DC(st);
    }
}
static inline void putLog(void* st, const u8* log) {
    const SaveLogEntry* e = (const SaveLogEntry*)log;
    for (int i = 0; i < 30; i++) {
        fn_8008A628(st, e[i].id);
        fn_8008A5AC(st, (u8)e[i].type);
        fn_8008A5AC(st, e[i].sub);
        fn_8008A5C0(st, e[i].v);
        fn_8008A5E4(st, e[i].a);
        fn_8008A628(st, e[i].x);
    }
}
static inline void getLog(void* st, u8* log) {
    SaveLogEntry* e = (SaveLogEntry*)log;
    for (int i = 0; i < 30; i++) {
        e[i].id = fn_8008A22C(st);
        e[i].type = (s8)fn_8008A1A0(st);
        e[i].sub = fn_8008A1A0(st);
        e[i].v = fn_8008A1B4(st);
        e[i].a = fn_8008A1DC(st);
        e[i].x = fn_8008A22C(st);
    }
}
#endif
'''

ROOT_WRITE = '''    s->o1C.wr(st);
    s->o28.wr(st);
    fn_8008A780(st, 0x60, s->a183C);
    s->o189C.wr(st);
    s->o18B0.wr(st);
    s->o18C4.wr(st);
    s->o18D0.wr(st);
    s->o18DC.wr(st);
'''

ROOT_WRITE_PC = '''    putWords(st, s->bits20, 2);
    putWords(st, s->bits2C, 4);
    fn_8008A780(st, 0x60, s->a183C);
    putWords(st, s->bits18A0, 4);
    putWords(st, s->bits18B4, 4);
    putWords(st, s->bits18C8, 2);
    putWords(st, s->bits18D4, 2);
    putWords(st, s->bits18E0, 2);
'''

ROOT_READ = '''    s->o1C.rd(st);
    s->o28.rd(st);
    fn_8008A43C(st, 0x60, s->a183C);
    if (s->ver >= 5) {
        s->o189C.rd(st);
    }
    s->o18B0.rd(st);
    s->o18C4.rd(st);
    s->o18D0.rd(st);
    s->o18DC.rd(st);
'''

ROOT_READ_PC = '''    getWords(st, s->bits20, 2);
    getWords(st, s->bits2C, 4);
    fn_8008A43C(st, 0x60, s->a183C);
    if (s->ver >= 5) {
        getWords(st, s->bits18A0, 4);
    }
    getWords(st, s->bits18B4, 4);
    getWords(st, s->bits18C8, 2);
    getWords(st, s->bits18D4, 2);
    getWords(st, s->bits18E0, 2);
'''


def root_stream_edits(edit) -> None:
    stream = RS / 'fn_80245888.cpp'
    edit(stream, SAVE_ROOT, pc(SAVE_ROOT, SAVE_ROOT_PC))
    edit(stream, '    u32 v1BCC;\n};\n', '    u32 v1BCC;\n};\n' + SAVE_ROOT_HELPERS)
    edit(stream, ROOT_WRITE, pc(ROOT_WRITE, ROOT_WRITE_PC))
    edit(stream, ROOT_READ, pc(ROOT_READ, ROOT_READ_PC))
    line_edit(edit, stream, '    ', 'fn_8008A780(st, 0x2D0, s->a18F8);', 'putLog(st, s->a18F8);')
    line_edit(edit, stream, '    ', 'fn_8008A43C(st, 0x2D0, s->a18F8);', 'getLog(st, s->a18F8);')

    # Raw block copies move the stream cursor, a pointer at offset 8 of the native MemStream.
    for name, copy in (('8008A43C', '__builtin_memcpy(arg2, *cursor, (__SIZE_TYPE__)arg1);'),
                       ('8008A780', '__builtin_memcpy(*cursor, arg2, (__SIZE_TYPE__)arg1);')):
        path = GAME / f'auto/80080000/fn_{name}.c'
        source = 'memcpy(arg2, M2C_FIELD(arg0, s32 *, 4), arg1);' if name == '8008A43C' else \
            'memcpy(M2C_FIELD(arg0, s32 *, 4), arg2, arg1);'
        old = (f'    {source}\n'
               '    M2C_FIELD(arg0, s32 *, 4) = (s32) (M2C_FIELD(arg0, s32 *, 4) + arg1);\n')
        edit(path, old, pc(old, '    u8 **cursor = (u8 **)(arg0 + sizeof(void *));\n'
                                f'    {copy}\n'
                                '    *cursor += arg1;\n'))


SAVE_HEADER = '''struct SaveHeader {
    u64 magic;
    u32 date;
    u8 pad0C[0xC];
    u32 crc;
};
'''

SAVE_HEADER_HELPER = '''#if TARGET_PC
static inline u64 saveLd64(const void* p) {
    return ((u64)fe10_ld32(p) << 32) | fe10_ld32((const u8*)p + 4);
}
#endif
'''

READER_PC = '''struct Reader {
    Reader() : data(0), cur(0), size(0), sizeHi(0), own(0), vt(0) {}
    void* data;
    void* cur;
    u32 size;
    u32 sizeHi;
    u8 own;
    void* vt;
};
'''

READER = '''struct Reader {
    void* data;
    void* cur;
    u32 size;
    u8 own;
    u8 pad0D[3];
    void* vt;
'''

SYSTEM_CHECK = ('if (buf->magic == 0x4645313041535953ULL && buf->date == 0x20061002) {',
                'if (saveLd64(&buf->magic) == 0x4645313041535953ULL && fe10_ld32(&buf->date) == 0x20061002) {')
SLOT_CHECK = ('if (buf2->magic == 0x4645313041444154ULL && buf2->date == 0x20060920) {',
              'if (saveLd64(&buf2->magic) == 0x4645313041444154ULL && fe10_ld32(&buf2->date) == 0x20060920) {')
SYSTEM_SEAL = ('buf->crc = crcCalc(t, (u8*)buf, 0x4000);', 'fe10_st32(&buf->crc, crcCalc(t, (u8*)buf, 0x4000));')
SLOT_SEAL = ('buf2->crc = crcCalc(t, (u8*)buf2, 0x18000);', 'fe10_st32(&buf2->crc, crcCalc(t, (u8*)buf2, 0x18000));')

SLOT_94000 = '''
#if TARGET_PC
/* fn_8024A410: like fn_80248CCC for the slots at 0x94000, keeping the slot number of the system data. */
extern "C" int fe10_native_8024A410(s8* arg) {
    BOOL ok;
    u8* data;
    SaveHeader* buf;
    SaveHeader* buf2;
    SysHeader* sys;
    void* work;
    s32 err;
    fn_80246ADC();
    sys = &lbl_80429400;
    data = lbl_80427820;
    sys->pad31[0] = 1;
    sys->pad31[1] = sys->v30;
    sys->count++;
    data[0x1BC9] = sys->v30;
    buf = (SaveHeader*)fn_80079958(0x4000, 0x40);
    buf2 = (SaveHeader*)lbl_804CBFD0;
    work = fn_80079958(0x2000, 0x40);
    fn_8017F44C(buf, -1, 0x4000);
    fn_8017F44C(buf2, -1, 0x18000);
    {
        Reader w;
        w.vt = lbl_80380928;
        w.data = buf;
        w.cur = buf;
        w.size = 0x4000;
        fn_80245888(data, &w);
        if (saveLd64(&buf->magic) == 0x4645313041535953ULL && fe10_ld32(&buf->date) == 0x20061002) {
            u32* t = crcTableNew();
            buf->crc = 0;
            fe10_st32(&buf->crc, crcCalc(t, (u8*)buf, 0x4000));
            fn_80079978(t);
        }
        w.vt = lbl_80380940;
    }
    {
        Reader w;
        ok = 0;
        w.vt = lbl_80380928;
        w.data = buf2;
        w.cur = buf2;
        w.size = 0x18000;
        fn_8024BD18(&w);
        if (saveLd64(&buf2->magic) == 0x4645313041444154ULL && fe10_ld32(&buf2->date) == 0x20060920) {
            ok = 1;
        }
        if (ok) {
            u32* t = crcTableNew();
            buf2->crc = 0;
            fe10_st32(&buf2->crc, crcCalc(t, (u8*)buf2, 0x18000));
            fn_80079978(t);
        }
        w.vt = lbl_80380940;
    }
    do {
        WRITE_FILE__rd_fn_80248154(*arg * 0x18000 + 0x94000, buf2)
    done:
        lbl_804CBFCC = err;
    } while (err == -3);
    fn_80079978(buf);
    fn_80079978(work);
    return 0;
}
#endif
'''


def header_edits(edit) -> None:
    for name in ('fn_802479A8.cpp', 'fn_80248154.cpp', 'fn_80248CCC.c', 'fn_8024953C.cpp'):
        path = RS / name
        edit(path, SAVE_HEADER, SAVE_HEADER + SAVE_HEADER_HELPER)
        reader = READER + ('    u8 pad14[4];\n};\n' if name == 'fn_802479A8.cpp' else '};\n')
        edit(path, reader, pc(reader, READER_PC))
        if name != 'fn_80248CCC.c':
            line_edit(edit, path, '    ', 'if (h->magic == m && h->date == d) {',
                      'if (saveLd64(&h->magic) == m && fe10_ld32(&h->date) == d) {')
            line_edit(edit, path, '    ', 'return stored == got;', 'return fe10_ld32(&stored) == got;')
    line_edit(edit, RS / 'fn_802479A8.cpp', '        ', *SYSTEM_SEAL)
    for name in ('fn_80248154.cpp', 'fn_80248CCC.c'):
        path = RS / name
        line_edit(edit, path, '        ', *SYSTEM_CHECK)
        line_edit(edit, path, '        ', *SLOT_CHECK)
        line_edit(edit, path, '            ', *SYSTEM_SEAL)
        line_edit(edit, path, '            ', *SLOT_SEAL)
    copy = RS / 'fn_8024953C.cpp'
    line_edit(edit, copy, '        ', 'h->crc = crcCalc(t, (u8*)h, size);', 'fe10_st32(&h->crc, crcCalc(t, (u8*)h, size));')
    line_edit(edit, copy, '        ', '((DataHeader*)buf)->count++;',
              'fe10_st32(&((DataHeader*)buf)->count, fe10_ld32(&((DataHeader*)buf)->count) + 1);')

    writer = RS / 'fn_80248CCC.c'
    tail = '    fn_80079978(buf);\n    fn_80079978(work);\n    return 0;\n}\n}\n'
    edit(writer, tail, '    fn_80079978(buf);\n    fn_80079978(work);\n    return 0;\n}\n' + SLOT_94000 + '}\n')


def worker_edits(edit) -> None:
    worker = RS / 'fn_8024B450.cpp'
    edit(worker, 'int fn_8024A410(s8*);\n',
         'int fn_8024A410(s8*);\n#if TARGET_PC\nint fe10_native_80246E68(void*);\nint fe10_native_8024A410(s8*);\n#endif\n')
    line_edit(edit, worker, '    ', 'JOB_RUN(fn_80246E68)', 'JOB_RUN(fe10_native_80246E68)')
    line_edit(edit, worker, '', 'JOB_A(8024BA84, fn_8024A410)', 'JOB_A(8024BA84, fe10_native_8024A410)')


def stream_primitive_edits(edit) -> None:
    """The string and fill writers move the cursor of the native MemStream, like the block copies."""
    folder = GAME / 'auto/80080000'
    old = ('    temp_r31 = strlen(arg1);\n'
           '    strcpy(M2C_FIELD(arg0, s32 *, 4), arg1);\n'
           '    M2C_FIELD(arg0, s32 *, 4) = (s32) (temp_r31 + M2C_FIELD(arg0, s32 *, 4) + 1);\n')
    edit(folder / 'fn_8008A71C.c', old, pc(old,
         '    u8 **cursor = (u8 **)(arg0 + sizeof(void *));\n'
         '    __SIZE_TYPE__ length = __builtin_strlen((const char *)arg1) + 1;\n'
         '    (void)temp_r31;\n'
         '    __builtin_memcpy(*cursor, arg1, length);\n'
         '    *cursor += length;\n'))
    old = ('    memset(M2C_FIELD(arg0, s32 *, 4), arg2, arg1);\n'
           '    M2C_FIELD(arg0, s32 *, 4) = (s32) (M2C_FIELD(arg0, s32 *, 4) + arg1);\n')
    edit(folder / 'fn_8008A7D0.c', old, pc(old,
         '    u8 **cursor = (u8 **)(arg0 + sizeof(void *));\n'
         '    __builtin_memset(*cursor, arg2, (__SIZE_TYPE__)arg1);\n'
         '    *cursor += arg1;\n'))


def slot_system_edits(edit) -> None:
    """Slot system data (fn_80245E44/fn_80245F9C): the word at 0x40 and the two option words at 0x44 are
    numbers (fn_80060914 tests bit 3 of the first, fn_800609D8 sets 0x80 in the second): big-endian."""
    stream = RS / 'fn_80245888.cpp'
    edit(stream, '    fn_8008A780(st, 4, &s->v40);\n', pc('    s->o3C.wr(st);\n', '    fn_8008A5E4(st, s->v40);\n'))
    edit(stream, '    fn_8008A43C(st, 4, &s->v40);\n', pc('    s->o3C.rd(st);\n', '    s->v40 = fn_8008A1DC(st);\n'))

    writer = GAME / 'auto/80100000/fn_8010940C.c'
    old = '    fn_8008A780(arg1, 8, arg0);\n'
    edit(writer, old, pc(old, '    fn_8008A5E4(arg1, *(u32 *)arg0);\n    fn_8008A5E4(arg1, *(u32 *)(arg0 + 4));\n'))
    reader = GAME / 'rP_80105B04/fn_8010940C.cpp'
    old = '    fn_8008A43C(r, 8, o);\n'
    edit(reader, old, pc(old, '    ((u32*)o)[0] = fn_8008A1DC(r);\n    ((u32*)o)[1] = fn_8008A1DC(r);\n'))

    # fn_80245D00 builds the slot header in memory; fn_80245E44 writes its magic as one u64.
    old = '    s->v04 = 0x41444154;\n    s->v00 = 0x46453130;\n'
    edit(RS / 'fn_802414B4.cpp', old, pc(old,
         '    {\n'
         '        u64 magic = 0x4645313041444154ULL;\n'
         '        __builtin_memcpy(&s->v00, &magic, sizeof(magic));\n'
         '    }\n'))


GAME_STATE_OBJECTS = '''    SaveObj od8;
    u8 pdc[0x10];
    SaveObj oec;
    u8 pf0[0x10];
    SaveObj o100;
    u8 p104[0x30];
'''

GAME_STATE_OBJECTS_PC = '''    u32 vtD8;
    u32 bitsDC[4];
    u32 vtEC;
    u32 bitsF0[4];
    u32 vt100;
    u32 bits104[12];
'''

GAME_STATE_HELPERS = '''#if TARGET_PC
/* lbl_803CAB38 keeps its console layout; the bit set objects are a 32-bit vtable hole and words. */
typedef char SaveDataBitsDC[__builtin_offsetof(SaveData, bitsDC) == 0xDC ? 1 : -1];
typedef char SaveDataRecords[__builtin_offsetof(SaveData, a134) == 0x134 ? 1 : -1];
typedef char SaveDataBits[__builtin_offsetof(SaveData, bits) == 0x544 ? 1 : -1];
typedef char SaveDataPairs[__builtin_offsetof(SaveData, n954) == 0x954 ? 1 : -1];
struct SaveRecord { u8 b0, b1; u16 h2; u32 w4; s16 h8; s16 ha; int wc; };
typedef char SaveRecordSize[sizeof(SaveRecord) == 0x10 ? 1 : -1];
static inline void putWords(void* s, const u32* w, int n) {
    for (int i = 0; i < n; i++) {
        fn_8008A5E4(s, w[i]);
    }
}
static inline void getWords(void* s, u32* w, int n) {
    for (int i = 0; i < n; i++) {
        w[i] = fn_8008A1DC(s);
    }
}
static inline void putHalves(void* s, const u16* h, int n) {
    for (int i = 0; i < n; i++) {
        fn_8008A5C0(s, h[i]);
    }
}
static inline void getHalves(void* s, u16* h, int n) {
    for (int i = 0; i < n; i++) {
        h[i] = fn_8008A1B4(s);
    }
}
static inline void putRecords(void* s, const u8* table) {
    const SaveRecord* e = (const SaveRecord*)table;
    for (int i = 0; i < 0x3c; i++) {
        fn_8008A5AC(s, e[i].b0);
        fn_8008A5AC(s, e[i].b1);
        fn_8008A5C0(s, e[i].h2);
        fn_8008A5E4(s, e[i].w4);
        fn_8008A5C0(s, (u16)e[i].h8);
        fn_8008A5C0(s, (u16)e[i].ha);
        fn_8008A5E4(s, (u32)e[i].wc);
    }
}
#endif
'''

RECORD_HELPERS = '''#if TARGET_PC
u8 fn_8008A1A0(void*);
u16 fn_8008A1B4(void*);
u32 fn_8008A1DC(void*);
static inline void readRecordHead(void* s, u8* b0, u8* b1, u16* h2, u32* w4) {
    *b0 = fn_8008A1A0(s);
    *b1 = fn_8008A1A0(s);
    *h2 = fn_8008A1B4(s);
    *w4 = fn_8008A1DC(s);
}
/* Person records are relocated game data: their id at 0x1C stays big-endian. */
static inline s16 personId(const void* p) {
    const u8* b = (const u8*)p;
    return (s16)(b[0x1c] << 8 | b[0x1d]);
}
#endif
'''


def game_state_edits(edit) -> None:
    """Game data lbl_803CAB38 (fn_80062AE8/fn_80062DE0) and its clear records (fn_800601E4)."""
    state = GAME / 'rC2_8005259C/fn_80062AE8.cpp'
    edit(state, GAME_STATE_OBJECTS, pc(GAME_STATE_OBJECTS, GAME_STATE_OBJECTS_PC))
    edit(state, 'extern "C" void fn_80062AE8(SaveData* g, void* s) {',
         GAME_STATE_HELPERS + 'extern "C" void fn_80062AE8(SaveData* g, void* s) {')
    line_edit(edit, state, '    ', 'fn_8008A780(s, 0x10, g);', 'putHalves(s, (const u16*)g->h0, 8);')
    line_edit(edit, state, '    ', 'fn_8008A780(s, 6, &g->h94);', 'putHalves(s, &g->h94, 3);')
    old = '    g->od8.v08(s);\n    g->oec.v08(s);\n'
    edit(state, old, pc(old, '    putWords(s, g->bitsDC, 4);\n    putWords(s, g->bitsF0, 4);\n'))
    line_edit(edit, state, '    ', 'fn_8008A780(s, 0x3c0, g->a554);', 'putRecords(s, g->a554);')
    line_edit(edit, state, '    ', 'g->o100.v08(s);', 'putWords(s, g->bits104, 12);')
    line_edit(edit, state, '    ', 'fn_8008A43C(s, 0x10, g);', 'getHalves(s, (u16*)g->h0, 8);')
    line_edit(edit, state, '        ', 'fn_8008A43C(s, 6, &g->h94);', 'getHalves(s, &g->h94, 3);')
    old = '    g->od8.v0C(s);\n    g->oec.v0C(s);\n'
    edit(state, old, pc(old, '    getWords(s, g->bitsDC, 4);\n    getWords(s, g->bitsF0, 4);\n'))
    line_edit(edit, state, '    ', 'g->o100.v0C(s);', 'getWords(s, g->bits104, 12);')

    records = GAME / 'rC2_8005259C/fn_800601E4.cpp'
    edit(records, 'RE* fn_8010B1D8(void*);\n', 'RE* fn_8010B1D8(void*);\n' + RECORD_HELPERS)
    line_edit(edit, records, '            ', 'fn_8008A43C(s, 8, t);', 'readRecordHead(s, &t->b0, &t->b1, &t->h2, &t->w4);')
    line_edit(edit, records, '            ', 'fn_8008A43C(s, 0x10, &o);',
              'readRecordHead(s, &o.b0, &o.b1, &o.h2, &o.w4); o.h8 = (s16)fn_8008A1B4(s); '
              'o.ha = (s16)fn_8008A1B4(s); fn_8008A1DC(s);')
    old = '        fn_8008A43C(s, 0x3c0, t);\n'
    edit(records, old, pc(old,
         '        for (int k = 0; k < 0x3c; k++) {\n'
         '            readRecordHead(s, &t[k].b0, &t[k].b1, &t[k].h2, &t[k].w4);\n'
         '            t[k].h8 = (s16)fn_8008A1B4(s);\n'
         '            t[k].ha = (s16)fn_8008A1B4(s);\n'
         '            t[k].wc = (int)fn_8008A1DC(s);\n'
         '        }\n'))
    line_edit(edit, records, '                    ', 't->h8 = fn_8010B1D8(fn_80244470(x, t->h8))->h1c;',
              't->h8 = personId(fn_8010B1D8(fn_80244470(x, t->h8)));')


UNIT_HELPERS = '''#if TARGET_PC
extern void fn_8008A5E4(void*, u32);
extern u32 fn_8008A1DC(void*);
/* Person and job records are relocated game data: their ids stay big-endian. */
static inline u16 saveDataId(const void* record, int offset) {
    const u8* p = (const u8*)record + offset;
    return (u16)(p[0] << 8 | p[1]);
}
static inline void putUnitWords(void* s, const u32* w, int n) {
    for (int i = 0; i < n; i++) {
        fn_8008A5E4(s, w[i]);
    }
}
static inline void getUnitWords(void* s, u32* w, int n) {
    for (int i = 0; i < n; i++) {
        w[i] = fn_8008A1DC(s);
    }
}
#endif
'''


def unit_edits(edit) -> None:
    """Units (fn_80121700/fn_80121A28), their status halves, counters, items, and the array walk."""
    units = GAME / 'rH_80112B48/fn_801213D0.cpp'
    edit(units, 'extern Person* fn_8012E390(Unit*);\n', 'extern Person* fn_8012E390(Unit*);\n' + UNIT_HELPERS)
    line_edit(edit, units, '        ', 'fn_8008A5C0(s, p->id);', 'fn_8008A5C0(s, saveDataId(p, 0x1c));')
    line_edit(edit, units, '        ', 'fn_8008A5C0(s, U16(u->job, 0xec));', 'fn_8008A5C0(s, saveDataId(u->job, 0xec));')
    line_edit(edit, units, '        ', 'fn_8008A780(s, 8, &u->flags);', 'putUnitWords(s, &u->flags108, 2);')
    line_edit(edit, units, '    ', 'fn_8008A43C(s, 8, &u->flags);', 'getUnitWords(s, &u->flags108, 2);')
    line_edit(edit, units, '            ', 'fn_8008A780(s, sizeof(u->bitset2ECWords), u->bitset2ECWords);',
              'putUnitWords(s, u->bitset2ECWords, 3);')
    line_edit(edit, units, '        ', 'fn_8008A43C(s, sizeof(u->bitset2ECWords), u->bitset2ECWords);',
              'getUnitWords(s, u->bitset2ECWords, 3);')
    line_edit(edit, units, '            ', 'fn_8008A5C0(s, fn_8012E390(u) ? fn_8012E390(u)->id : 0);',
              'fn_8008A5C0(s, fn_8012E390(u) ? saveDataId(fn_8012E390(u), 0x1c) : 0);')
    for k in range(3):
        words = f'u->supportBitsetWords[{k}]'
        line_edit(edit, units, '            ', f'fn_8008A780(s, sizeof({words}), {words});',
                  f'putUnitWords(s, {words}, 3);')
        line_edit(edit, units, '        ', f'fn_8008A43C(s, sizeof({words}), {words});',
                  f'getUnitWords(s, {words}, 3);')

    # Status (two u16 at 0x110) and the twelve s16 counters at 0x2D4: only the unit serializers call these.
    for name, count, size in (('801093EC', 2, 4), ('80111210', 12, 0x18)):
        path = GAME / f'auto/{name[:4]}0000/fn_{name}.c'
        edit(path, 'FE10_PROTO void fn_8008A780(char *, int, void *);\n',
             'FE10_PROTO void fn_8008A780(char *, int, void *);\nFE10_PROTO void fn_8008A5C0(void *, unsigned short);\n')
        old = f'    fn_8008A780(arg1, {size if size < 10 else hex(size)}, arg0);\n'
        edit(path, old, pc(old, f'    for (int i = 0; i < {count}; i++) {{\n'
                                 '        fn_8008A5C0(arg1, ((u16 *)arg0)[i]);\n'
                                 '    }\n'))
    for name, count, size in (('801093FC', 2, 4), ('80111220', 12, 0x18)):
        path = GAME / f'auto/{name[:4]}0000/fn_{name}.c'
        edit(path, 'FE10_PROTO void fn_8008A43C(char *, int, void *);\n',
             'FE10_PROTO void fn_8008A43C(char *, int, void *);\nFE10_PROTO unsigned short fn_8008A1B4(void *);\n')
        old = f'    fn_8008A43C(arg1, {size if size < 10 else hex(size)}, arg0);\n'
        edit(path, old, pc(old, f'    for (int i = 0; i < {count}; i++) {{\n'
                                 '        ((u16 *)arg0)[i] = fn_8008A1B4(arg1);\n'
                                 '    }\n'))

    old = ('        fn_80121700((Unit*)((u8*)lbl_804CB810 + off), w);\n'
           '        off += 0x3f0;\n')
    edit(GAME / 'rH_80112B48/fn_8012D280.cpp', old, pc(old, '        fn_80121700(&lbl_804CB810[i], w);\n'))


ITEM_WRITE = '''    fn_8008A5C0(arg1, M2C_FIELD(temp_r5, u16 *, 0xE));
    fn_8008A5C0(arg1, M2C_FIELD(arg0, u16 *, 4));
    if (((u8) M2C_FIELD(arg0, u8 *, 5) >> 5U) & 1) {
        fn_8008A71C(arg1, arg0 + 6);
        fn_8008A5AC(arg1, M2C_FIELD(arg0, u8 *, 0x1E));
        fn_8008A5AC(arg1, M2C_FIELD(arg0, u8 *, 0x1F));
        fn_8008A5AC(arg1, M2C_FIELD(arg0, u8 *, 0x20));
        fn_8008A5AC(arg1, M2C_FIELD(arg0, u8 *, 0x21));
        fn_8008A5AC(arg1, M2C_FIELD(arg0, u8 *, 0x22));
        fn_8008A5AC(arg1, M2C_FIELD(arg0, u8 *, 0x23));
        fn_8008A5AC(arg1, M2C_FIELD(arg0, u8 *, 0x24));
        fn_8008A5AC(arg1, M2C_FIELD(arg0, u8 *, 0x25));
    }
'''

ITEM_WRITE_PC = '''    {
        /* Native slot: the item pointer takes 8 bytes, the other fields follow at their console offsets + 4.
           The item record is relocated game data: its index at 0xE stays big-endian. */
        const u8 *item = (const u8 *)temp_r5;
        const u8 *slot = (const u8 *)arg0 + sizeof(void *) - 4;
        int i;
        fn_8008A5C0(arg1, (unsigned short)(item[0xE] << 8 | item[0xF]));
        fn_8008A5C0(arg1, (unsigned short)(slot[4] << 8 | slot[5]));
        if ((slot[5] >> 5U) & 1) {
            fn_8008A71C((char *)arg1, (char *)slot + 6);
            for (i = 0x1E; i <= 0x25; i++) {
                fn_8008A5AC((char *)arg1, (char)slot[i]);
            }
        }
    }
'''

ITEM_READ = '''    *(u16*)&s->uses = fn_8008A1B4(r);
    if (s->f20) {
'''

ITEM_READ_PC = '''    {
        /* The flag byte follows the uses; bit 0x20 marks a forged item, as the writer tests it. */
        u16 v = fn_8008A1B4(r);
        s->uses = (u8)(v >> 8);
        ((u8*)&s->uses)[1] = (u8)v;
    }
    if (((u8*)&s->uses)[1] & 0x20) {
'''


def item_edits(edit) -> None:
    """Item slots (fn_80111D68/fn_80111E48), for unit inventories and the convoy."""
    edit(GAME / 'auto/80110000/fn_80111D68.c', ITEM_WRITE, pc(ITEM_WRITE, ITEM_WRITE_PC))
    reader = GAME / 'rP_80105B04/fn_801116B8.cpp'
    line_edit(edit, reader, '        ', 'r->pos += 2;', 'fn_8008A1B4(r);')
    edit(reader, ITEM_READ, pc(ITEM_READ, ITEM_READ_PC))


NAME_TABLE_MACRO = '''#define TBL(ofs, skip) { \\
    int n = 0; \\
    const char** p = fn_80077064(lbl_80372B4C + ofs); \\
    const char** q = p; \\
    while (*q != 0) { q++; n++; } \\
    fn_8008A5E4(s, n); \\
    while (*p != 0) { fn_8008A71C(s, *p + skip); p++; } \\
}
'''

NAME_TABLE_MACRO_PC = '''/* Data tables and record names are relocated game data: big-endian 32-bit window offsets. */
static inline const char* recordName(const void* record) {
    return (const char*)fe10_p32(fe10_ld32(record));
}
static inline const char* recordSuffix(const void* record) {
    return __builtin_strchr(recordName(record), '_') + 1;
}
#define TBL(ofs, skip) { \\
    int n = 0; \\
    const u8* p = (const u8*)fn_80077064(lbl_80372B4C + ofs); \\
    const u8* q = p; \\
    while (fe10_ld32(q) != 0) { q += 4; n++; } \\
    fn_8008A5E4(s, n); \\
    while (fe10_ld32(p) != 0) { fn_8008A71C(s, (const char*)fe10_p32(fe10_ld32(p)) + skip); p += 4; } \\
}
'''


def name_list_edits(edit) -> None:
    """Id tables of the slot (fn_80242920): the names of the game's persons, jobs, items, skills and tables."""
    names = RS / 'fn_80242920.cpp'
    edit(names, NAME_TABLE_MACRO, pc(NAME_TABLE_MACRO, NAME_TABLE_MACRO_PC))
    for old, new in (('fn_80118DE8(fn_8010B1B4(i))', 'recordName(fn_8010B1B4(i)) + 4'),
                     ('fn_8011927C(fn_8010B1DC(i))', 'recordSuffix(fn_8010B1DC(i))'),
                     ('fn_8010F5B4(fn_8010B204(i))', 'recordSuffix(fn_8010B204(i))'),
                     ('fn_8011A028(fn_8010B22C(i))', 'recordSuffix(fn_8010B22C(i))')):
        line_edit(edit, names, '        ', f'fn_8008A71C(s, {old});', f'fn_8008A71C(s, {new});')


COUNTER_HELPERS = '''#if TARGET_PC
/* lbl_803E9288: six s16 counters (fn_8008E3B4), big-endian in the file. */
void fn_8008A5C0(void*, u16);
u16 fn_8008A1B4(void*);
static inline void putCounters(void* st) {
    const u16* h = (const u16*)lbl_803E9288;
    for (int i = 0; i < 6; i++) {
        fn_8008A5C0(st, h[i]);
    }
}
static inline void getCounters(void* st) {
    u16* h = (u16*)lbl_803E9288;
    for (int i = 0; i < 6; i++) {
        h[i] = fn_8008A1B4(st);
    }
}
#endif
'''


def tail_edits(edit) -> None:
    """Counters lbl_803E9288, the two words of fn_8017DA3C, and the conversation room's save pointer."""
    top = RS / 'fn_8024BCAC.cpp'
    edit(top, 'int fn_8024BCAC(void) {', COUNTER_HELPERS + 'int fn_8024BCAC(void) {')
    line_edit(edit, top, '    ', 'fn_8008A780(st, 0xC, lbl_803E9288);', 'putCounters(st);')
    line_edit(edit, top, '    ', 'fn_8008A43C(st, 0xC, lbl_803E9288);', 'getCounters(st);')
    snapshot = GAME / 'auto/80240000/fn_8024C434.c'
    edit(snapshot, 'FE10_PROTO void fn_8008A43C(char *, int, void *);\n',
         'FE10_PROTO void fn_8008A43C(char *, int, void *);\nFE10_PROTO unsigned short fn_8008A1B4(void *);\n')
    old = '    fn_8008A43C(arg0, 0xC, lbl_803E9288);\n'
    edit(snapshot, old, pc(old, '    {\n'
                                '        int i;\n'
                                '        for (i = 0; i < 6; i++) {\n'
                                '            ((u16 *)lbl_803E9288)[i] = fn_8008A1B4(arg0);\n'
                                '        }\n'
                                '    }\n'))

    # lbl_804CB8D0 and lbl_804CB8D4 are two separate s32 (fn_8017F3F0 clears both).
    folder = GAME / 'auto/80170000'
    old = 'void fn_8017DA3C(void *a) { fn_8008A780(a, 8, lbl_804CB8D0); }\n'
    edit(folder / 'fn_8017DA3C.c', old, pc(old,
         'FE10_PROTO void fn_8008A5E4(void *, unsigned int);\n'
         'extern u32 lbl_804CB8D4;\n'
         'void fn_8017DA3C(void *a) {\n'
         '    fn_8008A5E4(a, *(u32 *)lbl_804CB8D0);\n'
         '    fn_8008A5E4(a, lbl_804CB8D4);\n'
         '}\n'))
    old = 'void fn_8017DA48(void *a){ fn_8008A43C(a, 8, lbl_804CB8D0); }\n'
    edit(folder / 'fn_8017DA48.c', old, pc(old,
         'FE10_PROTO unsigned int fn_8008A1DC(void *);\n'
         'extern u32 lbl_804CB8D4;\n'
         'void fn_8017DA48(void *a) {\n'
         '    *(u32 *)lbl_804CB8D0 = fn_8008A1DC(a);\n'
         '    lbl_804CB8D4 = fn_8008A1DC(a);\n'
         '}\n'))

    # fn_8027CE60 and fn_8027D14C store the root save block pointer whole.
    room = GAME / 'rN_8025EEF0/fn_8026FB6C.cpp'
    line_edit(edit, room, '        ', 'return fn_80245368(*(int*)(lbl_804CC06C + 8), a);',
              'return fn_80245368(FE10_PTRINT(*(void**)(lbl_804CC06C + 8)), a);')
    line_edit(edit, room, '        ', 'return fn_80245368(*(int*)lbl_804CC074, a);',
              'return fn_80245368(FE10_PTRINT(*(void**)lbl_804CC074), a);')


def console_format_edits(edit) -> None:
    stream_primitive_edits(edit)
    slot_system_edits(edit)
    game_state_edits(edit)
    unit_edits(edit)
    item_edits(edit)
    name_list_edits(edit)
    tail_edits(edit)


def save_edits(edit) -> None:
    name_table_edits(edit)
    root_block_edits(edit)
    root_stream_edits(edit)
    header_edits(edit)
    worker_edits(edit)
    console_format_edits(edit)
