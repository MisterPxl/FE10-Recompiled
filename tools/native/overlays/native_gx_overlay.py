"""Give the GX calls of the game the argument lists of the host GX library."""

import re

from native_call_overlay import Edit, GAME


VIEWPORT = GAME / 'auto/80230000/fn_8023550C.c'
VIEWPORT_DECLARATIONS = (
    'M2C_UNK fn_80308054();\n'
    '#if TARGET_PC\n'
    'FE10_PROTO void fn_80308090(float, float, float, float, float, float, ...);\n'
    '#else\n'
    'M2C_UNK fn_80308090();\n'
    '#endif\n'
)
VIEWPORT_PROTOTYPES = (
    '#if TARGET_PC\n'
    '/* GXSetViewportJitter and GXSetViewport take their floats in f1-f6. The u16 that the original leaves in\n'
    '   r3 before GXSetViewport is not one of its arguments. */\n'
    'void fn_80308054(f32 left, f32 top, f32 wd, f32 ht, f32 nearz, f32 farz, u32 field);\n'
    'void fn_80308090(f32 left, f32 top, f32 wd, f32 ht, f32 nearz, f32 farz);\n'
    '#else\n'
    'M2C_UNK fn_80308054();\n'
    'M2C_UNK fn_80308090();\n'
    '#endif\n'
)
VIEWPORT_JITTER_CALL = (
    '        fn_80308054(t, lbl_804CFF68, lbl_804CFF68, (f32) temp_r4, (f32) M2C_FIELD(temp_r31, u16 *, 6), '
    'lbl_804CFF68, lbl_804CFF6C);\n'
)
VIEWPORT_CALL = (
    '        fn_80308090(temp_r3, lbl_804CFF68, lbl_804CFF68, (f32) temp_r3, (f32) M2C_FIELD(temp_r31, u16 *, 6), '
    'lbl_804CFF68, lbl_804CFF6C);\n'
)


VIEWPORT_BODY = '    s8 *temp_r31;\n\n    lbl_804CB5F0 = fn_80331194();\n'
FRAME_BEGIN = (
    '    s8 *temp_r31;\n\n'
    '#if TARGET_PC\n'
    '    if (!fe10_aurora_frame_begin()) {\n'
    '        OSPanic("fn_8023550C", 0, "Aurora could not begin a frame");\n'
    '    }\n'
    '#endif\n'
    '    lbl_804CB5F0 = fn_80331194();\n'
)
FRAME_DECLARATIONS = (
    '#if TARGET_PC\n'
    '_Bool fe10_aurora_frame_begin(void);\n'
    'void OSPanic(const char *file, int line, const char *format, ...);\n'
    '#endif\n'
)
FRAME_END_SOURCE = GAME / 'rI_801DD7D4/fn_802355D4.cpp'
DRAW_DONE = '    fn_80304EE4(lbl_804CBF38, 1);\n    fn_80303CB4();\n'


def target_pc(original: str, port: str) -> str:
    return f'#if TARGET_PC\n{port}#else\n{original}#endif\n'


# GXInitTexObjLOD takes its integers in r4-r8 and its floats in f1-f3, so the console did not care in which
# order a declaration lists them. These declarations do not follow the SDK; each file keeps its own order
# through a local adapter.
INTS_FIRST = ('ints_first',
              'void *obj, int min_filt, int mag_filt, int bias_clamp, int edge_lod, int max_aniso, '
              'f32 min_lod, f32 max_lod, f32 lod_bias')
FLOATS_FIRST = ('floats_first',
                'void *obj, f32 min_lod, f32 max_lod, f32 lod_bias, int min_filt, int mag_filt, int bias_clamp, '
                'int edge_lod, int max_aniso')
