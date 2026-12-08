void fn_800217CC(int);
void fn_80021808(int, int, int, int, int);
void fn_80021B68(int);
void fn_80021860(int, int, int);
typedef struct { unsigned char a[4], b[4]; } FE10Pair80182CE4;
#pragma cplusplus on
#pragma cplusplus reset
#pragma auto_inline on
#pragma push
#pragma cplusplus on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
extern void *lbl_8041C9D8[8];
double fn_80295CF0(double);
void fn_80022254(void *, int);
void fn_8031292C(void *, float, float, float);
void fn_803128AC(void *, float, float, float);
void fn_80312378(const void *, const void *, void *);
#pragma pack(push, 1)
#pragma pack(pop)
void fn_80006A64(void *, void *, unsigned int);
extern float fn_8017F68C(int, float, float, float, float);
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
int fn_80182B48(void *unused, unsigned char *p, float t, float *out);
extern const unsigned char lbl_804CE63C[8], lbl_804CE644[8], lbl_804CE64C[8], lbl_804CE654[8];
extern float lbl_804CE674;
void fn_80305D98(void *, int, int);
void fn_80304314(int, int, int);
float fn_8017F68C(int, float, float, float, float);

extern void fn_80021784(unsigned int);
extern void GXLoadPosMtxImm(const float [3][4], unsigned int);
void fn_80182D24(unsigned char *obj) {
    unsigned char tex[0x30];
    float mtx[12], scl[12];
    float p[3], q[3];
    unsigned char *e = obj + 0x194;
    unsigned char *ent;
    volatile float *fifo = (volatile float *)0xcc008000;
    volatile unsigned char *fifob = (volatile unsigned char *)0xcc008000;
    float z = *(float *)(obj + 0x244) - 0.0f;
    float sx;
    float sy;
    int i;
    int n;
    fn_80021860(1, 1, 1);
    fn_80021808(4, 32, 0, 7, 0);
    fn_800217CC(0);
    for (n = 0; n < 1; n++) {
        FE10Pair80182CE4 c;
        int r, g, bl, alpha;
        float f20;
        ent = *(unsigned char **)(e + 0xc);
        if (!(*(unsigned short *)(e + 4) & 1)) continue;
        sx = *(float *)(obj + 0x18) * *(float *)(obj + 0x20) / 1.0f;
        if (*(unsigned short *)(*(unsigned char **)(obj + 0x30) + 4) == 0) sy = 1.0f * *(float *)(obj + 0x1c) / 1.0f;
        else if (*(unsigned short *)(*(unsigned char **)(obj + 0x30) + 4) == 3) sy = 1.0f * *(float *)(obj + 0x1c) / 1.0f;
        else sy = *(float *)(obj + 0x1c) * *(float *)(obj + 0x24) / 1.0f;
        switch (*(int *)(ent + 0x28)) {
        case 0: c = *(const FE10Pair80182CE4 *)lbl_804CE63C; break;
        case 1: c = *(const FE10Pair80182CE4 *)lbl_804CE644; break;
        case 2: c = *(const FE10Pair80182CE4 *)lbl_804CE64C; break;
        default: c = *(const FE10Pair80182CE4 *)lbl_804CE654; break;
        }
        f20 = (float)*(short *)(e + 0xa) / 1.0f;
        if (*(unsigned int *)(obj + 0x240) < 0x5dc) {
            r = (int)(f20 * fn_8017F68C(4, c.a[0], c.b[0], *(unsigned int *)(obj + 0x240), lbl_804CE674));
            g = (int)(f20 * fn_8017F68C(4, c.a[1], c.b[1], *(unsigned int *)(obj + 0x240), lbl_804CE674));
            bl = (int)(f20 * fn_8017F68C(4, c.a[2], c.b[2], *(unsigned int *)(obj + 0x240), lbl_804CE674));
        } else {
            r = (int)(f20 * fn_8017F68C(1, c.b[0], c.a[0], *(unsigned int *)(obj + 0x240) - 0x5dc, lbl_804CE674));
            g = (int)(f20 * fn_8017F68C(1, c.b[1], c.a[1], *(unsigned int *)(obj + 0x240) - 0x5dc, lbl_804CE674));
            bl = (int)(f20 * fn_8017F68C(1, c.b[2], c.a[2], *(unsigned int *)(obj + 0x240) - 0x5dc, lbl_804CE674));
        }
        alpha = (unsigned char)((*(short *)(e + 8) * (obj[0x28] * 255)) / 65025);
        fn_80006A64(*(void **)obj, tex, *(unsigned int *)(ent + 0x24));
        fn_80305D98(tex, 1, 0);
        fn_80022254(tex, 0);
        fn_803128AC(mtx, *(float *)(obj + 0x10), *(float *)(obj + 0x14), 0.0f);
        fn_8031292C(scl, sx, sy, 1.0f);
        fn_80312378(mtx, scl, mtx);
        fn_80021784(0);
        GXLoadPosMtxImm((const float (*)[4])mtx, 0);
        fn_80182B48(obj, *(unsigned char **)(e + 0xc), 0.0f, p);
        fn_80021B68(0);
        for (i = 0; i < 8; i++) {
            float dx, dy, s, cc, ox, oy, k;
            q[0] = p[0]; q[1] = p[1]; q[2] = p[2];
            fn_80182B48(obj, *(unsigned char **)(e + 0xc), (float)i, p);
            dx = p[0] - q[0];
            dy = p[1] - q[1];
            s = dx * dx / (1.0f + (dx * dx + dy * dy));
            cc = 1.0f - s;
            if (dx * dy > 0.0f) {
                if (dx > 0.0f) { ox = fn_80295CF0(cc); oy = -fn_80295CF0(s); }
                else { ox = -fn_80295CF0(cc); oy = fn_80295CF0(s); }
            } else {
                if (dx > 0.0f) { ox = fn_80295CF0(cc); oy = fn_80295CF0(s); }
                else { ox = -fn_80295CF0(cc); oy = -fn_80295CF0(s); }
            }
            k = (float)*((double **)lbl_8041C9D8)[*(int *)(ent + 0x24)] * 0.5f;
            ox *= k; oy *= k;
            fn_80304314(0x98, 0, 4);
            *fifo = q[0] + ox; *fifo = q[1] + oy; *fifo = z;
            *fifob = r; *fifob = g; *fifob = bl; *fifob = alpha;
            *fifo = 0.0f; *fifo = 0.0f;
            *fifo = q[0] - ox; *fifo = q[1] - oy; *fifo = z;
            *fifob = r; *fifob = g; *fifob = bl; *fifob = alpha;
            *fifo = 0.0f; *fifo = 1.0f;
            *fifo = p[0] + ox; *fifo = p[1] + oy; *fifo = z;
            *fifob = r; *fifob = g; *fifob = bl; *fifob = alpha;
            *fifo = 1.0f; *fifo = 0.0f;
            *fifo = p[0] - ox; *fifo = p[1] - oy; *fifo = z;
            *fifob = r; *fifob = g; *fifob = bl; *fifob = alpha;
            *fifo = 1.0f; *fifo = 1.0f;
        }
        e += 0x14;
    }
}
