/* fn_800581F4: matched in our reconstruction of revision 0 (unit text_8005255C), absent from the public
 * project. Extracted by tools/public_base/public_base_export.py with the declarations it needs; checked with
 * tools/check_func.py against both revisions. */
void *fn_80081194(void *, void *);
void *fn_8006074C(void *), *fn_800685B0(void *);
extern unsigned char lbl_80361F9C[316];
extern unsigned char lbl_803CAB38[];
extern unsigned int lbl_804CB700;
extern unsigned char lbl_8037E248[368];
unsigned int fn_80076D18(const char *);
int fn_80291188(const char *, const char *);
static inline int FE10FindNamedFlag_8006243C(const char *name) {
    unsigned char *cursor;
    int i;
    unsigned int hash;
    hash = fn_80076D18(name);
    cursor = lbl_803CAB38;
    for (i=0; i<128; i++, cursor+=4) {
        if (hash == *(unsigned int *)(cursor+0x344)) {
            if (fn_80291188(*(const char **)(cursor+0x144), name)==0)
                return i;
        }
    }
    return -1;
}
static inline int FE10FindNamedFlag_80053EF4(const char *name) {
    int i;
    const char *key = name;
    unsigned char *cursor;
    unsigned int hash;
    hash = fn_80076D18(key);
    cursor = lbl_803CAB38;
    for (i=0; i<128; i++, cursor+=4) {
        if (hash == *(unsigned int *)(cursor+0x344)) {
            if (fn_80291188(*(const char **)(cursor+0x144), key)==0)
                return i;
        }
    }
    return -1;
}
static inline int FE10NamedFlagExists_800583CC(const char *name) {
    const char *key;
    key = name;
    if (*(const signed char *)key==0) return 0;
    return FE10FindNamedFlag_8006243C(key) >= 0;
}
static inline int FE10ReadNamedFlag_800583CC(const char *name) {
    int index;
    const char *key = name;
    if (*(const signed char *)key==0) return 0;
    index=FE10FindNamedFlag_80053EF4(key);
    if (index < 0 || index >= 128) return 0;
    if (index < 0 || index >= 128) return 0;
    return ((1 << (index&7)) & (lbl_803CAB38 + (index>>3))[0x544]) != 0;
}
extern void *fn_80081050(void *, void *);
extern void fn_801E4094(void *);
extern int fn_80085708(const void *);
static inline void *FE10CreateChecked_800583CC(void *owner, void *parent) {
    int *p;
    if (!owner) return 0;
    if (FE10NamedFlagExists_800583CC((const char *)lbl_80361F9C) && FE10ReadNamedFlag_800583CC((const char *)lbl_80361F9C)) {
        if (!fn_80085708(lbl_80361F9C + 0xd)) return 0;
    }
    if (parent) p = fn_80081194(lbl_8037E248, parent);
    else p = fn_80081050(lbl_8037E248, parent);
    if (p) {
        fn_801E4094(p);
        p[0x10] = 0;
        p[0x11] = 0;
        p[0x12] = 0;
    }
    p[0x10] = (int)owner;
    return p;
}
#pragma use_lmw_stmw on
#pragma global_optimizer off

void *fn_800581F4(void *parent) {
    extern unsigned int lbl_804CB700;
    extern void *fn_8006074C(void *);
    int flag;
    if (lbl_804CB700 & 0x10) flag = 1;
    else flag = ((unsigned char *)fn_8006074C(lbl_803CAB38))[0x8c];
    return FE10CreateChecked_800583CC((void *)flag, parent);
}
