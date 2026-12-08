/* fn_80248CCC: matched in our reconstruction of revision 0 (unit text_8023FC88), absent from the public
 * project. Extracted by tools/public_base/public_base_export.py with the declarations it needs; checked with
 * tools/check_func.py against both revisions. */
typedef struct Fn80245D9CObj { unsigned long long a0; unsigned int a8; int aC; unsigned long long a10; unsigned int a18, a1C; unsigned long long a20, a28; unsigned char b[8]; unsigned short h38, h3a; void *v3c; char pad40[4]; char sub44[0x2c]; char data70[1]; } Fn80245D9CObj;
extern const char lbl_80372B4C[308];
void fn_8017F44C(void *, int, int);
extern void *lbl_804CBFD0[2];
extern unsigned char lbl_80380940[24];
void fn_80078E24(void *);
extern int lbl_804CBFCC;
void fn_80246ADC(void);
void *fn_80079958(int, int);
void fn_80079978(void *);
int fn_80290D04(char *, int, const char *, ...);
int fn_8031490C(const char *, void *, int, void *, int);
int fn_80315C6C(void *);
int fn_80315A5C(void *);
int fn_80313E54(void *, int, int);
int fn_80313D74(void *, void *);
int fn_80314C40(void *);
extern const char *lbl_804CAAB0;
extern const char *lbl_804CAAB8;
#ifndef COMMON_H
typedef signed char s8;
typedef unsigned char u8;
typedef signed long s32;
typedef unsigned long u32;
typedef signed long long s64;
typedef unsigned long long u64;
typedef int BOOL;
#endif
#pragma cplusplus on
extern "C" void fn_80245888(Fn80245D9CObj *obj, void *out);
extern unsigned char lbl_80427820[13];
extern unsigned char lbl_80429400[13];
int fn_8024BD18(void *p);
namespace rd_fn_80248154 {
#ifndef RS_8023FD30_TYPES_H__rd_fn_80248154
typedef unsigned int u32;
typedef signed int s32;
#endif
extern "C" u8* lbl_804CBFD0;
extern "C" s32 lbl_804CBFCC;
extern "C" const char* lbl_804CAAB0;
extern "C" const char* lbl_804CAAB8;
extern "C" char lbl_80372B4C[];
extern "C" char lbl_80380940[];
extern "C" u8 lbl_80427820[];
extern "C" s32 fn_80315C6C(void*);
extern "C" s32 fn_80315A5C(void*);
extern "C" int fn_80290D04(char*, u32, const char*, ...);
extern "C" s32 fn_80313E54(void*, s32, s32);
extern "C" void* fn_80079958(u32, u32);
extern "C" void fn_80079978(void*);
extern "C" void fn_8024BD18(void*);
extern "C" void fn_80078E24(void*);
extern "C" void fn_8017F44C(void*, s32, u32);
extern "C" void fn_80245888(void*, void*);
extern "C" s32 fn_8031490C(char*, void*, s32, void*, u32);
extern "C" s32 fn_80313D74(void*, void*, u32);
extern "C" s32 fn_80314C40(void*);
extern "C" char lbl_80380928[];
struct SaveHeader {
    u64 magic;
    u32 date;
    u8 pad0C[0xC];
    u32 crc;
};
struct Reader {
    void* data;
    void* cur;
    u32 size;
    u8 own;
    u8 pad0D[3];
    void* vt;
};
static inline u32 crcCalc(u32* t, u8* p, int n) {
    u32 c = 0xFFFFFFFF;
    for (int i = 0; i < n; i++) {
        c = (c >> 8) ^ t[(c ^ *p++) & 0xFF];
    }
    return c ^ 0xFFFFFFFF;
}
static inline u32* crcTableNew() {
    u32* t = (u32*)fn_80079958(0x400, 0x40);
    for (u32 i = 0; i < 0x100; i++) {
        u32 c = i;
        for (int j = 0; j < 8; j++) {
            if (c & 1) {
                c = (c >> 1) ^ 0xEDB88320;
            } else {
                c = c >> 1;
            }
        }
        t[i] = c;
    }
    return t;
}
struct SysHeader {
    u8 pad00[0x10];
    s64 time;
    u8 pad18[4];
    s32 count;
    u8 pad20[0x10];
    u8 v30;
    u8 pad31[0xF];
    u32 flags;
    u8 pad44[0x2C];
    u8 v70[0x1000];
};
extern "C" SysHeader lbl_80429400;
#define WRITE_FILE__rd_fn_80248154(pos, buf2) \
        u32 info[0x24]; \
        char tmp[0x40]; \
        char name[0x40]; \
        err = fn_80315C6C(tmp); \
        if (err != 0) goto done; \
        err = fn_80315A5C(tmp); \
        if (err != 0) goto done; \
        fn_80290D04(name, 0x40, lbl_80372B4C + 0x70, lbl_804CAAB0, lbl_804CAAB8); \
        err = fn_8031490C(name, info, 2, work, 0x2000); \
        if (err != 0) goto done; \
        err = fn_80313E54(info, 0, 0); \
        if (err != 0) { \
            if (err == 0) { \
                err = -8; \
            } \
            fn_80314C40(info); \
            goto done; \
        } \
        err = fn_80313D74(info, buf, 0x4000); \
        if (err != 0x4000) { \
            if (err == 0) { \
                err = -8; \
            } \
            fn_80314C40(info); \
            goto done; \
        } \
        err = fn_80313E54(info, pos, 0); \
        if (err != pos) { \
            if (err == 0) { \
                err = -8; \
            } \
            fn_80314C40(info); \
            goto done; \
        } \
        err = fn_80313D74(info, buf2, 0x18000); \
        if (err != 0x18000) { \
            if (err == 0) { \
                err = -8; \
            } \
            fn_80314C40(info); \
            goto done; \
        } \
        err = fn_80314C40(info);
#pragma use_lmw_stmw on

extern "C" int fn_80248CCC(s8* arg) {
    BOOL ok;
    u8* data;
    SaveHeader* buf;
    SaveHeader* buf2;
    SysHeader* sys;
    void* work;
    s32 err;
    u8 slot;
    fn_80246ADC();
    sys = &lbl_80429400;
    data = lbl_80427820;
    ok = 0;
    sys->pad31[0] = ok;
    slot = sys->v30 = *(u8*)arg;
    sys->count++;
    data[0x1BC9] = slot;
    buf = (SaveHeader*)fn_80079958(0x4000, 0x40);
    buf2 = (SaveHeader*)lbl_804CBFD0;
    work = fn_80079958(0x2000, 0x40);
    fn_8017F44C(buf, -1, 0x4000);
    fn_8017F44C(buf2, -1, 0x18000);
    {
        Reader w;
        w.vt = lbl_80380928;
        w.own = ok;
        w.data = buf;
        w.cur = buf;
        w.size = 0x4000;
        fn_80245888(data, &w);
        ok = 0;
        if (buf->magic == 0x4645313041535953ULL && buf->date == 0x20061002) {
            ok = 1;
        }
        if (ok) {
            u32* t = crcTableNew();
            buf->crc = 0;
            buf->crc = crcCalc(t, (u8*)buf, 0x4000);
            fn_80079978(t);
        }
        w.vt = lbl_80380940;
        if (w.own) {
            fn_80078E24(w.data);
            w.data = 0;
            w.own = 0;
        }
    }
    {
        Reader w;
        ok = 0;
        w.vt = lbl_80380928;
        w.own = ok;
        w.data = buf2;
        w.cur = buf2;
        w.size = 0x18000;
        fn_8024BD18(&w);
        if (buf2->magic == 0x4645313041444154ULL && buf2->date == 0x20060920) {
            ok = 1;
        }
        if (ok) {
            u32* t = crcTableNew();
            buf2->crc = 0;
            buf2->crc = crcCalc(t, (u8*)buf2, 0x18000);
            fn_80079978(t);
        }
        w.vt = lbl_80380940;
        if (w.own) {
            fn_80078E24(w.data);
            w.data = 0;
            w.own = 0;
        }
    }
    do {
        WRITE_FILE__rd_fn_80248154(*arg * 0x18000 + 0x4000, buf2)
    done:
        lbl_804CBFCC = err;
    } while (err == -3);
    fn_80079978(buf);
    fn_80079978(work);
    return 0;
}
}
