#pragma cplusplus on
#pragma cplusplus reset
typedef struct Fe10StringAllocator { unsigned char value; } Fe10StringAllocator;
extern char __files[];
extern char lbl_80369170[];
void fn_80024EFC(void *, unsigned int);
void *fn_800250B0(void *, unsigned int, unsigned int, const char *, const char *, void *);
int fn_80290B48(void *, const char *, ...);
void fn_80291BD0(void);
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma dont_inline on
#pragma pop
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
#pragma pop
#pragma push
#pragma optimization_level 1
#pragma pop
#pragma global_optimizer reset
#pragma scheduling reset
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma scheduling reset
#pragma cplusplus off
#pragma scheduling reset
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma use_lmw_stmw on
#pragma pop
#pragma use_lmw_stmw on
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma optimize_for_size off
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma scheduling on
#pragma scheduling on
#pragma scheduling reset
#pragma push
#pragma use_lmw_stmw on
#pragma dont_inline on
#pragma scheduling on
#pragma global_optimizer off
#pragma push
#pragma use_lmw_stmw on
#pragma dont_inline on
#pragma scheduling on
#pragma global_optimizer off
#pragma pop
#pragma pop
#pragma scheduling on
#pragma scheduling reset
#pragma push
#pragma use_lmw_stmw on
#pragma dont_inline on
#pragma pop
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma scheduling 750
#pragma pop
#pragma scheduling on
#pragma push
#pragma use_lmw_stmw on
#pragma global_optimizer off
#pragma pop
#pragma scheduling reset
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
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
#pragma use_lmw_stmw on
#pragma dont_inline on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma use_lmw_stmw on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma global_optimizer off
#pragma dont_inline on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma dont_inline off
#pragma auto_inline on
#pragma pop
#pragma push
#pragma use_lmw_stmw off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma dont_inline on
#pragma dont_inline reset
#pragma push
#pragma optimization_level 3
#pragma pop
#pragma push
#pragma inline_depth(0)
#pragma pop
#pragma push
#pragma inline_depth(0)

void fn_80128FFC(unsigned int *out, unsigned char *str, unsigned int pos, unsigned int n) {
    unsigned int size, rem, rem2, n2;
    const unsigned int *m;
    const char *data;
    Fe10StringAllocator alloc, copy;
    out[0] = 0; out[1] = 0; out[2] = 0;
    if ((*(unsigned int *)str >> 31) == 0) size = str[0] & 0x7f;
    else size = *(unsigned int *)(str + 4);
    if (pos <= size) {
        rem = size - pos;
        m = (rem < n) ? &rem : &n;
        size = *m;
    } else size = 0;
    fn_80024EFC(out, size);
    n2 = n;
    if ((*(unsigned int *)str >> 31) == 0) { data = (char *)str + 1; size = str[0] & 0x7f; }
    else { data = *(char **)(str + 8); size = *(unsigned int *)(str + 4); }
    if (pos > size) { fn_80290B48(__files + 0xa0, lbl_80369170 + 6); fn_80291BD0(); }
    rem2 = size - pos;
    data += pos;
    m = (rem2 < n2) ? &rem2 : &n2;
    n2 = *m;
    copy = alloc;
    fn_800250B0(out, 0, 0, data, data + n2, &copy);
}
