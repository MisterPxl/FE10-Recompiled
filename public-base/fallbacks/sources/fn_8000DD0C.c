#pragma cplusplus on
#pragma cplusplus reset
extern const float lbl_804CCA80, lbl_804CCA94;
static inline int curve_find_key(const unsigned short *keys, int count, float time)
{
    int last, lo, hi, mid, key, idx;
    if (count == 0) return -1;
    last = count - 1;
    lo = 0;
    hi = last;
    while (lo <= hi) {
        mid = lo + ((hi - lo) >> 1);
        key = keys[mid * 2];
        if (key < (int)time) lo = mid + 1;
        else if (key > (int)time) hi = mid - 1;
        else return mid;
    }
    if (hi < 0) return -1;
    if (lo > last) return last;
    key = keys[lo * 2];
    idx = lo - 1;
    if (key <= (int)time) idx = lo;
    return idx;
}
void fn_8017F480(void *, const void *, unsigned int);
void fn_8017F4A0(void *, const void *, unsigned int);
extern const float lbl_804CCA80;
#pragma dont_inline off
#pragma dont_inline reset
extern const float lbl_804CCA9C;
float fn_800081B4(void *);
#pragma cplusplus on
#pragma cplusplus reset
#pragma fp_hardware on
#pragma inline_depth(3)
#pragma push
#pragma inline_depth(3)
#pragma auto_inline on
#pragma pop
#pragma push
#pragma inline_depth(4)
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma use_lmw_stmw on
#pragma use_lmw_stmw on
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw reset
#pragma push
#pragma dont_inline off
#pragma push
#pragma opt_loop_invariants off
#pragma pop
#pragma push
#pragma opt_propagation off
#pragma pop
#pragma optimization_level 3
#pragma optimization_level reset
void *fn_80007F10(void *);
#pragma push
#pragma optimization_level 2
#pragma pop
#pragma pop

extern void fn_8017F44C(unsigned int *, unsigned int, unsigned int);
void *fn_8000DD0C(void *object, unsigned char *state, float *out, float time)
{
    unsigned char *res = fn_80007F10(object);
    unsigned char *entry;
    int n, k;
    short frame;
    unsigned int fl;
    unsigned int sf;
    if (!res) return 0;
    if (time < lbl_804CCA80) time = fn_800081B4(object);
    fn_8017F44C((unsigned int *)out, 0, 0xac);
    out[0] = lbl_804CCA9C;
    out[1] = lbl_804CCA9C;
    out[2] = lbl_804CCA9C;
    frame = (int)time;
    sf = *(unsigned int *)(state + 0xc);
    if (sf & 0x8) {
        fn_8017F480(out, state + 0x40, 0xc);
        if (sf & 0x100) {
            fn_8017F480((char *)out + 0x3c, state + 0x7c, 0xc);
            if (sf & 0x400) fn_8017F480((char *)out + 0x54, state + 0x94, 0xc);
        }
    }
    if (sf & 0x20) fn_8017F480((char *)out + 0x18, state + 0x58, 0xc);
    if (sf & 0x10) {
        fn_8017F480((char *)out + 0xc, state + 0x4c, 0xc);
        if (sf & 0x40) fn_8017F480((char *)out + 0x24, state + 0x64, 0xc);
        if (sf & 0x800) fn_8017F480((char *)out + 0x60, state + 0xa0, 0xc);
        if (sf & 0x80) {
            fn_8017F480((char *)out + 0x30, state + 0x70, 0xc);
            if (sf & 0x200) fn_8017F480((char *)out + 0x48, state + 0x88, 0xc);
        }
    }
    entry = *(unsigned char **)(res + 0x20);
    for (n = *(int *)(res + 0x1c); n > 0; n--, entry += 0x10) {
        unsigned char *track;
        if (*(unsigned int *)entry != (*(unsigned int *)(state + 0xec) >> 20)) continue;
        fl = *(unsigned int *)(entry + 4) | *(unsigned int *)(state + 0xc);
        if (fl & 0x8) {
            fn_8017F480(out, state + 0x40, 0xc);
            if (fl & 0x100) {
                fn_8017F480((char *)out + 0x3c, state + 0x7c, 0xc);
                if (fl & 0x400) fn_8017F480((char *)out + 0x54, state + 0x94, 0xc);
            }
        }
        if (fl & 0x20) fn_8017F480((char *)out + 0x18, state + 0x58, 0xc);
        if (fl & 0x10) {
            fn_8017F480((char *)out + 0xc, state + 0x4c, 0xc);
            if (fl & 0x40) fn_8017F480((char *)out + 0x24, state + 0x64, 0xc);
            if (fl & 0x800) fn_8017F480((char *)out + 0x60, state + 0xa0, 0xc);
            if (fl & 0x80) {
                fn_8017F480((char *)out + 0x30, state + 0x70, 0xc);
                if (fl & 0x200) fn_8017F480((char *)out + 0x48, state + 0x88, 0xc);
            }
            if (*(unsigned int *)(res + 0xc) & 0x2) fn_8017F4A0((char *)out + 0x6c, state + 0xac, 0x10);
        }
        if (*(unsigned int *)(res + 0xc) & 0x10) {
            track = *(unsigned char **)(res + 0x24) + *(int *)(entry + 8) * 12;
            for (k = 0; k < *(int *)(entry + 0xc); k++, track += 12) {
                short *keys = (short *)(*(unsigned char **)(res + 0x2c) + *(int *)(track + 8) * 4);
                int count = *(unsigned short *)(track + 6);
                float value;
                if (frame >= keys[(count - 1) * 2]) {
                    value = keys[(count - 1) * 2 + 1];
                } else if (frame < keys[0]) {
                    value = keys[1];
                } else {
                    int idx = curve_find_key((unsigned short *)keys, count, frame);
                    float v0 = keys[idx * 2 + 1];
                    value = v0 + (keys[idx * 2 + 3] - v0) * (time - keys[idx * 2]) / (keys[idx * 2 + 2] - keys[idx * 2]);
                }
                out[*(unsigned short *)track] = value;
            }
        } else if (*(unsigned int *)(res + 0xc) & 0x20) {
            track = *(unsigned char **)(res + 0x24) + *(int *)(entry + 8) * 12;
            for (k = 0; k < *(int *)(entry + 0xc); k++, track += 12) {
                unsigned int *keys = (unsigned int *)(*(unsigned char **)(res + 0x2c) + *(int *)(track + 8) * 4);
                int count = *(unsigned short *)(track + 6);
                int idx = curve_find_key((unsigned short *)keys, count, frame);
                unsigned int a = keys[idx];
                float value = (int)((a & 0x7ffff) - (a & 0x80000));
                out[*(unsigned short *)track] = value / (1 << track[2]);
            }
        } else {
            int *c = (int *)(*(unsigned char **)(res + 0x24) + *(int *)(entry + 8) * 20);
            for (k = 0; k < *(int *)(entry + 0xc); k++, c += 5) {
                float value;
                if (!c[1]) value = *(float *)(c + 4);
                else value = *(float *)(c + 4);
                out[c[0]] = value;
            }
        }
        return entry;
    }
    return 0;
}
