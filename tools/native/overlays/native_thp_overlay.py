"""The movie player (DolphinSDK THPPlayer sample shape, lbl_80420420) in its native layout.

docs/porting-notes.md, section 9.8.

- One player structure for every file (native-port/windows_thp_player.h): Aurora's DVDFileInfo first, eight-byte
  pointers, the header blocks converted to host order by Open. The files that reached the player by console
  offsets (SetBuffer, Close, Stop, ReadyBuffers, the getters of fn_80226BF0.cpp, Prepare) use its fields.
- The console's file statics are shared objects at fixed addresses: the queues, threads and stacks each file
  declared `static` become the DOL labels the other files already name (symbols.txt sizes match).
- The movie data stays big-endian: size words go through FE10_THP_WORD.
- Queue messages and the player's buffers are host pointers end to end (no 32-bit returns).
- Mode 1 of the AI callback keeps AX's blocks as host pointers (fe10_ai_dma_start_buffer), not
  AIGetDMAStartAddr() + 0x80000000.
- The volume curve lbl_80390B58 (u16[128], a .data label without a type in symbols.txt, so not staged by the
  link) is the SDK's 32768 (i / 127)^2 floored; tools/native/checks/check_native_thp_player.py compares it with the DOL.

Open (fn_80236384) and Prepare (fn_80236A5C) come from the fallback run: thp_fallback_sources() gives their
native edits to tools/native/fallbacks/native_fallbacks.py.
"""

from collections.abc import Callable

from native_call_overlay import Edit, GAME, automatic


UI = GAME / 'rI_801DD7D4'
PLAYER_HEADER = UI / 'fn_thp.h'
NATIVE_HEADER = '#include "windows_thp_player.h"'
# Storage of the player for the link (native_dol_data.py): sizeof(THPPlayer) in windows_thp_player.h, against the
# console's 0x200. check_native_thp_player compares the two.
ZERO_LAYOUTS: dict[str, int] = {'lbl_80420420': 720}


def pc(console: str, native: str) -> str:
    return f'#if TARGET_PC\n{native}\n#else\n{console}\n#endif'


def thp_edits(edit: Edit) -> None:
    player_header_edits(edit)
    shared_statics_edits(edit)
    movie_data_edits(edit)
    host_pointer_edits(edit)
    console_offset_edits(edit)
    audio_callback_edits(edit)


def player_header_edits(edit: Edit) -> None:
    console = 'struct THPAudioBuf { void* a0; s16* cur; u32 valid; };\nstruct THPPlayer {'
    edit(PLAYER_HEADER, console, f'#if TARGET_PC\n{NATIVE_HEADER}\n#else\n{console}')
    edit(PLAYER_HEADER, 'extern THPPlayer lbl_80420420;\n',
         'extern THPPlayer lbl_80420420;\n#endif\n'
         '/* Size words of the movie data, big-endian in the file. */\n'
         + pc('#define FE10_THP_WORD(p) (*(u32*)(p))', '#define FE10_THP_WORD(p) fe10_thp_be32(p)') + '\n'
         '/* The texture set on display: four words on the console, a structure here. */\n'
         + pc('typedef int THPShownSet;\n#define THP_SET_PLANE(ts, i) ((void*)(ts)[i])\n'
              '#define THP_SET_FRAME(ts) ((ts)[3])',
              'typedef THPTextureSet THPShownSet;\n#define THP_SET_PLANE(ts, i) ((&(ts)->y)[i])\n'
              '#define THP_SET_FRAME(ts) ((ts)->frameNumber)') + '\n')