UNNAMED_INTS_FIRST = 'fn_80305C94(void*, int, int, int, int, int, f32, f32, f32);\n'
TEXOBJ_LOD_DECLARATIONS = {
    'rA_800068A0/fn_800068A0.c':
        ('extern void fn_80305C94(void* obj, u32 p14, u32 p18, BOOL a, u8 b, BOOL c, f32 x, f32 y, f32 z);\n',
         INTS_FIRST),
    'rE_800E5DE4/fn_800F3360.c': ('extern void ' + UNNAMED_INTS_FIRST, INTS_FIRST),
    'rF_8017F400/fn_801CDAF8.cpp': ('extern void ' + UNNAMED_INTS_FIRST, INTS_FIRST),
    'rG_800A3D88/fn_800C8000.cpp': ('void ' + UNNAMED_INTS_FIRST, INTS_FIRST),
    'rG_800A3D88/fn_800C9084.cpp': ('void ' + UNNAMED_INTS_FIRST, INTS_FIRST),
    'rI_801DD7D4/fn_80235B18.cpp': ('void ' + UNNAMED_INTS_FIRST, INTS_FIRST),
    'rL_80133EB4/fn_801386AC.cpp': ('extern void ' + UNNAMED_INTS_FIRST, INTS_FIRST),
    'rL_80133EB4/fn_80140E68.cpp': ('extern void ' + UNNAMED_INTS_FIRST, INTS_FIRST),
    'rL_80133EB4/fn_8014348C.cpp': ('extern void ' + UNNAMED_INTS_FIRST, INTS_FIRST),
    'rL_80133EB4/fn_80146BAC.cpp': ('extern void ' + UNNAMED_INTS_FIRST, INTS_FIRST),
    'rM_8014C9F8/fn_80150AC0.cpp':
        ('extern void fn_80305C94(void*, f32, f32, f32, int, int, int, int, int);\n', FLOATS_FIRST),
    'rN_8025EEF0/fn_8028B154.cpp':
        ('void fn_80305C94(void* o, int a, int b, int c, int d, int e, f32 x, f32 y, f32 z);\n', INTS_FIRST),
}


def texobj_lod_adapter(order: tuple[str, str]) -> str:
    name, parameters = order
    adapter = 'fe10_init_tex_obj_lod_' + name
    return (
        '/* GXInitTexObjLOD in the SDK order; this file lists the same arguments in another order. */\n'
        'void fn_80305C94(void *obj, int min_filt, int mag_filt, f32 min_lod, f32 max_lod, f32 lod_bias, '
        'u8 bias_clamp, u8 edge_lod, int max_aniso);\n'
        f'static inline void {adapter}({parameters})\n'
        '{\n'
        '    fn_80305C94(obj, min_filt, mag_filt, min_lod, max_lod, lod_bias, (u8)bias_clamp, (u8)edge_lod, '
        'max_aniso);\n'
        '}\n'
        f'#define fn_80305C94 {adapter}\n'
    )


