#pragma cplusplus on
#pragma cplusplus reset
void *fn_80079150(int);
typedef struct SsoString {
    unsigned int heap : 1;
    unsigned int cap : 31;
    unsigned int size;
    char *ptr;
} SsoString;
typedef struct SsoSmall {
    unsigned char heap : 1;
    unsigned char size : 7;
    char data[11];
} SsoSmall;
extern char lbl_804CA058, lbl_804CA059;
extern const char lbl_80361118[];
#pragma dont_inline off
#pragma dont_inline reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma fp_hardware on
void fn_80079210(void *ptr);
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
#pragma push
#pragma optimization_level 2
#pragma pop
#pragma pop
#pragma push
#pragma dont_inline off
#pragma optimization_level 3
#pragma optimization_level reset
#pragma inline_depth(2)
#pragma push
#pragma inline_depth(4)
#pragma auto_inline on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma use_lmw_stmw off
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma optimization_level 3
#pragma optimization_level reset
#pragma inline_depth(4)
#pragma optimization_level 3
#pragma optimization_level reset
#pragma optimization_level 3
#pragma optimization_level reset
#pragma push
#pragma scheduling on
#pragma pop
#pragma dont_inline on
#pragma dont_inline reset
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma dont_inline on
#pragma dont_inline reset
#pragma push
#pragma use_lmw_stmw on
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma pop
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma dont_inline on
#pragma dont_inline reset
#pragma dont_inline on
#pragma push
#pragma use_lmw_stmw on
#pragma push
#pragma use_lmw_stmw on
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma dont_inline reset
#pragma dont_inline on
#pragma dont_inline reset
#pragma dont_inline on
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma dont_inline reset
#pragma push
#pragma optimization_level 1
#pragma pop
#pragma dont_inline on
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma dont_inline reset
#pragma dont_inline on
#pragma dont_inline reset
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma dont_inline on
#pragma push
#pragma dont_inline off
#pragma inline_depth(4)
#pragma pop
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma dont_inline on
#pragma push
#pragma dont_inline off
#pragma pop
#pragma intrinsic on
#pragma push
#pragma scheduling off
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma dont_inline on
#pragma dont_inline reset
#pragma push
#pragma optimization_level 2
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma dont_inline on
#pragma push
#pragma dont_inline off
#pragma pop
#pragma dont_inline off
#pragma optimization_level 4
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
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
extern char __files[];
extern char lbl_80378DB4[];
void fn_80290B48(const char *, const char *, ...);
void fn_80291BD0(void);
void *memmove(void *, const void *, unsigned long);
void *memcpy(void *, const void *, unsigned long);

void *fn_800250B0(void *self, unsigned int pos, unsigned int n1, const char *first, const char *last, void *unused) {
    SsoString *str = self;
    SsoSmall *small = self;
    unsigned int heap, size, cap, xlen, n, len, newsize, rest, newcap;
    unsigned int *np;
    char *ptr, *buf;
    heap = str->heap;
    if (heap == 0) {
        ptr = (char *)self + 1;
        cap = 11;
        size = small->size;
    } else {
        ptr = str->ptr;
        cap = str->cap;
        size = str->size;
    }
    if (pos > size) {
        fn_80290B48(__files + 0xa0, lbl_80361118 + 0x112);
        fn_80291BD0();
    }
    xlen = size - pos;
    np = &n1;
    if (xlen < n1) np = &xlen;
    n = *np;
    len = last - first;
    if (len > 0x7ffffffe || size - n > 0x7ffffffe - len) {
        fn_80290B48(__files + 0xa0, lbl_80361118 + 0x12d);
        fn_80291BD0();
    }
    newsize = len + (size - n);
    rest = size - (pos + n);
    if (newsize >= cap) {
        newcap = (cap + 15) & ~15;
        while (newcap < newsize + 1) newcap = (newcap * 2 + 15) & ~15;
        buf = fn_80079150(newcap);
        if (buf == 0) {
            fn_80290B48(__files + 0xa0, lbl_80378DB4);
            fn_80291BD0();
        }
        if (pos != 0) memcpy(buf, ptr, pos);
        memmove(buf + pos, first, len);
        if (rest != 0) memcpy(buf + pos + len, ptr + pos + n, rest);
        buf[newsize] = lbl_804CA058;
        if (heap != 0) fn_80079210(ptr);
        else str->heap = 1;
        str->cap = newcap;
        str->ptr = buf;
        str->size = newsize;
    } else {
        SsoString tmp = {0, 0, 0};
        if (rest != 0 && ptr + pos + len < last && last <= ptr + size) {
            char a0;
            char a1 = a0;
            fn_800250B0(&tmp, 0, tmp.heap ? tmp.size : ((SsoSmall *)&tmp)->size, first, last, &a1);
            first = tmp.heap ? tmp.ptr : (char *)&tmp + 1;
        }
        if (rest != 0) memmove(ptr + pos + len, ptr + pos + n, rest);
        memmove(ptr + pos, first, len);
        ptr[newsize] = lbl_804CA059;
        if (heap == 0) small->size = newsize;
        else str->size = newsize;
        if (tmp.heap) fn_80079210(tmp.ptr);
    }
    return self;
}