def shared_statics_edits(edit: Edit) -> None:
    path = UI / 'fn_80236218.cpp'
    console = '#define Q (*(THPPlayer*)sT)\nstatic u8 sT[0x260];\nstatic u8 sQ[0x20];\nstatic u32 sM[8];'
    edit(path, console, pc(console, '/* The player itself and its used-texture queue. */\n'
                                    '#define sT (&lbl_80420420)\n#define sQ lbl_80420680\nstatic void* sM[8];'))
    edit(path, '    memset(sT, 0, 0x1f8);', pc('    memset(sT, 0, 0x1f8);', '    memset(sT, 0, sizeof(THPPlayer));'))

    path = UI / 'fn_802356BC.cpp'
    console = 'static u8 sThread[0x318];\nstatic u8 sStack[0x1000];\nstatic u8 sQ1[0x20];\nstatic u8 sQ2[0x20];'
    edit(path, console, pc(console, 'extern u8 lbl_8041F090[], lbl_804203A8[], lbl_804203C8[];\n'
                                    '#define sThread lbl_8041F090\n#define sStack (lbl_8041F090 + 0x318)\n'
                                    '#define sQ1 lbl_804203A8\n#define sQ2 lbl_804203C8'))

    path = UI / 'fn_80237A80.cpp'
    console = 'static u8 sFree[0x20];\nstatic u8 sRead[0x20];\nstatic u8 sRead2[0x20];\n'
    edit(path, console, pc(console.rstrip('\n'),
                           'extern u8 lbl_804209C0[], lbl_804209E0[], lbl_80420A00[], lbl_80420A98[];\n'
                           '#define sFree lbl_804209C0\n#define sRead lbl_804209E0\n#define sRead2 lbl_80420A00')
         + '\n')
    console = 'static u8 sThread[0x318];\nstatic u8 sStack[0x1000];'
    edit(path, console, pc(console, '#define sThread lbl_80420A98\n#define sStack (lbl_80420A98 + 0x318)'))

    path = UI / 'fn_80237CF8.cpp'
    console = 'static u8 sThread[0x318];\nstatic u8 sStack[0x1000];\nstatic u8 sQ1[0x20];\nstatic u8 sQ2[0x20];'
    edit(path, console, pc(console, 'extern u8 lbl_80421DB0[], lbl_804230C8[], lbl_804230E8[];\n'
                                    '#define sThread lbl_80421DB0\n#define sStack (lbl_80421DB0 + 0x318)\n'
                                    '#define sQ1 lbl_804230C8\n#define sQ2 lbl_804230E8'))

    # The read thread: its queues and thread are fn_80237A80's; its messages are the player's read buffers.
    path = UI / 'fn_80237B78.cpp'
    console = 'static u8 sFree[0x20];\nstatic u8 sRead[0x20];\nstatic u8 sRead2[0x20];\nstatic u32 mFree[10];\n' \
              'static u32 mRead[10];\nstatic u32 mRead2[10];\nstatic u8 sThread[0x318];\n' \
              'static inline int* popFree(void) { int* m; fn_8031D34C(sFree, &m, 1); return m; }'
    edit(path, console, pc(console, '#define sFree lbl_804209C0\n#define sRead lbl_804209E0\n'
                                    '#define sThread lbl_80420A98\n'
                                    'static inline THPReadBuffer* popFree(void) {\n'
                                    '    void* m; fn_8031D34C(sFree, &m, 1); return (THPReadBuffer*)m;\n}'))
    edit(path, '        int* msg = popFree();', pc('        int* msg = popFree();',
                                                    '        THPReadBuffer* msg = popFree();'))
    edit(path, '        r = fn_802F6C90(&T, (void*)msg[0], n, off, 2);',
         pc('        r = fn_802F6C90(&T, (void*)msg[0], n, off, 2);',
            '        r = fn_802F6C90(&T, msg->ptr, n, off, 2);'))
    edit(path, '        msg[1] = i;', pc('        msg[1] = i;', '        msg->frameNumber = i;'))
    edit(path, '        n = *(int*)msg[0];', pc('        n = *(int*)msg[0];', '        n = FE10_THP_WORD(msg->ptr);'))


def movie_data_edits(edit: Edit) -> None:
    path = UI / 'fn_80237CF8.cpp'
    edit(path, '*rb.ptr;', 'FE10_THP_WORD(rb.ptr);')
    edit(path, 'ptr += *sizes;', 'ptr += FE10_THP_WORD(sizes);')

    path = UI / 'fn_802355D4.cpp'
    edit(path, 'ptr + *sizes * T.ec', 'ptr + FE10_THP_WORD(sizes) * T.ec')
    edit(path, 'ptr += *sizes;', 'ptr += FE10_THP_WORD(sizes);')

    path = UI / 'fn_8023580C.cpp'
    console = 'struct THPReadBuffer { u8* ptr; s32 frameNumber; int isValid; };'
    edit(path, console, f'#if !TARGET_PC\n{console}\n#endif')
    edit(path, '*(s32*)readBuffer.ptr;', 'FE10_THP_WORD(readBuffer.ptr);')