# The write-gather pipe at 0xCC008000 (windows_gx_pipe.h). In C++, only the definition of the pipe changes: the
# stores of the game assign to objects that append to the Aurora FIFO. The C files call GXParam1* instead, and
# their pipe macros disappear on the PC so that a store left behind does not compile.
PIPE_INCLUDE = '#include "windows_gx_pipe.h"\n'
PIPE_OBJECTS = {'u8': 'Fe10WGPipeU8', 's16': 'Fe10WGPipeS16', 'f32': 'Fe10WGPipeF32'}
PIPE_MACROS = {
    'rA_800068A0/fn_8001F5B8.cpp': (('WGF', 'f32'), ('WGB', 'u8')),
    'rA_800068A0/fn_80020354.cpp': (('GXFIFO_F32', 'f32'), ('GXFIFO_U8', 'u8')),
    'rA_800068A0/fn_80020AE0.cpp': (('WGF', 'f32'), ('WGB', 'u8')),
    'rG_800A3D88/fn_800C43C4.cpp': (('FIFO_F', 'f32'), ('FIFO_B', 'u8')),
    'rG_800A3D88/fn_800C7B74.cpp': (('FIFO_S', 's16'), ('FIFO_B', 'u8')),
    'rG_800A3D88/fn_800C83DC.cpp': (('FIFO_S', 's16'),),
    'rG_800A3D88/fn_800C87A0.cpp': (('FIFO_S', 's16'), ('FIFO_B', 'u8')),
    'rG_800A3D88/fn_800C8D80.cpp': (('FIFO_S', 's16'),),
    'rG_800A3D88/fn_800C93C0.cpp': (('FIFO_S', 's16'), ('FIFO_B', 'u8')),
    'rI_801DD7D4/fn_80235B18.cpp': (('FF', 's16'),),
    'rL_80133EB4/fn_8013F3D8.cpp': (('FIFO', 'f32'),),
    'rL_80133EB4/fn_801402B8.cpp': (('FIFO', 'f32'),),
    'rL_80133EB4/fn_80140E68.cpp': (('FIFO', 'f32'),),
    'rN_8025EEF0/fn_8028B2E0.cpp': (('FIFO', 's16'),),
    'rQ_80163178/fn_80175444.cpp': (('FIFO', 's16'),),
    'rR_80175E5C/fn_801762B4.cpp': (('FIFOF', 'f32'), ('FIFOB', 'u8')),
    'rR_80175E5C/fn_80177270.cpp': (('FIFOF', 'f32'), ('FIFOB', 'u8')),
    'rR_80175E5C/fn_8017B160.cpp': (('FIFOF', 'f32'),),
    'rR_80175E5C/fn_8017B638.cpp': (('FIFOF', 'f32'),),
}
WII_PIPE_UNION = 'typedef union {\n    volatile u8 u8;\n    volatile f32 f32;\n} WGPipe;\n'
PC_PIPE_UNION = (PIPE_INCLUDE + 'typedef struct WGPipe {\n    Fe10WGPipeU8 u8;\n    Fe10WGPipeF32 f32;\n} WGPipe;\n')
WII_PIPE_POINTER = '    WGPipe* gx = (WGPipe*)0xCC008000;\n'
PC_PIPE_POINTER = '    WGPipe* gx = &fe10_wgpipe<WGPipe>();\n'
FIFO_UNION_FB = 'union Fifo { volatile f32 f; volatile u8 b; };\n#define FIFO (*(Fifo*)0xCC008000)\n'
PC_FIFO_UNION_FB = PIPE_INCLUDE + 'struct Fifo { Fe10WGPipeF32 f; Fe10WGPipeU8 b; };\n#define FIFO (Fifo())\n'
FIFO_UNION_TYPED = 'typedef union WGP { u8 u8; f32 f32; } WGP;\n#define FIFO (*(volatile WGP*)0xCC008000)\n'
PC_FIFO_UNION_TYPED = PIPE_INCLUDE + 'typedef struct WGP { Fe10WGPipeU8 u8; Fe10WGPipeF32 f32; } WGP;\n#define FIFO (WGP())\n'
HOST_DUMMY = '/* Host: no write-gather pipe at 0xCC008000 yet (GX FIFO, P3/Aurora); writes go to a dummy */\n'
PIPE_DEFINITIONS = {
    'rE_800E5DE4/fn_800F22E8.cpp': ((FIFO_UNION_TYPED, PC_FIFO_UNION_TYPED),),
    'rE_800E5DE4/fn_800F2B04.cpp': ((FIFO_UNION_TYPED, PC_FIFO_UNION_TYPED),),
    'rE_800E5DE4/fn_800F8044.cpp': ((FIFO_UNION_FB, PC_FIFO_UNION_FB),),
    'rE_800E5DE4/fn_800F8294.cpp': ((FIFO_UNION_FB, PC_FIFO_UNION_FB),),
    'rL_80133EB4/fn_80144CD0.cpp': ((FIFO_UNION_FB, PC_FIFO_UNION_FB),),
    'rF_8017F400/fn_8017FE30.cpp': (
        ('union WG { volatile u8 u8v; volatile f32 f32v; };\n#define GX (*(WG*)0xCC008000)\n',
         PIPE_INCLUDE + 'struct WG { Fe10WGPipeU8 u8v; Fe10WGPipeF32 f32v; };\n#define GX (WG())\n'),),
    'rJ_800799AC/fn_8007F048.cpp': (
        (WII_PIPE_UNION + '\n#define GX ((WGPipe*)0xCC008000)\n',
         PC_PIPE_UNION + '\n#define GX (&fe10_wgpipe<WGPipe>())\n'),),
    'rJ_800799AC/fn_80080CD4.cpp': ((WII_PIPE_UNION, PC_PIPE_UNION), (WII_PIPE_POINTER, PC_PIPE_POINTER)),
    'rJ_800799AC/fn_8008B19C.cpp': (
        ('union WGPipe { volatile u8 u8; volatile s16 s16; volatile u16 u16; volatile u32 u32; volatile f32 f32; };\n',
         PIPE_INCLUDE + '/* The members the file stores through. */\n'
         'struct WGPipe { Fe10WGPipeU8 u8; Fe10WGPipeS16 s16; };\n'),
        (WII_PIPE_POINTER, PC_PIPE_POINTER)),
    'rL_80133EB4/fn_8013EA08.cpp': (
        ('union Fifo {\n    u8 u8;\n    f32 f32;\n};\n#define FIFO (*(volatile Fifo*)0xCC008000)\n', PIPE_INCLUDE),
        ('    volatile f32* p = (volatile f32*)0xCC008000;\n',
         '    const volatile Fe10WGPipeF32* p = &fe10_wgpipe<Fe10WGPipeF32>();\n'),
        ('    volatile u8* p = (volatile u8*)0xCC008000;\n',
         '    const volatile Fe10WGPipeU8* p = &fe10_wgpipe<Fe10WGPipeU8>();\n')),
    'rL_80133EB4/fn_801445E8.cpp': (
        ('static inline void C4(volatile f32* f, u8* c) {\n',
         PIPE_INCLUDE + 'static inline void C4(const volatile Fe10WGPipeF32*, u8* c) {\n'
         '    const volatile Fe10WGPipeU8* f = &fe10_wgpipe<Fe10WGPipeU8>();\n'),
        ('    *(volatile u8*)f = c0;\n    *(volatile u8*)f = c1;\n    *(volatile u8*)f = c2;\n'
         '    *(volatile u8*)f = c3;\n',
         '    *f = c0;\n    *f = c1;\n    *f = c2;\n    *f = c3;\n'),
        ('    volatile f32* fifo = (volatile f32*)0xCC008000;\n',
         '    const volatile Fe10WGPipeF32* fifo = &fe10_wgpipe<Fe10WGPipeF32>();\n')),
    'rG_800A3D88/fn_800C99DC.cpp': (
        ('static inline void pos3(f32 x, f32 y, f32 z) { *(volatile f32*)0xCC008000 = x; '
         '*(volatile f32*)0xCC008000 = y; *(volatile f32*)0xCC008000 = z; }\n'
         'static inline void col4(u8 r, u8 g, u8 b, u8 a) { *(volatile u8*)0xCC008000 = r; '
         '*(volatile u8*)0xCC008000 = g; *(volatile u8*)0xCC008000 = b; *(volatile u8*)0xCC008000 = a; }\n'
         'static inline void tex2(f32 u, f32 v) { *(volatile f32*)0xCC008000 = u; *(volatile f32*)0xCC008000 = v; }\n',
         PIPE_INCLUDE
         + 'static inline void pos3(f32 x, f32 y, f32 z) { Fe10WGPipeF32() = x; Fe10WGPipeF32() = y; '
         'Fe10WGPipeF32() = z; }\n'
         'static inline void col4(u8 r, u8 g, u8 b, u8 a) { Fe10WGPipeU8() = r; Fe10WGPipeU8() = g; '
         'Fe10WGPipeU8() = b; Fe10WGPipeU8() = a; }\n'
         'static inline void tex2(f32 u, f32 v) { Fe10WGPipeF32() = u; Fe10WGPipeF32() = v; }\n'),),
}
# Already adapted, to a variable that dropped the stores.
PIPE_DUMMIES = {
    'rA_800068A0/fn_800167B0.cpp': (
        HOST_DUMMY + 'static volatile WG WGPIPE;\n',
        PIPE_INCLUDE + 'static struct { Fe10WGPipeU8 b; Fe10WGPipeF32 f; } WGPIPE;\n'),
    'rN_8025EEF0/fn_8028A88C.cpp': (
        HOST_DUMMY + 'static volatile s16 WGPIPE;\n',
        PIPE_INCLUDE + 'static Fe10WGPipeS16 WGPIPE;\n'),
}
C_GXPOS3_GXCOL4 = (
    'static inline void gxPos3(f32 x, f32 y, f32 z) {\n'
    '    GXFIFO_F32 = x;\n    GXFIFO_F32 = y;\n    GXFIFO_F32 = z;\n}\n'
    'static inline void gxCol4(u8 r, u8 g, u8 b, u8 a) {\n'
    '    GXFIFO_U8 = r;\n    GXFIFO_U8 = g;\n    GXFIFO_U8 = b;\n    GXFIFO_U8 = a;\n}\n'
)
C_F32_U8_MACROS = '#define GXFIFO_F32 (*(volatile f32*)0xCC008000)\n#define GXFIFO_U8 (*(volatile u8*)0xCC008000)\n'
C_PIPE_CALLS = {'GXFIFO_F32': 'GXParam1f32', 'GXFIFO_U8': 'GXParam1u8', 'GXFIFO_S16': 'GXParam1u16',
                'GXWGFifo.f32': 'GXParam1f32', 'GXWGFifo.u8': 'GXParam1u8'}
