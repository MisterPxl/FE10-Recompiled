struct Map;
#pragma cplusplus on
#pragma cplusplus reset
extern unsigned char lbl_803C8E80[];
int fn_80127520(void *);
void fn_800269E4(void *, void *, void *);
extern unsigned char *lbl_804CB810;
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
unsigned char fn_8010E398(void *, void *);
extern unsigned char lbl_803EC898[88295];
extern const char lbl_8036B100[];
void DCZeroRange(void *, unsigned int);
int fn_8012BA20(void *, void *);
unsigned char fn_801107C0(void *, void *);
unsigned char fn_80110DA8(void *);
void fn_80170910(void *, void *);
int fn_8011F1A8(void *, void *);
int fn_80170664(void *, void *, void *);
static inline const unsigned char *max_u8_6E0(const unsigned char *a, const unsigned char *b) { return *a < *b ? b : a; }
unsigned int fn_80165818(void);
void fn_8002742C(void *, int);
int fn_801586C8(void *, void *, void *, int);
void fn_80026CD8(void *, void *, int);
void fn_8002C170(void *);
void *fn_80066130(unsigned char *, int, int, int);
int fn_80067128(void *, int);
extern unsigned char lbl_803CB770[16];
typedef struct { void *unit; signed char x, y, slot, pad; int a, b; } FE10PairE0;
extern const FE10PairE0 lbl_8036B0F0, lbl_8036B0E0;
static inline unsigned char slot_range_6E0(unsigned char *slot, unsigned char *unit) { return *(void **)slot ? fn_801107C0(*(void **)slot, unit) : 0; }
static inline unsigned char FE10MapUnitIdA890(signed char x, signed char y) { return (lbl_803EC898 + y*64)[x+0xd]; }
static inline unsigned char *FE10UnitByMapIdA890(unsigned char id) { return id ? lbl_804CB810+(id-1)*0x3f0 : 0; }
static inline int FE10UnitRelationA890(unsigned char *a, unsigned char *b) { return fn_8010E398(*(void **)(a+0xf4),*(void **)(b+0xf4))==1; }
extern unsigned char lbl_803CAB38[], lbl_804183F0[];
extern unsigned char lbl_803EC898[88295];
extern void fn_80114B44(void *, int, int);
signed char fn_8012408C(void *);
int fn_801658E4(unsigned char *unit, signed char x, signed char y);
void fn_80165F94(unsigned char *unit, int mode, int cost);
#pragma dont_inline on
#pragma push
#pragma use_lmw_stmw on
#pragma push
#pragma use_lmw_stmw on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma pop
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma dont_inline reset
#pragma dont_inline reset
#pragma dont_inline on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma dont_inline reset
unsigned int fn_80165818(void);
unsigned int fn_801148D8(void *, int);
unsigned int fn_80078CCC(unsigned int, const char *, int);
void fn_80078E24(unsigned int);
int fn_801658E4(unsigned char *unit, signed char x, signed char y);
extern unsigned char lbl_803EC898[88295];
#pragma push
#pragma use_lmw_stmw on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
void fn_80165F94(unsigned char *unit, int mode, int cost);
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma use_lmw_stmw on

