#ifndef FE10_NATIVE_WINDOW_LAYOUT_H
#define FE10_NATIVE_WINDOW_LAYOUT_H

/* Native views over big-endian .cms window Layout and Part records.
   Keep the exact Wii byte offsets and avoid writing 8-byte host pointers
   into 4-byte Wii slots (vptr at +4, PicPart::tex at +0xC, Mov2::buf at +0x14). */

struct Fe10WinBeU16 {
    u8 raw[2];
    operator u16() const { return (u16)(((u16)raw[0] << 8) | raw[1]); }
    Fe10WinBeU16& operator=(u16 v) {
        raw[0] = (u8)(v >> 8);
        raw[1] = (u8)(v & 0xFF);
        return *this;
    }
};

struct Fe10WinBeS16 {
    u8 raw[2];
    operator s16() const { return (s16)(((u16)raw[0] << 8) | raw[1]); }
    Fe10WinBeS16& operator=(s16 v) {
        u16 u = (u16)v;
        raw[0] = (u8)(u >> 8);
        raw[1] = (u8)(u & 0xFF);
        return *this;
    }
};

struct Fe10WinBeU32 {
    u8 raw[4];
    operator u32() const { return fe10_ld32(raw); }
};

struct Fe10WinBeF32 {
    u8 raw[4];
    operator f32() const {
        u32 bits = fe10_ld32(raw);
        f32 value;
        __builtin_memcpy(&value, &bits, sizeof(value));
        return value;
    }
};

struct Fe10WinBeStr {
    u8 raw[4];
    operator const char*() const { return (const char*)fe10_p32(fe10_ld32(raw)); }
    operator char*() const { return (char*)fe10_p32(fe10_ld32(raw)); }
};

struct Mov2 {
    u8 pad0[2];
    Fe10WinBeS16 z;
    u8 pad4[4];
    Fe10WinBeStr name;
    Fe10WinBeS16 xC;
    Fe10WinBeS16 xE;
    Fe10WinBeU32 fl;
    u8 buf_raw[4];
    int o18;
    int o1C;
};

struct Part {
    u8 type;
    u8 pad1;
    Fe10WinBeS16 z;
    u8 vt_raw[4];
};

struct PicPart : Part {
    Fe10WinBeStr path;   /* 0x08 */
    u8 tex_raw[4];       /* 0x0C */
    u8 fl;               /* 0x10 */
    u8 b11;              /* 0x11 */
    u8 b12;              /* 0x12 */
    u8 b13;              /* 0x13 */
    Fe10WinBeS16 x0;     /* 0x14 */
    Fe10WinBeS16 y0;     /* 0x16 */
    Fe10WinBeS16 x1;     /* 0x18 */
    Fe10WinBeS16 y1;     /* 0x1A */
    Fe10WinBeU16 u0;     /* 0x1C */
    Fe10WinBeU16 v0;     /* 0x1E */
    Fe10WinBeU16 u1;     /* 0x20 */
    Fe10WinBeU16 v1;     /* 0x22 */
    Color c[4];          /* 0x24 */
};

struct RectPart {
    u8 type;
    u8 pad1;
    Fe10WinBeS16 z;
    u8 vt_raw[4];
    Fe10WinBeS16 x0, y0, x1, y1; /* 0x08 */
    Color c[4];                  /* 0x10 */
};

struct TextPart {
    u8 type;
    u8 pad1;
    Fe10WinBeS16 z;
    u8 vt_raw[4];
    Fe10WinBeStr msg;    /* 0x08 */
    Fe10WinBeS16 x;      /* 0x0C */
    Fe10WinBeS16 y;      /* 0x0E */
    u8 b10;
    u8 b11;
    u8 color;            /* 0x12 */
    u8 pad13;
    s8 align;            /* 0x14 */
};

struct ListEntry {
    Fe10WinBeS16 a;
    Fe10WinBeS16 b;
    u8 c;
    u8 pad5;
    u8 d;
    u8 pad7;
};

struct ListPart {
    u8 pad[8];
    Fe10WinBeS16 n;      /* 0x08 */
    ListEntry e[1];      /* 0x0A */
};

struct Layout {
    u8 pad0[4];
    u8 n;                /* 0x04 */
    u8 mode;             /* 0x05 */
    Fe10WinBeU16 z;      /* 0x06 */
    Fe10WinBeF32 rate;   /* 0x08 */
    u8 bC;
    u8 bD;
    u8 bE;
    u8 bF;
    u8 pad10[4];
    u8 parts_raw[4];     /* 0x14 */

    Part* part(int i) const {
        return (Part*)fe10_p32(fe10_ld32(parts_raw + i * 4));
    }
};

struct PartH {
    u8 type;
    u8 size;
    u8 pad[2];
    u8 vt_raw[4];
};

typedef char fe10_win_layout_check[
    (sizeof(Part) == 0x08 &&
     sizeof(PicPart) == 0x34 &&
     sizeof(RectPart) == 0x20 &&
     __builtin_offsetof(Layout, parts_raw) == 0x14 &&
     __builtin_offsetof(ListPart, e) == 0x0A) ? 1 : -1];

extern "C" {
void** fe10_window_part_slot(const void* part);
void fe10_window_part_v08(Part* part, int arg);
void fe10_window_part_v0C(Part* part, int arg);
void fe10_window_part_v10(Part* part);
}

#endif
