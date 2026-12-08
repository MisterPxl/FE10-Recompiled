#pragma cplusplus on
#pragma cplusplus reset
typedef struct FE10TextFont_800CB65C { char pad0[0x1e]; unsigned short w; unsigned short h; } FE10TextFont_800CB65C;
typedef struct FE10Color4_800CB65C { unsigned char r, g, b, a; } FE10Color4_800CB65C;
#pragma cplusplus on
#pragma cplusplus reset
void fn_8031292C(void *, float, float, float);
void fn_80307F10(void *, int, int);
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma peephole off
#pragma pop
#pragma scheduling on
#pragma cplusplus on
#pragma cplusplus reset
#pragma scheduling reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma fp_contract on
#pragma fp_contract reset
#pragma push
#pragma peephole off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma dont_inline on
#pragma push
#pragma use_lmw_stmw on
#pragma dont_inline off
#pragma pop
#pragma dont_inline off
#pragma use_lmw_stmw on
#pragma use_lmw_stmw off
#pragma dont_inline on
#pragma dont_inline off
#pragma use_lmw_stmw on
#pragma use_lmw_stmw off
#pragma dont_inline on
#pragma dont_inline off
#pragma dont_inline reset
#pragma dont_inline off
#pragma dont_inline reset
#pragma dont_inline off
#pragma dont_inline reset
#pragma dont_inline off
#pragma dont_inline reset
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma scheduling reset
#pragma scheduling reset
#pragma push
#pragma use_lmw_stmw on
#pragma dont_inline off
#pragma auto_inline off
#pragma inline_depth(1)
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma dont_inline off
#pragma dont_inline on
#pragma push
#pragma opt_common_subs off
#pragma pop
#pragma scheduling off
#pragma push
#pragma scheduling reset
#pragma pop
#pragma scheduling reset
#pragma scheduling on
#pragma optimization_level 2
#pragma optimization_level 4
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma inline_depth(8)
#pragma dont_inline off
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma inline_depth(8)
#pragma dont_inline off
#pragma pop
#pragma push
#pragma dont_inline off
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma inline_depth(10)
#pragma dont_inline off
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma inline_depth(8)
#pragma dont_inline off
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma inline_depth(6)
#pragma dont_inline off
#pragma push
#pragma use_lmw_stmw on
#pragma inline_depth(8)
#pragma dont_inline off
#pragma pop
#pragma pop
#pragma scheduling on
#pragma scheduling reset
#pragma push
#pragma use_lmw_stmw on
#pragma inline_depth(8)
#pragma dont_inline off
#pragma pop
#pragma dont_inline off
#pragma use_lmw_stmw on
#pragma dont_inline on
#pragma push
#pragma use_lmw_stmw on
#pragma inline_depth(8)
#pragma dont_inline off
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma inline_depth(8)
#pragma dont_inline off
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma push
#pragma scheduling on
#pragma pop
#pragma scheduling on
#pragma scheduling reset
#pragma scheduling on
#pragma scheduling reset
#pragma push
#pragma dont_inline off
#pragma auto_inline on
#pragma inline_depth(1)
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma scheduling reset
#pragma optimization_level 4
#pragma optimize_for_size off
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma dont_inline off
#pragma pop
#pragma scheduling on
#pragma scheduling reset
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma scheduling on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma use_lmw_stmw on
#pragma use_lmw_stmw off
#pragma push
#pragma scheduling on
#pragma peephole on
#pragma pop
#pragma push
#pragma scheduling on
#pragma peephole on
#pragma pop
#pragma push
#pragma scheduling on
#pragma push
#pragma scheduling on
#pragma peephole on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
extern void *lbl_804CB6F0;
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
int fn_800CA1B4(char **pp, unsigned char n);
#pragma cplusplus reset
#pragma push
#pragma dont_inline off
#pragma push
#pragma optimization_level 4
#pragma scheduling on
#pragma pop
int fn_80077BF0(void);
#pragma push
#pragma optimization_level 4
#pragma scheduling on
#pragma push
#pragma optimization_level 4
#pragma scheduling on
#pragma push
#pragma global_optimizer off
extern FE10TextFont_800CB65C *fn_80077F5C(void);

void fn_800CB69C(float x, float y, float z, float scale, float spacing, int a, int b, int alpha, int c1p, int c2p, int f, int g, int h)
{
    float m[12];
    FE10TextFont_800CB65C *font;
    FE10Color4_800CB65C top, bot, cur, cur2;
    FE10Color4_800CB65C *c1 = (FE10Color4_800CB65C *)c1p;
    FE10Color4_800CB65C *c2 = (FE10Color4_800CB65C *)c2p;
    char *str = (char *)h;
    short w = a, hh = b;
    float sx, sy;
    int flagW, flagH, ruby;
    font = fn_80077F5C();
    flagW = w != 0;
    flagH = hh != 0;
    sx = 1.0f;
    sy = sx;
    top = *c1;
    bot = *c2;
    cur = top;
    cur2 = bot;
    if (!flagW) w = 0x200;
    if (!flagH) hh = 0x100;
    fn_8031292C(m, 1.0f / (float)font->w, 1.0f / (float)font->h, 1.0f);
    fn_80307F10(m, 0x1e, 1);
    while (*str != 0) {
        ruby = -1;
        if (*str == '#') {
            str += 2;
            switch (str[-1]) {
            case 'c':
                cur = cur2;
                break;
            case 'r':
                cur.r = cur2.r = fn_800CA1B4(&str, 2);
                break;
            case 'x':
                sx = ((float)fn_800CA1B4(&str, 2) - 4503601774854144.0) * 0.5f;
                sy = sx;
                break;
            case 'w':
                flagW = 1;
                break;
            case 'W':
                flagW = 0;
                break;
            case 'p':
                ruby = fn_800CA1B4(&str, 3);
                break;
            }
        } else {
            void **obj = *(void ***)&lbl_804CB6F0;
            if (obj != 0) {
                ((void (*)(void *))(*(void ***)obj)[0x14 / 4])(obj);
                ((void (*)(void *))(*(void ***)obj)[0x18 / 4])(obj);
                ((void (*)(void *))(*(void ***)obj)[0xc / 4])(obj);
                fn_80077BF0();
                ((int (*)(void *))(*(void ***)obj)[0x48 / 4])(obj);
                ((void (*)(void *, float, float, int, void *))(*(void ***)obj)[0x1c / 4])(obj, x, y, ruby, &cur);
                ((void (*)(void *))(*(void ***)obj)[0x10 / 4])(obj);
                ((int (*)(void *))(*(void ***)obj)[0x44 / 4])(obj);
            }
        }
        str++;
    }
}