C_WGPIPE = (
    'typedef union WGPipe {\n    u8 u8;\n    s8 s8;\n    u16 u16;\n    s16 s16;\n    u32 u32;\n    s32 s32;\n'
    '    f32 f32;\n} WGPipe;\n#define GXWGFifo (*(volatile WGPipe*)0xCC008000)\n'
)
C_WGPIPE_HELPERS = (
    'static inline void GXPosition3f32(f32 x, f32 y, f32 z) {\n'
    '    GXWGFifo.f32 = x;\n    GXWGFifo.f32 = y;\n    GXWGFifo.f32 = z;\n}\n\n'
    'static inline void GXColor4u8(u8 r, u8 g, u8 b, u8 a) {\n'
    '    GXWGFifo.u8 = r;\n    GXWGFifo.u8 = g;\n    GXWGFifo.u8 = b;\n    GXWGFifo.u8 = a;\n}\n\n'
    'static inline void GXTexCoord2f32(f32 s, f32 t) {\n'
    '    GXWGFifo.f32 = s;\n    GXWGFifo.f32 = t;\n}\n'
)
C_PIPE_STORES = {
    'rA_800068A0/fn_800156C8.c': ((C_F32_U8_MACROS, None), (C_GXPOS3_GXCOL4, 7)),
    'rA_800068A0/fn_80016368.c': (
        (C_F32_U8_MACROS, None), (C_GXPOS3_GXCOL4, 7),
        ('                GXFIFO_F32 = 0.0f;\n                GXFIFO_F32 = 0.0f;\n', 2)),
    'rA_800068A0/fn_80017D6C.c': (
        ('#define GXFIFO_S16 (*(volatile s16*)0xCC008000)\n', None),
        ('    GXFIFO_S16 = mx;\n    GXFIFO_S16 = my;\n    GXFIFO_S16 = z;\n    GXFIFO_S16 = x;\n'
         '    GXFIFO_S16 = my;\n    GXFIFO_S16 = z;\n    GXFIFO_S16 = x;\n    GXFIFO_S16 = y;\n'
         '    GXFIFO_S16 = z;\n    GXFIFO_S16 = mx;\n    GXFIFO_S16 = y;\n    GXFIFO_S16 = z;\n', 12)),
    'rE_800E5DE4/fn_800F3360.c': ((C_WGPIPE, None), (C_WGPIPE_HELPERS, 9)),
}


