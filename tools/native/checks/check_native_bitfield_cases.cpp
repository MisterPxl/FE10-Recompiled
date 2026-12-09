/* Probe of tools/native/checks/check_native_bitfield_cases.py: the bit-field cases of the port, against the console numbers.
 *
 * The console (CodeWarrior, big-endian) gives the first declared bit-field of a unit its most significant bit: a
 * field declared at bit `pos` (counted from the top) of a `width`-bit unit has the mask ((1 << width) - 1) <<
 * (unit - pos - width). Every expectation below is decoded that way from the numbers, never from clang's layout.
 *
 * The records are copied from the overlaid text of the game (headers of the report), the functions are the real
 * overlaid sources, linked with the stubs of this file.
 *
 * Arguments: <save file or ""> <report directory>. Exit code: the number of failed checks.
 */
#include <cstdarg>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef signed char s8;
typedef signed int s32;
typedef float f32;

namespace opt {
#include "opt.h"
}
namespace item {
#include "item.h"
#include "item_color.h"
#include "item_slot.h"
}
namespace mslA {
#include "msl_string.h"
}
namespace mslB {
#include "msl_string_b.h"
}
namespace mslC {
#include "msl_string_c.h"
}
namespace sso {
#include "sso_str.h"
#include "str.h"
}
namespace wA {
#include "wstr.h"
}
namespace wB {
#include "wstr_b.h"
}
namespace rb0 {
#include "runbits_0.h"
}
namespace rb1 {
#include "runbits_1.h"
}
namespace rb2 {
#include "runbits_2.h"
}
namespace rb3 {
#include "runbits_3.h"
}
namespace rb4 {
#include "runbits_4.h"
}
namespace rb5 {
#include "runbits_5.h"
}

static int g_failed = 0;

static void check(bool ok, const char* format, ...)
{
    char text[512];
    va_list args;
    va_start(args, format);
    std::vsnprintf(text, sizeof text, format, args);
    va_end(args);
    std::printf("  %s %s\n", ok ? "ok  " : "FAIL", text);
    if (!ok)
        g_failed++;
}

static u32 be32(const u8* p) { return (u32)p[0] << 24 | (u32)p[1] << 16 | (u32)p[2] << 8 | p[3]; }

/* ------------------------------------------------------------------------------------------------ stubs */

static std::vector<u32> g_words; /* fn_8008A1DC */
static size_t g_nextWord = 0;
static std::vector<u16> g_halves; /* fn_8008A1B4 */
static size_t g_nextHalf = 0;
static std::vector<u8> g_bytes; /* fn_8008A1A0 */
static size_t g_nextByte = 0;
static std::string g_log;
static int g_soundMode = 1;
static std::vector<u32> g_written;
static item::ItemE g_item;

extern "C" {
u32 lbl_804CB700 = 0;
u8 lbl_80361260[0xA8];
void* lbl_804CBFC8 = 0;

u32 fn_8008A1DC(void*) { return g_nextWord < g_words.size() ? g_words[g_nextWord++] : 0; }
u16 fn_8008A1B4(void*) { return g_nextHalf < g_halves.size() ? g_halves[g_nextHalf++] : 0; }
u8 fn_8008A1A0(void*) { return g_nextByte < g_bytes.size() ? g_bytes[g_nextByte++] : 0; }
void fn_8008A3D8(void*, char* s, int n) { std::strncpy(s, "FORGED", (size_t)n); }
void fn_8008A5AC(void*, int) {}
void fn_8008A5C0(void*, int) {}
void fn_8008A5E4(void*, int v) { g_written.push_back((u32)v); }
void fn_8008A780(void*, int, void*) {}
void fn_8024BCA0() {}
u8 fn_80325A2C() { return (u8)g_soundMode; }
void fn_8024DDF8(int v) { g_log += "D" + std::to_string(v) + " "; }
void fn_8007A84C(int v) { g_log += "A" + std::to_string(v) + " "; }
void fn_8007A83C(int v) { g_log += "B" + std::to_string(v) + " "; }
void fn_8008D414(s8, s8, s8) {}
void fn_80250AB4(f32, f32) {}
void fn_80250B60(f32, f32) {}
void fn_80250C0C(f32, f32) {}
void fn_80250CB8(f32, f32) {}
void* fn_8010B204(int) { return &g_item; }
void* fn_80244690(void*, int) { return 0; }
void fn_80110D38(void*) {}
void fn_80079E70(int) {}
void fn_8028392C(void*, int, int, unsigned char, void*, int) {}
void fn_80244D90(void*) {}
void fn_80245DC4(void*) {}
int* fn_8024BC94() { return 0; }

void fn_801094F8(void* o, void* r);
void fn_80109744(void* o);
void fn_801097FC(void* o);
void fn_8010940C(void* o, void* w);
void fn_80111E48(void* s, void* r);
int fn_801120C0(void* s, s8 v);
void fn_80106190(void** p);
void fn_80025660(s32 arg0);
}