def host_pointer_edits(edit: Edit) -> None:
    path = UI / 'fn_802355D4.cpp'
    edit(path, '(void*)T.fc[0], (void*)T.fc[1], (void*)T.fc[2]',
         'THP_SET_PLANE(T.fc, 0), THP_SET_PLANE(T.fc, 1), THP_SET_PLANE(T.fc, 2)')
    edit(path, 'return (u32)(T.fc[3] + T.c0) % T.a50;', 'return (u32)(THP_SET_FRAME(T.fc) + T.c0) % T.a50;')

    path = UI / 'fn_80236E18.cpp'
    edit(path, 'FE10_PROTO ptr32<int> fn_80238184(int);', 'FE10_PROTO THPShownSet* fn_80238184(int);')
    edit(path, '    int* ts;', '    THPShownSet* ts;')
    edit(path, '(int*)-1', '(THPShownSet*)-1')
    edit(path, 'f = T.fc[3] + T.c0;', 'f = THP_SET_FRAME(T.fc) + T.c0;')

    path = UI / 'fn_802373BC.cpp'
    edit(path, 'FE10_PROTO ptr32<THPAudioBuf> fn_802359BC(int);', 'FE10_PROTO THPAudioBuf* fn_802359BC(int);')
    console = 'extern u16 lbl_80390B58[];'
    edit(path, console, pc(console, '/* lbl_80390B58, the SDK\'s volume curve: 32768 (i / 127)^2, floored. */\n'
                                    'static const u16* fe10_thp_volume(void) {\n'
                                    '    static u16 table[128];\n'
                                    '    if (table[127] == 0) {\n'
                                    '        for (int i = 0; i < 128; i++) table[i] = (u16)(32768u * (u32)(i * i) / 16129u);\n'
                                    '    }\n'
                                    '    return table;\n'
                                    '}\n'
                                    '#define lbl_80390B58 fe10_thp_volume()'))

    path = UI / 'fn_80226BF0.cpp'
    console = 'u32 fn_802359BC(int a) {\n    __UINTPTR_TYPE__ r = 0;\n' \
              '    if (fn_8031D34C(lbl_804203C8, &r, a) == 1) return (u32)r;\n    return 0;\n}'
    edit(path, console, pc(console, 'void* fn_802359BC(int a) {\n    void* r = 0;\n'
                                    '    if (fn_8031D34C(lbl_804203C8, &r, a) == 1) return r;\n    return 0;\n}'))

    path = automatic('80238184')
    console = 's32 fn_80238184(s32 arg0) {\n    s32 sp8;'
    edit(path, console, pc(console, 'void *fn_80238184(s32 arg0) {\n    void *sp8;'))