# The screen effects (E_Fade, E_Flash, E_Wipe, E_ForceFade) keep their state after the 0x30-byte Wii proc
# header. The fields keep their order and their offsets from the end of the header, except the texture object
# of E_Fade, which follows a pointer of the host size.
FADE_WII = ('struct Fd { u8 p[0x30]; u8 mode; u8 p31; u16 st; u16 t; u16 n; f32 from; f32 to; int col; u8 p44[4]; '
            'void* buf; u8 tex[1]; };\n')
SCREEN_EFFECT_VIEWS = {
    'rG_800A3D88/fn_800C7B74.cpp': (
        'struct Fd { u8 p[0x30]; u8 m30; u8 p31; u16 m32; u16 m34; u16 m36; f32 m38; f32 m3c; RGBA m40; u8 p44[4]; '
        'u8* m48; u8 tex[1]; };\n',),
    'rG_800A3D88/fn_800C8000.cpp': (FADE_WII,),
    'rG_800A3D88/fn_800C9084.cpp': (
        FADE_WII, 'struct FadeG { u8 pad[0x32]; u16 m32; u8 pad34[0x14]; void* m48; };\n'),
    'rG_800A3D88/fn_800C83DC.cpp': ('struct Blink { u8 p[0x32]; u16 m32; RGBA m34; u16 t1, n1, t2, n2; };\n',),
    'rG_800A3D88/fn_800C87A0.cpp': ('struct Wipe { u8 p[0x32]; u16 st; u16 t; u16 n; };\n',),
    'rG_800A3D88/fn_800C8D80.cpp': (
        'struct Fade { u8 p[0x32]; u16 m32; u16 m34; u16 m36; f32 m38; f32 m3c; RGBA m40; };\n',),
}
SCREEN_TEXTURE_VIEW = (
    'rG_800A3D88/fn_800C93C0.cpp',
    'struct Tx { u8 p[0x30]; u8 m30; u8 p31[3]; u16 m34; u8 p36[0x4C - 0x36]; u8 tex[1]; };\n',
    'struct Tx { u8 p[FE10_PROC_PAYLOAD_OFFSET]; u8 m30; u8 p31[3]; u16 m34; u8 p36[0x48 - 0x36]; void* buf; '
    'u8 tex[1]; };\n')