/* ------------------------------------------------------------------------------------------------ options */

struct OptField {
    const char* name;
    int word;
    int pos;
    int width;
    u32 (*get)(const opt::Opt&);
};
#define OPT_FIELD(word, name, pos, width) {#name, word, pos, width, [](const opt::Opt& o) -> u32 { return o.name; }}
static const OptField kOptFields[] = {
    OPT_FIELD(0, a0, 0, 2), OPT_FIELD(0, a2, 2, 1), OPT_FIELD(0, a3, 3, 2), OPT_FIELD(0, a5, 5, 1),
    OPT_FIELD(0, a6, 6, 1), OPT_FIELD(0, a7, 7, 1), OPT_FIELD(0, a8, 8, 2), OPT_FIELD(0, a10, 10, 1),
    OPT_FIELD(0, a11, 11, 1), OPT_FIELD(0, a12, 12, 2), OPT_FIELD(0, a14, 14, 5), OPT_FIELD(0, a19, 19, 1),
    OPT_FIELD(0, a20, 20, 2), OPT_FIELD(0, a22, 22, 1), OPT_FIELD(0, a23, 23, 1), OPT_FIELD(0, a24, 24, 1),
    OPT_FIELD(0, a25, 25, 2), OPT_FIELD(0, a27, 27, 1), OPT_FIELD(0, a28, 28, 1), OPT_FIELD(0, a29, 29, 1),
    OPT_FIELD(0, a30, 30, 2), OPT_FIELD(1, b0, 0, 4), OPT_FIELD(1, b4, 4, 1), OPT_FIELD(1, b5, 5, 1),
    OPT_FIELD(1, b6, 6, 2), OPT_FIELD(1, b8, 8, 2), OPT_FIELD(1, b10, 10, 22),
};

static u32 decode(u32 word, int pos, int width)
{
    return (word >> (32 - pos - width)) & (width == 32 ? 0xFFFFFFFFu : ((1u << width) - 1));
}

static void probeOptions(const char* what, u32 w0, u32 w1)
{
    std::printf("options, %s: words 0x%08X 0x%08X\n", what, w0, w1);
    /* 1. Every field, read as the 38 views of the game read it. */
    opt::Opt o;
    std::memset(&o, 0, sizeof o);
    ((u32*)&o)[0] = w0;
    ((u32*)&o)[1] = w1;
    int wrong = 0;
    std::string first;
    for (const OptField& f : kOptFields) {
        u32 want = decode(f.word ? w1 : w0, f.pos, f.width);
        u32 got = f.get(o);
        if (want != got) {
            if (wrong++ == 0)
                first = std::string(f.name) + ": console " + std::to_string(want) + ", port " + std::to_string(got);
        }
    }
    check(wrong == 0, "%zu fields decode as the console (%d wrong%s%s)", sizeof kOptFields / sizeof kOptFields[0],
          wrong, wrong ? ", first " : "", first.c_str());

    /* 2. The real reader (fn_801094F8), then the real applier (fn_801097FC). */
    alignas(8) u8 buf[0x40];
    std::memset(buf, 0, sizeof buf);
    g_words = {w0, w1};
    g_nextWord = 0;
    fn_801094F8(buf, 0);
    check(((u32*)buf)[0] == w0 && ((u32*)buf)[1] == w1, "fn_801094F8 keeps the two option words as numbers");
    u32 a20 = decode(w0, 20, 2), b5 = decode(w1, 5, 1), b8 = decode(w1, 8, 2);
    std::string want;
    want += "D" + std::to_string(a20 == 2 ? 2 : a20 == 0 ? 3 : 0) + " ";
    want += b5 ? "B1 " : "A1 ";
    if (b8 == 2)
        want += "A6 ";
    else if (b8 == 0)
        want += "A6 B2 ";
    else if (b8 == 1)
        want += "B6 ";
    g_log.clear();
    fn_801097FC(buf);
    check(g_log == want, "fn_801097FC acts on a20=%u b5=%u b8=%u: calls \"%s\", expected \"%s\"", a20, b5, b8,
          g_log.c_str(), want.c_str());
}