def console_offset_edits(edit: Edit) -> None:
    path = UI / 'fn_80226BF0.cpp'
    console = ('extern char lbl_80420420[0x100];\nu8 fn_802373AC(void) { return lbl_80420420[0xa4]; }\n'
               'void memcpy(void*, const void*, u32);\nbool fn_8023731C(void* d) {\n'
               '    if (*(int*)(lbl_80420420 + 0xa0) != 0) {\n        memcpy(d, lbl_80420420 + 0x80, 0xc);\n'
               '        return 1;\n    }\n    return 0;\n}\nbool fn_80237364(void* d) {\n'
               '    if (*(int*)(lbl_80420420 + 0xa0) != 0) {\n        memcpy(d, lbl_80420420 + 0x8c, 0x10);\n'
               '        return 1;\n    }\n    return 0;\n}')
    native = (f'{NATIVE_HEADER}\nu8 fn_802373AC(void) {{ return lbl_80420420.a4; }}\n'
              'void memcpy(void*, const void*, u32);\nbool fn_8023731C(void* d) {\n'
              '    if (lbl_80420420.a0 != 0) {\n        memcpy(d, &lbl_80420420.a80, 0xc);\n'
              '        return 1;\n    }\n    return 0;\n}\nbool fn_80237364(void* d) {\n'
              '    if (lbl_80420420.a0 != 0) {\n        memcpy(d, lbl_80420420.p8c, 0x10);\n'
              '        return 1;\n    }\n    return 0;\n}')
    edit(path, console, pc(console, native))

    # SetBuffer.
    path = UI / 'fn_80236738.c'
    edit(path, 'unavailable:\n    return 0;\n}', 'unavailable:\n    return 0;\n}\n#endif')
    console = 'void DCInvalidateRange(unsigned long, unsigned int);\nextern unsigned char lbl_80420420[512];'
    edit(path, console, pc(console, f'void DCInvalidateRange(void *, unsigned int);\n{NATIVE_HEADER}'))
    edit(path, 'int fn_80236738(unsigned char *buffer)\n{', f'#if TARGET_PC\n{SET_BUFFER}\n#else\n'
         'int fn_80236738(unsigned char *buffer)\n{')

    # Close.
    path = automatic('8023662C')
    edit(path, '    return 0;\n}\n', '    return 0;\n}\n#endif\n')
    edit(path, 'extern u8 lbl_80420420[0x200];\n', f'#if TARGET_PC\n{NATIVE_HEADER}\n{CLOSE}\n#else\n'
         'extern u8 lbl_80420420[0x200];\n')

    # Stop.
    path = automatic('80236D3C')
    edit(path, '        M2C_FIELD(lbl_80420420, s32 *, 0xAC) = 0;\n    }\n}\n',
         '        M2C_FIELD(lbl_80420420, s32 *, 0xAC) = 0;\n    }\n}\n#endif\n')
    edit(path, 'extern u8 lbl_80420420[0x200];\n', '#if !TARGET_PC\nextern u8 lbl_80420420[0x200];\n#endif\n')
    edit(path, 'void fn_80236D3C(void) {\n', f'#if TARGET_PC\n{NATIVE_HEADER}\n{STOP}\n#else\n'
         'void fn_80236D3C(void) {\n')

    # ReadyBuffers.
    path = automatic('80236978')
    edit(path, '    fn_8031D224(lbl_80420660, lbl_804CBF54, 1);\n}\n',
         '    fn_8031D224(lbl_80420660, lbl_804CBF54, 1);\n}\n#endif\n')
    edit(path, 'extern u8 lbl_80420420[0x200];\n', '#if !TARGET_PC\nextern u8 lbl_80420420[0x200];\n#endif\n')
    edit(path, 'void fn_80236978(void) {\n', f'#if TARGET_PC\n{NATIVE_HEADER}\n{READY_BUFFERS}\n#else\n'
         'void fn_80236978(void) {\n')


def audio_callback_edits(edit: Edit) -> None:
    path = UI / 'fn_80236218.cpp'
    console = '    lbl_804CBF64 = 0;\n    lbl_804CBF68 = 0;'
    edit(path, console, pc(console, '    fe10_thp_ax_block = NULL;\n    fe10_thp_ax_previous = NULL;'))

    path = automatic('80237428')
    console = 'extern u32 lbl_804CBF64;\nextern u32 lbl_804CBF68;'
    edit(path, console, pc(console, f'{NATIVE_HEADER}\nshort *fe10_thp_ax_block, *fe10_thp_ax_previous;'))
    console = ('    if ((s32) lbl_804CBF6C == 1) {\n'
               '        if ((s32) lbl_804CBF64 != 0) {\n'
               '            lbl_804CBF68 = lbl_804CBF64;\n'
               '        }\n'
               '        lbl_804CBF60();\n'
               '        lbl_804CBF64 = fn_802BCE44() + 0x80000000u;\n'
               '    } else {\n'
               '        lbl_804CBF60();\n'
               '        lbl_804CBF68 = fn_802BCE44() + 0x80000000u;\n'
               '    }')
    native = ('    if ((s32) lbl_804CBF6C == 1) {\n'
              '        if (fe10_thp_ax_block != NULL) {\n'
              '            fe10_thp_ax_previous = fe10_thp_ax_block;\n'
              '        }\n'
              '        lbl_804CBF60();\n'
              '        fe10_thp_ax_block = fe10_ai_dma_start_buffer();\n'
              '    } else {\n'
              '        lbl_804CBF60();\n'
              '        fe10_thp_ax_previous = fe10_ai_dma_start_buffer();\n'
              '    }')
    edit(path, console, pc(console, native))
    edit(path, '    s16 *dma = fe10_native_archive_decode(lbl_804CBF68);',
         '    s16 *dma = fe10_thp_ax_previous;')


