#pragma cplusplus on
#pragma cplusplus reset
extern unsigned char lbl_803E7320[4616];
int fn_801237EC(void *);
#pragma cplusplus on
#pragma cplusplus reset
extern unsigned char lbl_803CA870[304];
typedef struct Unk55A24Entry {
    void *object;
    unsigned char x, y, z, unk_7;
    void *unk_8;
    unsigned int unk_c;
} Unk55A24Entry;
extern const Unk55A24Entry lbl_80361CA0, lbl_80361C90;
extern int lbl_804CA348;
void *fn_80030CBC(void *);
void *fn_80111B64(void *, void *);
void fn_80111C24(void *, int);
int fn_80127520(void *);
void fn_800269E4(void *, Unk55A24Entry *, Unk55A24Entry *);
void fn_8002742C(void *, int);
void fn_8002BDA0(void *, int);
void fn_800E9530(void *, int);
void *fn_800CFD3C(void *);
void *fn_800CFB0C(void *);
extern unsigned char lbl_803E7320[4616];
extern unsigned char lbl_803C8E80[5704];
#pragma cplusplus on
#pragma cplusplus reset
#pragma optimization_level reset
#pragma push
#pragma opt_propagation off
#pragma pop
#pragma cplusplus reset
extern unsigned char lbl_803CA870[304];
#pragma push
#pragma global_optimizer off
#pragma pop
void *fn_800CFD3C(void *);
void *fn_800CFB0C(void *);
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma scheduling reset
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on

void fn_80055A64(void *arg)
{
    void *cursorObj;
    unsigned int *entry;
    unsigned char *unit;
    int diff, hi, lo;
    Unk55A24Entry b;
    Unk55A24Entry a;
    unsigned char saved[0x28];
    int n;
    unsigned char *p;
    int *m;
    entry = fn_800CFD3C(lbl_803E7320);
    cursorObj = *(void **)lbl_803CA870;
    unit = fn_800CFB0C(entry);
    fn_80111B64(saved, fn_80030CBC(lbl_803C8E80));
    a = lbl_80361CA0;
    a.object = unit;
    a.x = unit[0x102];
    a.y = unit[0x103];
    a.z = fn_80127520(unit);
    b = lbl_80361C90;
    b.object = cursorObj;
    b.x = lbl_803CA870[0x11];
    b.y = lbl_803CA870[0x12];
    b.unk_8 = saved;
    fn_800269E4(lbl_803C8E80, &b, &a);
    fn_8002742C(lbl_803C8E80, 0xf);
    p = lbl_803C8E80 + 0x4a0;
    n = *(short *)(lbl_803C8E80 + 0x448) - *(short *)(p + 0x44a);
    lo = *(int *)(lbl_803CA870 + 0x20);
    hi = entry[1];
    m = (lo < hi) ? &lo : &hi;
    diff = *m - *(int *)(lbl_803CA870 + 0x18);
    m = (diff < lbl_804CA348) ? &diff : &lbl_804CA348;
    n = n - *(int *)(lbl_803CA870 + 0x1c) * *m;
    if (n > (short)fn_801237EC(p)) n = (short)fn_801237EC(p);
    if (n < 0) n = 0;
    fn_8002BDA0(lbl_803C8E80, -n);
    fn_800E9530(arg, 0);
    fn_80111C24(saved, -1);
}