static void probeOptionsWriter()
{
    std::printf("options, the writer\n");
    for (int mode = 0; mode < 3; mode++) {
        alignas(8) u8 buf[0x40];
        std::memset(buf, 0, sizeof buf);
        g_soundMode = mode;
        fn_80109744(buf);
        u32 a20 = mode == 0 ? 0 : mode == 1 ? 1 : 2;
        u32 want0 = (1u << 27) | (a20 << 10); /* a3 = 1 (pos 3, width 2), a20 (pos 20, width 2) */
        u32 want1 = 1u << 22;                 /* b8 = 1 (pos 8, width 2) */
        g_written.clear();
        fn_8010940C(buf, 0);
        check(((u32*)buf)[0] == want0 && ((u32*)buf)[1] == want1,
              "fn_80109744 (sound mode %d) builds 0x%08X 0x%08X, expected 0x%08X 0x%08X", mode, ((u32*)buf)[0],
              ((u32*)buf)[1], want0, want1);
        check(g_written.size() >= 2 && g_written[0] == want0 && g_written[1] == want1,
              "fn_8010940C writes the two numbers 0x%08X 0x%08X to the stream", g_written.size() > 0 ? g_written[0] : 0,
              g_written.size() > 1 ? g_written[1] : 0);
    }
    g_soundMode = 1;
}

static void probeSave(const char* path)
{
    std::printf("options of the real console save\n");
    FILE* file = path[0] ? std::fopen(path, "rb") : 0;
    if (!file) {
        std::printf("  (no save given: not checked)\n");
        return;
    }
    std::vector<u8> data(0x4000 + 3 * 0x18000);
    size_t n = std::fread(data.data(), 1, data.size(), file);
    std::fclose(file);
    int used = 0;
    for (int k = 0; k < 3 && 0x4000 + (size_t)k * 0x18000 + 0x48 <= n; k++) {
        size_t at = 0x4000 + (size_t)k * 0x18000;
        if (be32(&data[at]) != 0x46453130)
            continue;
        used++;
        char name[32];
        std::snprintf(name, sizeof name, "slot %d", k);
        probeOptions(name, be32(&data[at + 0x40]), be32(&data[at + 0x44]));
    }
    check(used > 0, "the save has at least one slot with the FE10 header (%d)", used);
}

/* ------------------------------------------------------------------------------------------------ item flag */