SET_BUFFER = '''/* SetBuffer: read buffers (or the whole movie), three texture sets, six audio buffers, then the work area. */
int fn_80236738(unsigned char *buffer)
{
    THPPlayer *player = &lbl_80420420;
    unsigned char *cursor = buffer;
    unsigned int i, frame, pixels, ySize, chromaSize;

    if (player->a0 == 0 || player->a4 != 0)
        return 0;
    if (player->b0) {
        player->b4 = cursor;
        cursor += (unsigned int)player->a58;
    } else {
        for (i = 0; i < 10; ++i) {
            player->a104[i].ptr = cursor;
            cursor += ((unsigned int)player->a44 + 31) & ~31u;
        }
    }
    pixels = (unsigned int)player->a80 * (unsigned int)player->a84;
    ySize = (pixels + 31) & ~31u;
    chromaSize = (pixels / 4 + 31) & ~31u;
    for (frame = 0; frame < 3; ++frame) {
        THPTextureSet *set = &player->a17c[frame];
        set->y = cursor;
        DCInvalidateRange(cursor, ySize);
        cursor += ySize;
        set->u = cursor;
        DCInvalidateRange(cursor, chromaSize);
        cursor += chromaSize;
        set->v = cursor;
        DCInvalidateRange(cursor, chromaSize);
        cursor += chromaSize;
    }
    if (player->a7) {
        for (i = 0; i < 6; ++i) {
            THPAudioBuf *audio = &player->a1ac[i];
            audio->a0 = (short *)cursor;
            audio->cur = (short *)cursor;
            audio->valid = 0;
            cursor += ((unsigned int)player->a48 * 4 + 31) & ~31u;
        }
    }
    player->a9c = cursor;
    return 1;
}'''

CLOSE = '''s32 fn_8023662C(void) {
    if (lbl_80420420.a0 != 0 && lbl_80420420.a4 == 0) {
        lbl_80420420.a0 = 0;
        fn_802F69C4(&lbl_80420420);
        return 1;
    }
    return 0;
}'''

STOP = '''void fn_80236D3C(void) {
    void *message;
    void *used;
    if (lbl_80420420.a0 != 0 && lbl_80420420.a4 != 0) {
        lbl_80420420.a5 = 0;
        lbl_80420420.a4 = 0;
        fn_8032F774(lbl_804CBF58);
        if (lbl_80420420.b0 == 0) {
            fn_802FAED4(&lbl_80420420);
            fn_80237B3C();
        }
        fn_80237DE8();
        if (lbl_80420420.a7 != 0) {
            fn_802357A8();
        }
        do {
            used = fn_8031D34C(lbl_80420680, &message, 0) == 1 ? message : NULL;
        } while (used != NULL);
        lbl_80420420.e8 = 0;
        lbl_80420420.dc = lbl_80420420.e0;
        lbl_80420420.a8 = 0;
        lbl_80420420.ac = 0;
    }
}'''

READY_BUFFERS = '''void fn_80236978(void) {
    int i;
    if (lbl_80420420.b0 == 0) {
        for (i = 0; i < 10; ++i) {
            fn_80237C9C(&lbl_80420420.a104[i]);
        }
    }
    for (i = 0; i < 3; ++i) {
        fn_80238170(&lbl_80420420.a17c[i]);
    }
    if (lbl_80420420.a7 != 0) {
        for (i = 0; i < 6; ++i) {
            fn_802359A8(&lbl_80420420.a1ac[i]);
        }
    }
    fn_8031D224(lbl_80420660, lbl_804CBF54, 1);
}'''


# ---- the fallback run (tools/native/fallbacks/native_fallbacks.py) ----

def open_fallback_source(source: str) -> str:
    """fn_80236384, THPPlayerOpen (rd-rev1 equiv/fn_80236384.cpp): the header blocks land in the player's fields
    and are converted to host order."""
    for console, native in (
        ('    memcpy((u8*)p + 0x3c, lbl_80420620, 0x30);',
         '    memcpy(p->a3c, lbl_80420620, 0x30);\n    fe10_thp_host_words(&p->a40, 11);'),
        ('    if (fn_80291188((char*)p + 0x3c, lbl_80372750) != 0) {',
         '    if (fn_80291188(p->a3c, lbl_80372750) != 0) {'),
        ('    if (*(u32*)((u8*)p + 0x40) != 0x11000) {', '    if (p->a40 != 0x11000) {'),
        ('    memcpy(&p->a6c, lbl_80420620, 0x14);',
         '    memcpy(&p->a6c, lbl_80420620, 0x14);\n    fe10_thp_host_words(&p->a6c, 1);'),
        ('            memcpy(&p->a80, lbl_80420620, 0xc);',
         '            memcpy(&p->a80, lbl_80420620, 0xc);\n            fe10_thp_host_words(&p->a80, 3);'),
        ('            memcpy(p->p8c, lbl_80420620, 0x10);',
         '            memcpy(p->p8c, lbl_80420620, 0x10);\n            fe10_thp_host_words(p->p8c, 4);'),
    ):
        if source.count(console) != 1:
            raise ValueError(f'fn_80236384: native edit no longer applies to {console!r}')
        source = source.replace(console, pc(console, native))
    return source