def proc_payload_view(wii: str) -> str:
    for header in ('[0x30];', '[0x32];'):
        if header in wii:
            offset = 'FE10_PROC_PAYLOAD_OFFSET' + ('' if header == '[0x30];' else ' + 2')
            return wii.replace(header, f'[{offset}];', 1)
    raise SystemExit(f'no Wii proc header in {wii!r}')


def screen_effect_edits(edit: Edit) -> None:
    layout = '#include "proc_layout.h"\n'
    for relative, views in SCREEN_EFFECT_VIEWS.items():
        for wii in views:
            edit(GAME / relative, wii, target_pc(wii, layout + proc_payload_view(wii)))
    relative, wii, port = SCREEN_TEXTURE_VIEW
    edit(GAME / relative, wii, target_pc(wii, layout + port))


def pipe_calls(stores: str, count: int) -> str:
    def call(found: re.Match[str]) -> str:
        function = C_PIPE_CALLS[found.group(1)]
        value = found.group(2) if function != 'GXParam1u16' else f'(u16)({found.group(2)})'
        return f'{function}({value});'

    names = '|'.join(re.escape(name) for name in C_PIPE_CALLS)
    calls, found = re.subn(rf'({names}) = ([^;]+);', call, stores)
    if found != count:
        raise SystemExit(f'expected {count} pipe stores, found {found} in {stores!r}')
    return calls


def pipe_edits(edit: Edit) -> None:
    for relative, macros in PIPE_MACROS.items():
        for name, type_name in macros:
            definition = f'#define {name} (*(volatile {type_name}*)0xCC008000)\n'
            edit(GAME / relative, definition,
                 target_pc(definition, f'{PIPE_INCLUDE}#define {name} ({PIPE_OBJECTS[type_name]}())\n'))
    for relative, definitions in PIPE_DEFINITIONS.items():
        for original, port in definitions:
            edit(GAME / relative, original, target_pc(original, port))
    for relative, (dummy, port) in PIPE_DUMMIES.items():
        edit(GAME / relative, dummy, port)
    for relative, blocks in C_PIPE_STORES.items():
        for original, count in blocks:
            port = PIPE_INCLUDE if count is None else pipe_calls(original, count)
            edit(GAME / relative, original, target_pc(original, port))


