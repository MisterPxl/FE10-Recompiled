/* fn_800A6978: matched in our reconstruction of revision 0 (unit text_800A3D48), absent from the public
 * project. Extracted by tools/public_base/public_base_export.py with the declarations it needs; checked with
 * tools/check_func.py against both revisions. */
extern void fn_80109A2C(void *);
extern int fn_80291188(const char *, const char *);
extern int fn_80290DDC(char *, const char *, ...);
extern unsigned int fn_8023F9F4(const char *);
void fn_800A6978(void *, int);
extern void fn_8023F1A0(void *, int);
extern const char lbl_803651B0[];
extern unsigned long lbl_804CB650, lbl_804CB68C, lbl_804CB684;
extern void fn_800E24F8(void *);
extern unsigned long lbl_804CB688;
extern unsigned long lbl_804CB680;
unsigned char fn_800A6844(unsigned char *obj, int kind);
static inline char *FindEntryByName_804CB608(const char *name)
{
    unsigned long v;
    unsigned long w;
    char *e;
    int i;
    int count;

    if (!name) return 0;
    v = lbl_804CB688;
    count = ((int (*)(void *))fn_80109A2C)(&v) & 0xFFFF;
    fn_80109A2C(&v);
    w = lbl_804CB688;
    fn_80109A2C(&w);
    fn_80109A2C(&w);
    e = (char *)w;
    for (i = 0; i < count; i++, e += 0x10) {
        if (fn_80291188(*(const char **)e, name) == 0) return e;
    }
    return 0;
}
static inline unsigned char *GetData_804CB604(void)
{
    unsigned long t = lbl_804CB684;

    fn_80109A2C(&t);
    fn_80109A2C(&t);
    return (unsigned char *)t;
}
static inline const char **GetEntry_804CB600(int m)
{
    unsigned long s;

    if (m < 0) return 0;
    s = lbl_804CB680;
    fn_80109A2C(&s);
    fn_80109A2C(&s);
    return (const char **)(s + m * 12);
}
#pragma use_lmw_stmw on

void fn_800A6978(void *self, int index)
{
    char buffer[0x40];
    const char **q;
    char *r;
    void *obj;
    const char *name;
    int j;
    char *e;
    int n;
    unsigned char *p;
    int k;
    int m;
    void **arg = (void **)self;
    fn_800E24F8(arg[3]);
    fn_800E24F8(arg[4]);
    fn_800E24F8(arg[5]);
    fn_800E24F8(arg[6]);
    if (fn_800A6844((unsigned char *)arg, -1) == 9) fn_801CDAE8();
    name = (const char *)arg[5];
    e = FindEntryByName_804CB608(name);
    if (e) {
        if (index < 0) {
            p = 0;
        } else {
            j = *(short *)(e + 4 + index * 2);
            if (j < 0) {
                p = 0;
            } else {
                p = GetData_804CB604() + j * 0x14;
            }
        }
        if (p) {
            n = p[0xb];
            for (k = 0; k < n; k++) {
                m = (*(unsigned char **)(p + 0xc))[k];
                q = GetEntry_804CB600(m);
                if (q) {
                    fn_80290DDC(buffer, lbl_803651B0 + 0x1f, q[1]);
                    if (fn_8023F9F4(buffer) == 0x40000U) r = 0;
                    else r = buffer;
                    if (r) fn_8023F1A0(buffer, 0x40);
                }
            }
        }
    }
    obj = (void *)fn_800AF114();
    if (obj) fn_800AEE68(obj, arg[7]);
}