PREPARE = '''/* Prepare: the first frame's offset and size (from the frame offset table for a later start frame), the
   threads, then the wait for the first decoded frame. */
extern unsigned char lbl_80420620[];
int fn_80236A5C(int frame, int flags, int audioTrack)
{
    THPPlayer *movie = &lbl_80420420;

    if (movie->a0 == 0 || movie->a4 != 0)
        return 0;
    if (frame > 0) {
        unsigned int *offsets = (unsigned int *)lbl_80420620;
        if (movie->a60 == 0)
            return 0;
        if (movie->a50 <= (unsigned int)frame)
            return 0;
        if (fn_802F6C90(movie, lbl_80420620, 0x20, movie->a60 + (frame - 1) * 4, 2) < 0)
            return 0;
        fe10_thp_host_words(offsets, 2);
        movie->c0 = frame;
        movie->b8 = movie->a64 + offsets[0];
        movie->bc = offsets[1] - offsets[0];
    } else {
        movie->bc = movie->a54;
        movie->b8 = movie->a64;
        movie->c0 = frame;
    }
    if (movie->a7) {
        if (audioTrack < 0 || (unsigned int)audioTrack >= movie->p8c[3])
            return 0;
        movie->ec = audioTrack;
    }
    movie->a6 = flags & 1;
    movie->d8 = 0;
    if (movie->b0) {
        unsigned char *start;
        if (fn_802F6C90(movie, movie->b4, movie->a58, movie->a64, 2) < 0)
            return 0;
        start = movie->b4 + movie->b8 - movie->a64;
        fn_80237CF8(0x14, start);
        if (movie->a7)
            fn_802356BC(0xc, start);
    } else {
        fn_80237CF8(0x14, 0);
        if (movie->a7)
            fn_802356BC(0xc, 0);
        fn_80237A80(8);
    }
    movie->f0 = -1;
    movie->f4 = 0;
    fn_80236978();
    fn_80237DCC();
    if (movie->a7)
        fn_8023578C();
    if (movie->b0 == 0)
        fn_80237B20();
    if (!WaitForTHPReady802369B4(lbl_80420660))
        return 0;
    movie->a4 = 1;
    movie->a5 = 0;
    movie->fc = 0;
    movie->buf = 0;
    lbl_804CBF58 = fn_8032F774((void *)fn_80236E18);
    return 1;
}'''


def prepare_fallback_source(source: str) -> str:
    """fn_80236A5C, THPPlayerPrepare (workshop text_801DD72C): by the player's fields."""
    for console, native in (
        ('extern unsigned char lbl_80420420[512];', NATIVE_HEADER),
    ):
        if source.count(console) != 1:
            raise ValueError(f'fn_80236A5C: native edit no longer applies to {console!r}')
        source = source.replace(console, pc(console, native))
    start = 'int fn_80236A5C(int frame, int flags, int audioTrack)\n{'
    end = 'unavailable:\n    return 0;\n}'
    if source.count(start) != 1 or source.count(end) != 1 or source.index(start) > source.index(end):
        raise ValueError('fn_80236A5C: the function no longer has its expected shape')
    source = source.replace(end, end + '\n#endif')
    return source.replace(start, f'#if TARGET_PC\n{PREPARE}\n#else\n{start}')


THP_FALLBACKS: dict[str, Callable[[str], str]] = {
    'fn_80236384': open_fallback_source,
    'fn_80236A5C': prepare_fallback_source,
}


def thp_fallback_sources() -> dict[str, Callable[[str], str]]:
    return dict(THP_FALLBACKS)