extern void fn_801148CC(struct Map *, unsigned short *);
void fn_80166720(unsigned char *unit) {
    unsigned char *map = lbl_803EC898;
    unsigned char *buf, *zone;
    int size, ux, uy, mv, y, x, i;
    unsigned char *tgt, *best, *best2, *slot;
    int besti, best2i;
    unsigned int pow1, pow2;
    int minX, minY, maxX, maxY, ix, iy, idx;
    int bx0, by0, bx1, by1;
    unsigned char changed;
    int ry, rx;

    fn_80114B44(map, 8, 0);
    size = (short)(*(int *)lbl_803EC898 * *(int *)(map + 4));
    size = (size + 0x1f) & ~0x1f;
    buf = (unsigned char *)fn_80078CCC(size, lbl_8036B100, 0);
    zone = (unsigned char *)fn_80078CCC(fn_801148D8(map, 6), lbl_8036B100, 0);
    DCZeroRange(buf, size);
    uy = (signed char)unit[0x103];
    ux = (signed char)unit[0x102];
    mv = fn_8012408C(unit);
    changed = 0;
    fn_801148CC((struct Map *)map, (unsigned short *)zone);
    fn_80165F94(unit, 0xc, -1);
    by0 = uy - mv; bx0 = ux - mv; by1 = uy + mv; bx1 = ux + mv;
    for (y = (signed char)map[9]; y <= (signed char)map[11] - 1; y++) {
        for (x = (signed char)map[8]; x <= (signed char)map[10] - 1; x++) {
            unsigned char id = FE10MapUnitIdA890(x, y);
            if (id == 0) continue;
            tgt = FE10UnitByMapIdA890(id);
            if (!FE10UnitRelationA890(unit, tgt)) continue;
            if (*(unsigned int *)(tgt + 0x10c) & 0x9d) continue;
            if (!fn_8011F1A8(tgt, unit)) continue;
            best2i = -1; besti = -1; best = 0; best2 = 0;
            slot = tgt + 0x1bc;
            for (i = 0; i < 7; i++, slot += 0x28) {
                if (!slot || !*(void **)slot) break;
                if (fn_8012BA20(tgt, *(void **)slot)) {
                    if (slot_range_6E0(slot, tgt) > 1) {
                        if (!best2 || slot_range_6E0(slot, tgt) > slot_range_6E0(best2, tgt) ||
                            (slot_range_6E0(slot, tgt) == slot_range_6E0(best2, tgt) && fn_80110DA8(slot) > fn_80110DA8(best2))) {
                            best2i = i; best2 = slot;
                        }
                    } else if (!best || fn_80110DA8(slot) > fn_80110DA8(best)) {
                        best = slot; besti = i;
                    }
                }
            }
            if (!best && !best2) continue;
            pow1 = 0; pow2 = 0;
            if (best && fn_80170664(tgt, unit, best) == 1) {
                FE10PairE0 a = lbl_8036B0F0, b = lbl_8036B0E0;
                unsigned short out1;
                int out2;
                a.unit = unit; a.x = unit[0x102]; a.y = unit[0x103]; a.slot = fn_80127520(unit);
                b.unit = tgt; b.x = tgt[0x102]; b.y = tgt[0x103]; b.slot = besti;
                fn_800269E4(lbl_803C8E80, &b, &a);
                fn_801148CC((struct Map *)map, (void *)fn_80165818());
                fn_8002742C(lbl_803C8E80, 0xf);
                fn_801586C8(lbl_803C8E80 + 0x4a0, &out1, &out2, 0);
                pow1 = out1;
                if (!pow1) besti = -1;
            }
            if (best2 && fn_80170664(tgt, unit, best2) == 1) {
                FE10PairE0 a = lbl_8036B0F0, b = lbl_8036B0E0;
                unsigned short out1;
                int out2;
                a.unit = unit; a.x = unit[0x102]; a.y = unit[0x103]; a.slot = fn_80127520(unit);
                b.unit = tgt; b.x = tgt[0x102]; b.y = tgt[0x103]; b.slot = best2i;
                fn_800269E4(lbl_803C8E80, &b, &a);
                fn_801148CC((struct Map *)map, (void *)fn_80165818());
                fn_8002742C(lbl_803C8E80, 0xf);
                fn_801586C8(lbl_803C8E80 + 0x4a0, &out1, &out2, 0);
                pow2 = out1;
                if (!pow2) best2i = -1;
            }
            if (!pow1 && !pow2) continue;
            fn_80165F94(tgt, 6, -1);
            if (besti >= 0) {
                fn_80170910(tgt, tgt + 0x1bc + besti * 0x28);
                fn_801148CC((struct Map *)map, (unsigned short *)zone);
                minX = bx0; if (minX < (signed char)map[8]) minX = (signed char)map[8];
                minY = by0; if (minY < (signed char)map[9]) minY = (signed char)map[9];
                maxX = bx1; if (maxX > (signed char)map[10] - 1) maxX = (signed char)map[10] - 1;
                maxY = by1; if (maxY > (signed char)map[11] - 1) maxY = (signed char)map[11] - 1;
                for (iy = minY; iy <= maxY; iy++) {
                    for (ix = minX; ix <= maxX; ix++) {
                        if (mv < ((ux - ix) < 0 ? -(ux - ix) : (ux - ix)) + ((uy - iy) < 0 ? -(uy - iy) : (uy - iy))) continue;
                        if (*(short *)(*(unsigned char **)(map + 0x15190) + ((signed char)ix + iy * 64) * 2) < 0) continue;
                        if (((signed char *)map)[0xf18e + (signed char)ix + iy * 64] != 0) continue;
                        if (fn_801658E4(unit, ix, iy)) continue;
                        if (*(unsigned short *)(map + 0xd18e + ((signed char)ix + iy * 64) * 2) == 0) continue;
                        if (*(unsigned short *)(map + 0xb18e + ((signed char)ix + iy * 64) * 2) >= 0xff) continue;
                        idx = ix + iy * *(int *)lbl_803EC898;
                        if ((unsigned short)pow1 > 0xff) pow1 = 0xff;
                        { unsigned char v = pow1; buf[idx] = *max_u8_6E0(&buf[idx], &v); }
                        changed = 1;
                    }
                }
            }
            if (best2i >= 0) {
                fn_80170910(tgt, tgt + 0x1bc + best2i * 0x28);
                fn_801148CC((struct Map *)map, (unsigned short *)zone);
                minX = bx0; if (minX < (signed char)map[8]) minX = (signed char)map[8];
                minY = by0; if (minY < (signed char)map[9]) minY = (signed char)map[9];
                maxX = bx1; if (maxX > (signed char)map[10] - 1) maxX = (signed char)map[10] - 1;
                maxY = by1; if (maxY > (signed char)map[11] - 1) maxY = (signed char)map[11] - 1;
                for (iy = minY; iy <= maxY; iy++) {
                    for (ix = minX; ix <= maxX; ix++) {
                        if (mv < ((ux - ix) < 0 ? -(ux - ix) : (ux - ix)) + ((uy - iy) < 0 ? -(uy - iy) : (uy - iy))) continue;
                        if (*(short *)(*(unsigned char **)(map + 0x15190) + ((signed char)ix + iy * 64) * 2) < 0) continue;
                        if (((signed char *)map)[0xf18e + (signed char)ix + iy * 64] != 0) continue;
                        if (fn_801658E4(unit, ix, iy)) continue;
                        if (*(unsigned short *)(map + 0xd18e + ((signed char)ix + iy * 64) * 2) == 0) continue;
                        if (*(unsigned short *)(map + 0xb18e + ((signed char)ix + iy * 64) * 2) >= 0xff) continue;
                        idx = ix + iy * *(int *)lbl_803EC898;
                        if ((unsigned short)pow2 > 0xff) pow2 = 0xff;
                        { unsigned char v = pow2; buf[idx] = *max_u8_6E0(&buf[idx], &v); }
                        changed = 1;
                    }
                }
            }
            if (!changed) continue;
            fn_801148CC((struct Map *)map, (unsigned short *)zone);
            minX = bx0; if (minX < (signed char)map[8]) minX = (signed char)map[8];
            minY = by0; if (minY < (signed char)map[9]) minY = (signed char)map[9];
            maxX = bx1; if (maxX > (signed char)map[10] - 1) maxX = (signed char)map[10] - 1;
            maxY = by1; if (maxY > (signed char)map[11] - 1) maxY = (signed char)map[11] - 1;
            for (iy = minY; iy <= maxY; iy++) {
                for (ix = minX; ix <= maxX; ix++) {
                    unsigned char c;
                    if (mv < ((ux - ix) < 0 ? -(ux - ix) : (ux - ix)) + ((uy - iy) < 0 ? -(uy - iy) : (uy - iy))) continue;
                    if (*(short *)(*(unsigned char **)(map + 0x15190) + ((signed char)ix + iy * 64) * 2) < 0) continue;
                    if (((signed char *)map)[0xf18e + (signed char)ix + iy * 64] != 0) continue;
                    if (fn_801658E4(unit, ix, iy)) continue;
                    idx = ix + iy * *(int *)lbl_803EC898;
                    c = buf[idx];
                    if (c == 0) continue;
                    {
                        unsigned int t = c + *(unsigned short *)(map + 0xb18e + ((signed char)ix + iy * 64) * 2);
                        if (t > 0xff) t = 0xff;
                        *(unsigned short *)(map + 0xb18e + ((signed char)ix + iy * 64) * 2) = t;
                        buf[idx] = 0;
                    }
                }
            }
            changed = 0;
        }
    }
    fn_80026CD8(lbl_803C8E80, unit, -1);
    fn_8002C170(lbl_803C8E80);
    fn_801148CC((struct Map *)map, (unsigned short *)zone);
    for (ry = (signed char)map[9]; ry <= (signed char)map[11] - 1; ry++) {
        for (rx = (signed char)map[8]; rx <= (signed char)map[10] - 1; rx++) {
            unsigned char *ent;
            if (*(short *)(*(unsigned char **)(map + 0x15190) + ((signed char)rx + ry * 64) * 2) < 0) continue;
            if (((signed char *)map)[0xf18e + (signed char)rx + ry * 64] != 0) continue;
            if (fn_801658E4(unit, rx, ry)) continue;
            ent = (unsigned char *)fn_80066130(lbl_803CB770, (signed char)rx, (signed char)ry, 0xe);
            if (!ent) continue;
            if (!fn_80067128(ent, *(short *)(lbl_803CAB38 + 0x12) + 1)) continue;
            {
                int v = *(unsigned short *)(map + 0xb18e + ((signed char)rx + ry * 64) * 2) + (int)((float)(ent[6] * ent[5]) / 2.0f);
                if (v > 0xffff) v = 0xffff;
                if (v < 0) v = 0;
                *(unsigned short *)(map + 0xb18e + ((signed char)rx + ry * 64) * 2) = v;
            }
        }
    }
    fn_80078E24((unsigned int)zone);
    fn_80078E24((unsigned int)buf);
}