# fn_800068A0.c binds TPL palettes itself (ResHeader, ResPair, ResEntryA/B are TPLPalette, TPLDescriptor,
# TPLHeader and TPLClutHeader). Compiled for the host these structures have exactly the host layout of
# native-port/windows_tpl.c, whose TPLBind converts the big-endian file and returns at once for a buffer it
# already bound. The magic stays the host 0x20AF30 that TPLBind recognises, so the game's test binds again
# each time and the second call does nothing.
TPL_ARCHIVE = 'rA_800068A0/fn_800068A0.c'
TPL_ARCHIVE_BIND = '''void fn_80006938(ResHeader* h) {
    u16 i;
    h->magic++;
    h->table = (ResPair*)((u32)h->table + (u32)h);
    for (i = 0; i < h->count; i++) {
        if (h->table[i].a != NULL) {
            h->table[i].a = (ResEntryA*)((u32)h + (u32)h->table[i].a);
            if (h->table[i].a->relocated == 0) {
                h->table[i].a->p8 = (void*)((u32)h + (u32)h->table[i].a->p8);
                h->table[i].a->relocated = 1;
            }
        }
        if (h->table[i].b != NULL) {
            h->table[i].b = (ResEntryB*)((u32)h + (u32)h->table[i].b);
            if (h->table[i].b->relocated == 0) {
                h->table[i].b->p8 = (void*)((u32)h + (u32)h->table[i].b->p8);
                h->table[i].b->relocated = 1;
            }
        }
    }
}
'''
TPL_ARCHIVE_PORT = '''struct TPLPalette;
void TPLBind(struct TPLPalette *pal);
_Static_assert(sizeof(ResHeader) == 0x10 && sizeof(ResPair) == 0x10 && sizeof(ResEntryA) == 0x28 &&
               sizeof(ResEntryB) == 0x10, "host TPL layout of windows_tpl.c");
void fn_80006938(ResHeader* h) {
    TPLBind((struct TPLPalette *)h);
}
'''


# E_OpeningLogo (lbl_80387928) keeps its palette and its cross-fade at the console offsets 0x30-0x48 of its
# proc, which on the host fall on the parent and sibling links of the header. Its callbacks use the payload
# of native-port/windows_gx_opening_logo.h.
OPENING_LOGO = GAME / 'rQ_80163178'
OPENING_LOGO_HEADER = '#include "windows_gx_opening_logo.h"\n'
OPENING_LOGO_TIMERS = '''struct Tm {
    u8 pad[0x34];
    int d;    /* 0x34 */
    int c;    /* 0x38 */
    u32 a;    /* 0x3C */
    u32 b;    /* 0x40 */
    int e;    /* 0x44 */
    int f;    /* 0x48 */
};
'''
OPENING_LOGO_TIMERS_PORT = OPENING_LOGO_HEADER + OPENING_LOGO_TIMERS.replace(
    'u8 pad[0x34];', 'u8 pad[FE10_PROC_PAYLOAD_OFFSET + sizeof(void*)];') + (
    'typedef char OpeningLogoTimers[__builtin_offsetof(Tm, d) == __builtin_offsetof(OpeningLogoProc, shown) &&\n'
    '              __builtin_offsetof(Tm, f) == __builtin_offsetof(OpeningLogoProc, fade_left) '
    '? 1 : -1];\n')
OPENING_LOGO_DRAW = (
    'struct Mv { u8 pad[0x30]; void* res; u32 cur; u32 next; u8 pad3C[8]; u32 total; u32 left; };\n')
OPENING_LOGO_DRAW_PORT = OPENING_LOGO_HEADER + OPENING_LOGO_DRAW.replace(
    'u8 pad[0x30];', 'u8 pad[FE10_PROC_PAYLOAD_OFFSET];') + (
    'typedef char OpeningLogoDraw[__builtin_offsetof(Mv, res) == __builtin_offsetof(OpeningLogoProc, palette) &&\n'
    '              __builtin_offsetof(Mv, left) == __builtin_offsetof(OpeningLogoProc, fade_left) '
    '? 1 : -1];\n')
OPENING_LOGO_START = '''    *(int*)(p + 0x30) = 0;
    fn_800068EC(p + 0x30, lbl_803878F0[fn_80244CDC()][fn_801D09F0()], 0xA0);
    *(int*)(p + 0x34) = 0;
    *(int*)(p + 0x44) = 0xF;
    *(int*)(p + 0x38) = 0;
    *(int*)(p + 0x3C) = 0;
    *(int*)(p + 0x40) = 0;
'''
OPENING_LOGO_START_PORT = '''    OpeningLogoProc* logo = (OpeningLogoProc*)p;
    logo->palette = 0;
    fn_800068EC(&logo->palette, lbl_803878F0[fn_80244CDC()][fn_801D09F0()], 0xA0);
    logo->shown = 0;
    logo->fade_length = 0xF;
    logo->next = 0;
    logo->total_timer = 0;
    logo->switch_timer = 0;
'''
OPENING_LOGO_PRELUDE = '#include "game/auto/m2c_prelude.h"\n'


