#pragma cplusplus on
#pragma cplusplus reset
extern const float lbl_804CF2C4;
typedef struct FE10Self801B72F4 { unsigned char pad0[0x38]; unsigned char *list; void *unk3c; unsigned char pad40[0x21]; unsigned char rows; unsigned char pad62[6]; short unk68; short unk6a; signed char mode; } FE10Self801B72F4;
#pragma auto_inline on
void fn_8007E7B4(void);
extern const float lbl_804CF2C8, lbl_804CF2CC, lbl_804CF2D0, lbl_804CF2D4, lbl_804CF2D8, lbl_804CF2DC, lbl_804CF2E0, lbl_804CF2E4, lbl_804CF2E8, lbl_804CF2EC, lbl_804CF2F0;
#pragma push
#pragma cplusplus on
#pragma pop
void fn_8007E7DC(unsigned char);
#pragma cplusplus on
#pragma cplusplus reset
extern char lbl_8036DEB0[], lbl_8041EC48[], lbl_804CA8F0[8];
#pragma pack(push, 1)
#pragma pack(pop)
extern void *fn_80118C44(void *);
void fn_8007E154(void);
void fn_8007E164(void);
void fn_8007E174(int, int);
void fn_8007E4E4(float, float, float, float);
#pragma dont_inline reset
#pragma dont_inline on
#pragma dont_inline reset
#pragma dont_inline on
#pragma dont_inline reset
#pragma dont_inline on
#pragma dont_inline on
#pragma dont_inline reset
#pragma dont_inline on
#pragma push
#pragma fp_contract on
#pragma scheduling on
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma push
#pragma dont_inline off
#pragma fp_contract on
#pragma push
#pragma scheduling reset
#pragma pop
#pragma pop
#pragma push
#pragma dont_inline off
#pragma fp_contract on
#pragma pop
#pragma scheduling on
#pragma push
#pragma cplusplus on
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma scheduling reset
#pragma push
#pragma fp_contract on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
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
#pragma scheduling on
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma dont_inline off
#pragma inline_depth(8)
#pragma dont_inline on
#pragma dont_inline off
#pragma push
#pragma global_optimizer off
#pragma dont_inline on
#pragma pop
#pragma push
#pragma peephole off
#pragma pop
#pragma push
#pragma optimization_level 2
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma scheduling on
#pragma scheduling reset
#pragma push
#pragma scheduling on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus on
extern "C" void fn_801791D8(void*, int);
extern "C" void fn_801791D8(void *, int);
#pragma cplusplus reset
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma scheduling on
#pragma push
#pragma scheduling on
#pragma pop
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma scheduling on
#pragma pop
#pragma optimization_level 3
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma optimization_level 3
#pragma optimization_level reset
#pragma optimization_level 3
#pragma optimization_level reset
#pragma scheduling on
#pragma scheduling reset
#pragma dont_inline on
#pragma dont_inline reset
#pragma push
#pragma global_optimizer off
#pragma use_lmw_stmw on
#pragma cplusplus on
#pragma pop
#pragma scheduling off
#pragma scheduling reset
#pragma optimization_level 3
#pragma push
#pragma fp_contract on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma optimization_level 2
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma optimization_level 2
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma fp_contract on
#pragma pop
#pragma optimization_level 3
#pragma optimization_level 3
#pragma optimization_level reset
#pragma push
#pragma auto_inline off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma scheduling on
#pragma push
#pragma scheduling on
#pragma pop
#pragma push
#pragma optimization_level 2
#pragma scheduling on
#pragma pop
void fn_8007E7DC(unsigned char);
#pragma push
#pragma scheduling on
#pragma pop
#pragma use_lmw_stmw on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma cplusplus on
#pragma cplusplus reset
#pragma dont_inline on
#pragma use_lmw_stmw off
#pragma push
#pragma cplusplus on
#pragma pop
#pragma dont_inline reset
#pragma use_lmw_stmw reset
#pragma pop
#pragma push
#pragma fp_contract on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma cplusplus on
#pragma pop
#pragma cplusplus reset
#pragma optimization_level 3
#pragma optimization_level reset
#pragma push
#pragma optimization_level 4
#pragma pop
void fn_801B5EB4(int mode, float x, float y, void *idx, void *flag);
#pragma push
#pragma global_optimizer off
#pragma pop
void fn_8007E7B4(void);
extern const float lbl_804CF2C4, lbl_804CF2C8, lbl_804CF2CC, lbl_804CF340, lbl_804CF344;
#pragma push
#pragma optimization_level 4
#pragma scheduling on
void fn_801B6EBC(int x, int y, int color, const char *format, ...);
extern const float lbl_804CF348, lbl_804CF34C, lbl_804CF350;
void fn_801791D8(void *, int);

extern "C" void fn_801B7004(FE10Self801B72F4 *view)
{
    int color;
    int rowY;
    unsigned char *row;
    int i;
    FE10Self801B72F4 *self = view;
    float x;
    int selection = 0;

    row = view->list;
    x = lbl_804CF348;

    for (i = 0, rowY = 104; i < self->rows; rowY += 32, ++i, row += 0x1c) {
        int scroll = self->unk6a;
        float y = (float)(rowY - scroll);
        int start = scroll / 32;
        unsigned char *unit = *(unsigned char **)row;
        int end = start + 8;
        int visible;
        unsigned int flags;

        if (scroll % 32 != 0) {
            ++end;
        }
        if (i >= start && i <= end) {
            visible = 1;
        } else {
            visible = 0;
        }
        if (!visible) {
            continue;
        }
        color = 1;
        switch ((unsigned char)self->mode) {
        case 1: goto mode1;
        case 4: goto mode4;
        case 2: goto mode2;
        default: goto draw;
        }
mode1:
        flags = *(unsigned int *)(unit + 0x10c);
        if (flags & 0x00200000) {
            color = 3;
        } else if (flags & 0x10) {
            color = 0;
        } else if (flags & 0x00010000) {
            color = 0x3f;
        }
        goto draw;
mode4:
        flags = *(unsigned int *)(unit + 0x10c);
        if (flags & 0x00200000) {
            color = 3;
        } else if (flags & 0x00010000) {
            color = 0x3f;
        }
        goto draw;
mode2:
        flags = *(unsigned int *)(unit + 0x10c);
        if (flags & 0x00200000) {
            color = 3;
        } else if (!((flags & 0x00400000) | (selection >> 31))) {
            color = 0;
        }
draw:
        ((void (*)(int, int, void *, float, float))fn_801B5EB4)(1, color, fn_80118C44(*(void **)(unit + 0xec)), x, y);
    }

    fn_8007E154();
    fn_8007E4E4(lbl_804CF34C, lbl_804CF350, lbl_804CF2C4, lbl_804CF2C8);
    fn_8007E174(0, 0x13);
    fn_8007E7B4();
    fn_8007E7DC(0xff);
    fn_8007E164();
    fn_801B6EBC(0, 0, 2, lbl_8036DEB0 + 0x6a, ((unsigned char *)self)[0x63] + 1);
    fn_801B6EBC(12, 0, 2, lbl_8036DEB0 + 0x6d);
    fn_801B6EBC(24, 0, 2, lbl_8036DEB0 + 0x6a, ((unsigned char *)self)[0x6d]);
    if ((signed char)((unsigned char *)self)[0x67] < 0) {
        fn_801791D8(*(void **)((unsigned char *)self + 0x48), 4);
    } else {
        fn_801791D8(*(void **)((unsigned char *)self + 0x48), 8);
    }
}