static void probeItem()
{
    std::printf("item flag f20 (bit 0x20 of the flag byte)\n");
    std::memset(&g_item, 0, sizeof g_item);
    g_item.price = 100;
    static const u8 flags[] = {0x20, 0x04, 0x01, 0x80, 0xDF, 0xFF, 0x00, 0x24};
    for (u8 f : flags) {
        item::FSlot slot;
        std::memset(&slot, 0, sizeof slot);
        u8 reader[16] = {0};
        g_halves = {5, (u16)((3u << 8) | f)};
        g_nextHalf = 0;
        g_bytes = {9, 2, 3, 4, 10, 20, 30, 255};
        g_nextByte = 0;
        fn_80111E48(&slot, reader);
        bool forged = (f & 0x20) != 0;
        bool bits[8] = {slot.f80 != 0, slot.f40 != 0, slot.f20 != 0, slot.f10 != 0,
                        slot.f08 != 0, slot.f04 != 0, slot.f02 != 0, slot.f01 != 0};
        int wrong = 0;
        for (int i = 0; i < 8; i++)
            if (bits[i] != (((f >> (7 - i)) & 1) != 0))
                wrong++;
        check(wrong == 0, "flag byte 0x%02X: the 8 flags f80..f01 are its bits (%d wrong)", f, wrong);
        check(slot.uses == 3, "flag byte 0x%02X: uses = %u", f, slot.uses);
        check(g_nextByte == (forged ? 8u : 0u),
              "flag byte 0x%02X: the reader takes the %zu forged-item bytes only when 0x20 is set (expected %u)", f,
              g_nextByte, forged ? 8u : 0u);
        int price = fn_801120C0(&slot, -1);
        f32 mt = (f32)(9 * 9);
        int wantPrice = forged ? (int)(mt * (0.1f * (f32)(100 * 3))) : 0;
        check(price == wantPrice, "flag byte 0x%02X: fn_801120C0(-1) = %d, expected %d", f, price, wantPrice);
    }
    std::printf("  info FSlot::uses is at +%zu here (console 4): the unit keeps a host pointer at +0, so the flag byte\n"
                "       is at +%zu while auto/80110000/fn_80110DA8.c reads byte 5 with 0x20: independent of the\n"
                "       bit order, not covered by this probe\n",
                offsetof(item::FSlot, uses), offsetof(item::FSlot, uses) + 1);
}

/* ------------------------------------------------------------------------------------------------ SFile */

static void probeHeader()
{
    std::printf("SFile header, pad67 (byte 0x67 of each header)\n");
    u8* buf = (u8*)std::calloc(1, 0x26000);
    void* p = buf;
    fn_80106190(&p);
    static const size_t heads[3] = {0x2000, 0x6000, 0xA000};
    for (int i = 0; i < 3; i++) {
        size_t h = heads[i];
        check(buf[h + 0x67] == 0x80, "header %d: byte 0x%zX = 0x%02X, expected 0x80 (pad67 is the top bit)", i,
              h + 0x67, buf[h + 0x67]);
        check(buf[h + 0x62] == (u8)i && buf[h + 0x64] == (u8)(3 + i) && buf[h + 0x65] == 4 && buf[h + 0x66] == 0,
              "header %d: bytes 0x62/0x64/0x65/0x66 = %u/%u/%u/%u", i, buf[h + 0x62], buf[h + 0x64], buf[h + 0x65],
              buf[h + 0x66]);
    }
    std::printf("  info magic bytes at 0x2040: %02X %02X %02X %02X (console: 46 45 38 4A; a host store, not a bit-field "
                "matter)\n",
                buf[0x2040], buf[0x2041], buf[0x2042], buf[0x2043]);
    std::free(buf);
}

/* ------------------------------------------------------------------------------------------------ RunBits */

template <class T>
static void probeRunBits(const char* file)
{
    u32 w = 0xFFFFFFFFu;
    ((T*)&w)->b4 = 0;
    bool clear = w == 0xFFFFFFFBu;
    u32 four = 0, two = 0, one = 0;
    ((T*)&four)->b4 = 1;
    ((T*)&two)->b2 = 1;
    ((T*)&one)->b1 = 1;
    check(clear && four == 4 && two == 2 && one == 1,
          "%s: b4 = 0 on all ones gives 0x%08X (0xFFFFFFFB); b4/b2/b1 = 1 give %u/%u/%u (4/2/1)", file, w, four, two,
          one);
}

static void probeGlobalWord()
{
    std::printf("RunBits.b4 and the masks of lbl_804CB700\n");
    probeRunBits<rb0::RunBits>("fn_8009E900");
    probeRunBits<rb1::RunBits>("fn_8009CF6C");
    probeRunBits<rb2::RunBits>("fn_800A04C8");
    probeRunBits<rb3::RunBits>("fn_800A15F4");
    probeRunBits<rb4::RunBits>("fn_800A1848");
    probeRunBits<rb5::RunBits>("fn_8009EEEC");
    lbl_804CB700 = 0;
    fn_80025660(0);
    check(lbl_804CB700 == 0x200100u, "fn_80025660 sets 0x200000 | 0x100: word = 0x%08X", lbl_804CB700);
    ((rb0::RunBits*)&lbl_804CB700)->b4 = 1;
    check(lbl_804CB700 == 0x200104u && (lbl_804CB700 & 0x100000u) == 0,
          "then b4 = 1 adds the console mask 4 and leaves the 0x100000 that fn_80022700 tests: 0x%08X", lbl_804CB700);
}