def opening_logo_edits(edit: Edit) -> None:
    for name in ('fn_801658E4.cpp', 'fn_80175C3C.cpp'):
        edit(OPENING_LOGO / name, OPENING_LOGO_TIMERS, target_pc(OPENING_LOGO_TIMERS, OPENING_LOGO_TIMERS_PORT))
    edit(OPENING_LOGO / 'fn_80175444.cpp', OPENING_LOGO_DRAW, target_pc(OPENING_LOGO_DRAW, OPENING_LOGO_DRAW_PORT))
    edit(OPENING_LOGO / 'fn_801658E4.cpp', OPENING_LOGO_START, target_pc(OPENING_LOGO_START, OPENING_LOGO_START_PORT))
    release = GAME / 'auto/80170000/fn_80175414.c'
    edit(release, OPENING_LOGO_PRELUDE, OPENING_LOGO_PRELUDE + '#if TARGET_PC\n' + OPENING_LOGO_HEADER + '#endif\n')
    released = '    fn_80006A2C((void **)(arg0 + 0x30));\n'
    edit(release, released, target_pc(released, '    fn_80006A2C(&((OpeningLogoProc *)arg0)->palette);\n'))
    for name, shown in (('fn_80175C24.c', '0'), ('fn_80175D20.c', '2')):
        source = GAME / 'auto/80170000' / name
        stores = (f'    M2C_FIELD(arg0, s32 *, 0x34) = {shown};\n'
                  f'    M2C_FIELD(arg0, s32 *, 0x38) = {shown};\n'
                  '    M2C_FIELD(arg0, s32 *, 0x40) = 0x3C;\n')
        edit(source, OPENING_LOGO_PRELUDE, OPENING_LOGO_PRELUDE + '#if TARGET_PC\n' + OPENING_LOGO_HEADER + '#endif\n')
        edit(source, stores, target_pc(stores, (
            f'    ((OpeningLogoProc *)arg0)->shown = {shown};\n'
            f'    ((OpeningLogoProc *)arg0)->next = {shown};\n'
            '    ((OpeningLogoProc *)arg0)->switch_timer = 0x3C;\n')))


def gx_edits(edit: Edit) -> None:
    pipe_edits(edit)
    screen_effect_edits(edit)
    edit(GAME / TPL_ARCHIVE, TPL_ARCHIVE_BIND, target_pc(TPL_ARCHIVE_BIND, TPL_ARCHIVE_PORT))
    opening_logo_edits(edit)
    edit(VIEWPORT, VIEWPORT_DECLARATIONS, VIEWPORT_PROTOTYPES + FRAME_DECLARATIONS)
    edit(VIEWPORT, VIEWPORT_BODY, FRAME_BEGIN)
    edit(FRAME_END_SOURCE, 'void fn_80330018(void);\n',
         'void fn_80330018(void);\n#if TARGET_PC\nvoid fe10_aurora_frame_end(void);\n#endif\n')
    edit(FRAME_END_SOURCE, DRAW_DONE, DRAW_DONE + '#if TARGET_PC\n    fe10_aurora_frame_end();\n#endif\n')
    edit(VIEWPORT, VIEWPORT_JITTER_CALL, target_pc(VIEWPORT_JITTER_CALL, (
        '        fn_80308054(lbl_804CFF68, lbl_804CFF68, (f32) temp_r4, (f32) M2C_FIELD(temp_r31, u16 *, 6), '
        'lbl_804CFF68, lbl_804CFF6C, t);\n')))
    edit(VIEWPORT, VIEWPORT_CALL, target_pc(VIEWPORT_CALL, (
        '        fn_80308090(lbl_804CFF68, lbl_804CFF68, (f32) temp_r3, (f32) M2C_FIELD(temp_r31, u16 *, 6), '
        'lbl_804CFF68, lbl_804CFF6C);\n')))
    for relative, (declaration, order) in TEXOBJ_LOD_DECLARATIONS.items():
        edit(GAME / relative, declaration, target_pc(declaration, texobj_lod_adapter(order)))