/* ------------------------------------------------------------------------------------------------ strings */

template <class T>
static void probeMsl(const char* file)
{
    T m;
    std::memset(&m, 0, sizeof m);
    m.s.isLong = 1;
    u8 b0 = ((u8*)&m)[0];
    m.s.size = 5;
    u8 b1 = ((u8*)&m)[0];
    std::memset(&m, 0, sizeof m);
    m.l.isLong = 1;
    u8 b2 = ((u8*)&m)[0];
    check(b0 == 0x80 && b1 == 0x85 && b2 == 0x80 && sizeof(T) == 16 && __builtin_offsetof(T, l.size) == 4,
          "%s MslString: first byte 0x%02X (flag), 0x%02X (flag + size 5), 0x%02X (long view); size %zu, l.size at +%zu", file,
          b0, b1, b2, sizeof(T), (size_t)__builtin_offsetof(T, l.size));
}

template <class W>
static void probeW(const char* file)
{
    W w;
    std::memset(&w, 0, sizeof w);
    w.heap = 1;
    u8 b0 = ((u8*)&w)[0];
    w.len7 = 5;
    u8 b1 = ((u8*)&w)[0];
    check(sizeof(W) == 16 && __builtin_offsetof(W, inl) == 1 && __builtin_offsetof(W, ptr) == 8 &&
              b0 == 0x80 && b1 == 0x85,
          "%s WStr: size %zu (16), buffer at +%zu (1), pointer at +%zu (8), first byte 0x%02X (flag), 0x%02X (flag + len 5)",
          file, sizeof(W), (size_t)__builtin_offsetof(W, inl), (size_t)__builtin_offsetof(W, ptr), b0, b1);
}

static void probeStrings()
{
    std::printf("small-string flag: byte 0, bit 7\n");
    probeMsl<mslA::MslString>("fn_80128AA0");
    probeMsl<mslB::MslString>("fn_80244470");
    probeMsl<mslC::MslString>("fn_80216A8C");
    probeW<wA::WStr>("fn_801D5914");
    probeW<wB::WStr>("fn_801D41FC");
    sso::SsoStr q;
    std::memset(&q, 0, sizeof q);
    q.isLong = 1;
    check(((u8*)&q)[0] == 0x80, "fn_80024EFC SsoStr: first byte 0x%02X (0x80)", ((u8*)&q)[0]);
    sso::Str s;
    std::memset(&s, 0, sizeof s);
    s.s.lng = 1;
    u8 flag = ((u8*)&s)[0];
    s.s.len = 7;
    u8 flagLen = ((u8*)&s)[0];
    std::memset(&s, 0, sizeof s);
    s.l.lng = 1;
    sso::strSetCap(&s, 0x1234567);
    u8 afterCap = ((u8*)&s)[0];
    check(flag == 0x80 && flagLen == 0x87 && s.l.lng == 1 && (afterCap & 0x80) == 0x80 &&
              sso::strCap(&s) == 0x1234567u,
          "fn_80024EFC Str: first byte 0x%02X (flag), 0x%02X (flag + len 7), after strSetCap 0x%02X, capacity 0x%X", flag,
          flagLen, afterCap, sso::strCap(&s));
}

int main(int argc, char** argv)
{
    const char* save = argc > 1 ? argv[1] : "";
    probeOptions("synthetic vector (every field distinct)", 0xB6D5A93Cu, 0x5C2E9A71u);
    probeOptionsWriter();
    probeSave(save);
    probeItem();
    probeHeader();
    probeGlobalWord();
    probeStrings();
    std::printf("%d check(s) failed\n", g_failed);
    return g_failed > 255 ? 255 : g_failed;
}
