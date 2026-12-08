/* Probe of tools/native/overlays/native_save_overlay.py on the native layout, outside the game: the name table of the root
 * save block (fn_8024519C, fn_802452B4, fn_80245368, fn_801E74CC), the creation of the save file, the
 * round trip of the system block through FE10_US.dat, the slot writers, the slot copy and the slot reader.
 *
 * The game objects are the overlaid sources; the file system is native-port/windows_nand.c on a fresh root.
 * The integer stream methods of MemStream (rD fn_80089AA8.cpp) are stand-ins here, big-endian with the
 * cursor at offset 8 like the native MemStream; fn_8008A1A0, fn_8008A5AC, fn_8008A43C, fn_8008A780 and
 * fn_8008A48C are the game's. Usage: check-save.exe <nand root>.
 */
#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <malloc.h>

#include "save_worker_args.h"

typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int32_t s32;
typedef int64_t s64;

extern "C" {
int fe10_native_ptr32_set_window(void* base, size_t size);
u32 fe10_native_ptr32_encode(const void* pointer);

void fn_8024519C(void* names, const char* name);
void fn_802452B4(void* names, const char* name);
u32 fn_80245368(void* names, const char* name);
void fn_801E74CC(void);
int fe10_native_80246E68(void* arg);
int fn_802479A8(void);
int fn_80247D88(void);
int fn_802488B8(Fe10SaveWorkerArgs* arg);
int fn_8024953C(Fe10SaveWorkerArgs* arg);
int fn_80248CCC(s8* arg);
int fe10_native_8024A410(s8* arg);
void fn_8008A43C(void* stream, s32 size, void* to);

alignas(32) u8 lbl_80427820[0x1BE0];
alignas(32) u8 lbl_80429400[0x1070];
u8* lbl_804CBFD0;
s32 lbl_804CBFCC;
const char* lbl_804CAAB0 = "./";
const char* lbl_804CAAB4 = "banner.bin";
const char* lbl_804CAAB8 = "FE10_US.dat";
char lbl_80372B4C[0x80];
char lbl_8036EE94[0x40];
char lbl_80380928[0x18];
char lbl_80380940[0x18];
u8 lbl_803810B0[0x18];
}

static int g_failures;
static int g_checks;

static void check(bool ok, const char* what)
{
    g_checks++;
    if (!ok)
        g_failures++;
    std::printf("%s: %s\n", ok ? "ok" : "FAIL", what);
}

static u32 be32(const u8* p) { return (u32)p[0] << 24 | (u32)p[1] << 16 | (u32)p[2] << 8 | p[3]; }
static u64 be64(const u8* p) { return (u64)be32(p) << 32 | be32(p + 4); }
static u32 host32(const u8* block, u32 offset) { u32 v; std::memcpy(&v, block + offset, 4); return v; }
static void setHost32(u8* block, u32 offset, u32 v) { std::memcpy(block + offset, &v, 4); }

/* Stand-ins for the MemStream methods that are not under test. */
static u8*& cursor(void* stream) { return *(u8**)((u8*)stream + sizeof(void*)); }
extern "C" {
void fn_8008A5C0(void* s, u16 v) { u8*& c = cursor(s); c[0] = v >> 8; c[1] = (u8)v; c += 2; }
void fn_8008A5E4(void* s, u32 v) { u8*& c = cursor(s); for (int i = 0; i < 4; i++) c[i] = (u8)(v >> (24 - 8 * i)); c += 4; }
void fn_8008A628(void* s, u64 v) { fn_8008A5E4(s, (u32)(v >> 32)); fn_8008A5E4(s, (u32)v); }
u16 fn_8008A1B4(void* s) { u8*& c = cursor(s); u16 v = (u16)(c[0] << 8 | c[1]); c += 2; return v; }
u32 fn_8008A1DC(void* s) { u8*& c = cursor(s); u32 v = be32(c); c += 4; return v; }
u64 fn_8008A22C(void* s) { u8*& c = cursor(s); u64 v = be64(c); c += 8; return v; }
void fn_8008A5AC(void* s, u8 v);
}

/* The rest of the game the save code calls. */
static const char* const kTable1 = "conv_table";
static const char* const kTable2 = "yell_table";
static u8* g_table1;
static u8* g_table2;
static int g_banner_calls;
static int g_slot_reads;
static bool g_reader_layout;
static bool g_reader_copy;

extern "C" {
s32 fn_80076D18(const char* s) { s32 h = 0; while (*s) h += (u8)*s++; return h; }
int fn_80291188(const char* a, const char* b) { return std::strcmp(a, b); }
void* fn_80079958(u32 size, u32 align) { return _aligned_malloc(size, align); }
void* fn_80079940(u32 size, u32 align) { return _aligned_malloc(size, align); }
void fn_80079978(void* p) { _aligned_free(p); }
void fn_80078E24(void* p) { _aligned_free(p); }
void fn_8017F44C(void* p, s32 v, u32 n) { std::memset(p, v, n); }
int fn_80290D04(char* to, u32 size, const char* format, ...)
{
    va_list args;
    va_start(args, format);
    int n = std::vsnprintf(to, size, format, args);
    va_end(args);
    return n;
}
u8 fn_80244D88(void) { return 1; }
void* fn_8024BC94(void) { return lbl_80427820; }
void* fn_80076F54(const char* name)
{
    if (name == lbl_8036EE94 + 0xf)
        return g_table1;
    if (name == lbl_8036EE94 + 0x1e)
        return g_table2;
    return 0;
}
s64 OSGetTime(void) { return 0x0123456789ABCDEFLL; }
int fn_802465E0(void*) { g_banner_calls++; lbl_804CBFCC = 0; return 0; }
int fn_80246ADC(void) { return 0; }
void fn_8010940C(void*, void*) {}
void fn_801094F8(void*, void*) {}
/* Slot serializer: the start of the system data, as fn_80245E44 writes it. */
void fn_8024BD18(void* w)
{
    fn_8008A628(w, 0x4645313041444154ULL);
    fn_8008A5E4(w, 0x20060920);
    fn_8008A5E4(w, 0x11);
    fn_8008A628(w, 0);
    fn_8008A5E4(w, 0);
    fn_8008A5E4(w, host32(lbl_80429400, 0x1C));
    fn_8008A628(w, 0);
    fn_8008A628(w, 0);
    fn_8008A5AC(w, lbl_80429400[0x30]);
}
void fn_8024BED8(void* r)
{
    g_slot_reads++;
    void** fields = (void**)r;
    g_reader_layout = fields[0] == lbl_804CBFD0 && fields[1] == lbl_804CBFD0 &&
                      *((u8*)r + 0x18) == 0 && *(void**)((u8*)r + 0x20) == lbl_803810B0;
    char magic[8];
    fn_8008A43C(r, 8, magic);
    g_reader_copy = std::memcmp(magic, "FE10ADAT", 8) == 0 && cursor(r) == lbl_804CBFD0 + 8;
}
}

static u32 crc32(const u8* p, size_t n, size_t hole)
{
    u32 c = 0xFFFFFFFF;
    for (size_t i = 0; i < n; i++) {
        u8 b = (i >= hole && i < hole + 4) ? 0 : p[i];
        c ^= b;
        for (int j = 0; j < 8; j++)
            c = (c & 1) ? (c >> 1) ^ 0xEDB88320 : c >> 1;
    }
    return c ^ 0xFFFFFFFF;
}

static char g_save_path[1024];

static u8* readSave(size_t* size)
{
    FILE* f = std::fopen(g_save_path, "rb");
    if (!f)
        return 0;
    std::fseek(f, 0, SEEK_END);
    *size = (size_t)std::ftell(f);
    std::fseek(f, 0, SEEK_SET);
    u8* data = (u8*)std::malloc(*size ? *size : 1);
    *size = std::fread(data, 1, *size, f);
    std::fclose(f);
    return data;
}

static void patchSave(long offset, u8 value)
{
    FILE* f = std::fopen(g_save_path, "r+b");
    if (!f)
        return;
    std::fseek(f, offset, SEEK_SET);
    std::fputc(value, f);
    std::fclose(f);
}

static bool headerOk(const u8* file, size_t at, u64 magic, u32 date, size_t size)
{
    return be64(file + at) == magic && be32(file + at + 8) == date &&
           be32(file + at + 0x18) == crc32(file + at, size, 0x18);
}

static u8* g_window;
static size_t g_window_used = 0x100;

static char* windowString(const char* s)
{
    char* at = (char*)g_window + g_window_used;
    std::strcpy(at, s);
    g_window_used += std::strlen(s) + 1;
    return at;
}

static void setBe32(u8* p, u32 v) { p[0] = v >> 24; p[1] = v >> 16; p[2] = v >> 8; p[3] = (u8)v; }

static void probeNames()
{
    static u8 block[0x1BE0];
    char* ike = windowString("Ike");
    char* soren = windowString("Soren");
    char* anagram = windowString("kIe");
    fn_8024519C(block, ike);
    fn_8024519C(block, soren);
    fn_8024519C(block, anagram);
    check(host32(block, 0x3C) == fe10_native_ptr32_encode(ike) &&
          host32(block, 0x40) == fe10_native_ptr32_encode(soren) &&
          host32(block, 0x44) == fe10_native_ptr32_encode(anagram),
          "names are window offsets at 0x3C, 4 bytes apart");
    check(host32(block, 0xC3C) == (u32)fn_80076D18("Ike") && host32(block, 0xC44) == (u32)fn_80076D18("kIe"),
          "hashes at 0xC3C");
    char copy[] = "Ike";
    fn_8024519C(block, copy);
    check(host32(block, 0x48) == 0, "a name already present (other pointer) is not added again");
    fn_802452B4(block, "kIe");
    check(block[0x183C] == 0x04, "the flag of the third name is bit 2 of the byte at 0x183C");
    check(fn_80245368(block, "kIe") == 1 && fn_80245368(block, "Ike") == 0, "same hash, told apart by the name");
    check(fn_80245368(block, "Mist") == 0, "an unknown name has no flag");

    std::memset(block, 0, sizeof(block));
    char name[16];
    for (int i = 0; i < 0x300; i++) {
        std::snprintf(name, sizeof(name), "n%03x", i);
        fn_8024519C(block, windowString(name));
    }
    fn_8024519C(block, windowString("extra"));
    fn_802452B4(block, "n2ff");
    check(host32(block, 0x3C + 4 * 0x2FF) != 0 && fn_80245368(block, "n2ff") == 1 &&
          fn_80245368(block, "extra") == 0 && host32(block, 0xC3C) == (u32)fn_80076D18("n000"),
          "a full table (0x300 names) keeps its entries and ignores one more");
}

static void probeConversations()
{
    std::strcpy(lbl_8036EE94 + 0xf, kTable1);
    std::strcpy(lbl_8036EE94 + 0x1e, kTable2);
    g_window_used = (g_window_used + 7) & ~(size_t)7;
    g_table1 = g_window + g_window_used;
    g_window_used += 4 + 2 * 0x30;
    g_table2 = g_window + g_window_used;
    g_window_used += 4 + 0x2c;
    const char* convA = windowString("Conv_A");
    const char* convB = windowString("Conv_B");
    const char* yellA = windowString("Yell_A");
    const char* yellB = windowString("Yell_B");
    setBe32(g_table1, 2);
    setBe32(g_table1 + 4 + 0xc, fe10_native_ptr32_encode(convA));
    setBe32(g_table1 + 4 + 0x30 + 0xc, fe10_native_ptr32_encode(convB));
    setBe32(g_table2, 1);
    setBe32(g_table2 + 4 + 0x20, fe10_native_ptr32_encode(yellA));
    setBe32(g_table2 + 4 + 0x24, fe10_native_ptr32_encode(yellB));
    setBe32(g_table2 + 4 + 0x28, fe10_native_ptr32_encode(convA));
    std::memset(lbl_80427820, 0, sizeof(lbl_80427820));
    fn_801E74CC();
    check(host32(lbl_80427820, 0x3C) == fe10_native_ptr32_encode(convA) &&
          host32(lbl_80427820, 0x40) == fe10_native_ptr32_encode(convB) &&
          host32(lbl_80427820, 0x44) == fe10_native_ptr32_encode(yellA) &&
          host32(lbl_80427820, 0x48) == fe10_native_ptr32_encode(yellB) && host32(lbl_80427820, 0x4C) == 0,
          "fn_801E74CC registers the big-endian conversation tables (4 names, one repeated)");
}

static void probeCreate()
{
    lbl_804CBFCC = 1;
    fe10_native_80246E68(0);
    check(lbl_804CBFCC == 0 && g_banner_calls == 1, "creation succeeds and writes the banner");
    size_t size = 0;
    u8* file = readSave(&size);
    check(file && size == 0x124000, "FE10_US.dat is 0x124000 bytes");
    if (!file || size != 0x124000)
        return;
    check(std::memcmp(file, "FE10ASYS", 8) == 0 && be32(file + 8) == 0x20061002 && be32(file + 0xC) == 7,
          "system block: magic, date and version 7 big-endian");
    check(headerOk(file, 0, 0x4645313041535953ULL, 0x20061002, 0x4000), "system block CRC at 0x18 is valid");
    check(be64(file + 0x10) == 0x0123456789ABCDEFULL, "creation time big-endian at 0x10");
    bool empty = true;
    for (size_t i = 0x4000; i < size; i++)
        empty = empty && file[i] == 0xFF;
    check(empty, "the slots are 0xFF");
    check(host32(lbl_80427820, 0x3C) != 0 && host32(lbl_80427820, 0x4C) == 0,
          "the conversation names are registered again by the creation");
    std::free(file);
}

static void fillRoot()
{
    u8* s = lbl_80427820;
    setHost32(s, 0x20, 0x10);
    setHost32(s, 0x24, 0xA5A5A5A5);
    for (u32 i = 0; i < 4; i++)
        setHost32(s, 0x2C + 4 * i, 1 + i);
    s[0x183C] = 0x81;
    s[0x183C + 0x5F] = 0x7E;
    for (u32 i = 0; i < 4; i++) {
        setHost32(s, 0x18A0 + 4 * i, 5 + i);
        setHost32(s, 0x18B4 + 4 * i, 9 + i);
    }
    setHost32(s, 0x18C8, 13);
    setHost32(s, 0x18CC, 14);
    setHost32(s, 0x18D4, 15);
    setHost32(s, 0x18D8, 16);
    setHost32(s, 0x18E0, 17);
    setHost32(s, 0x18E4, 18);
    u16 h = 0x1234;
    std::memcpy(s + 0x18E8, &h, 2);
    u64 id = 0x1122334455667788ULL, x = 0x0102030405060708ULL;
    u16 v = 0xBEEF;
    u32 a = 0xCAFEBABE;
    std::memcpy(s + 0x18F8, &id, 8);
    s[0x1900] = 2;
    s[0x1901] = 3;
    std::memcpy(s + 0x1902, &v, 2);
    std::memcpy(s + 0x1904, &a, 4);
    std::memcpy(s + 0x1908, &x, 8);
    s[0x1BC8] = 1;
    s[0x1BC9] = 4;
    s[0x1BCA] = 0x55;
    s[0x1BCB] = 0x66;
    setHost32(s, 0x1BCC, 0xDEADBEEF);
}

static void probeSystemBlock()
{
    fillRoot();
    static u8 expected[0x1BE0];
    std::memcpy(expected, lbl_80427820, sizeof(expected));
    lbl_804CBFCC = 1;
    fn_80247D88();
    check(lbl_804CBFCC == 0, "fn_80247D88 writes the system block");
    size_t size = 0;
    u8* file = readSave(&size);
    if (!file || size != 0x124000) {
        check(false, "FE10_US.dat readable after the write");
        return;
    }
    static const u8 log0[0x18] = {0x11, 0x22, 0x33, 0x44, 0x55, 0x66, 0x77, 0x88, 2, 3, 0xBE, 0xEF,
                                  0xCA, 0xFE, 0xBA, 0xBE, 1, 2, 3, 4, 5, 6, 7, 8};
    check(be32(file + 0x1C) == 0x10 && be32(file + 0x20) == 0xA5A5A5A5 && be32(file + 0x24) == 1 &&
          be32(file + 0x30) == 4, "bit set words of 0x20 and 0x2C big-endian from 0x1C");
    check(file[0x34] == 0x81 && file[0x34 + 0x5F] == 0x7E, "flag bytes of 0x183C raw at 0x34");
    check(be32(file + 0x94) == 5 && be32(file + 0xA4) == 9 && be32(file + 0xB4) == 13 && be32(file + 0xBC) == 15 &&
          be32(file + 0xC4) == 17 && be32(file + 0xC8) == 18, "bit set words of 0x18A0 to 0x18E0 big-endian");
    check(file[0xCC] == 0x12 && file[0xCD] == 0x34, "u16 fields big-endian at 0xCC");
    check(std::memcmp(file + 0xDC, log0, sizeof(log0)) == 0, "log entry 0 field by field, big-endian, at 0xDC");
    check(file[0x3AC] == 1 && file[0x3AD] == 4 && file[0x3AE] == 0x55 && file[0x3AF] == 0x66 &&
          be32(file + 0x3B0) == 0xDEADBEEF, "language, slot, two raw bytes and banner CRC after the log");
    check(headerOk(file, 0, 0x4645313041535953ULL, 0x20061002, 0x4000), "system block CRC still valid");
    std::free(file);

    std::memset(lbl_80427820, 0, sizeof(lbl_80427820));
    lbl_804CBFCC = 1;
    fn_802479A8();
    check(lbl_804CBFCC == 0, "fn_802479A8 reads the system block back");
    bool same = std::memcmp(lbl_80427820, expected, 0x18) == 0 &&
                std::memcmp(lbl_80427820 + 0x20, expected + 0x20, 8) == 0 &&
                std::memcmp(lbl_80427820 + 0x2C, expected + 0x2C, 16) == 0 &&
                std::memcmp(lbl_80427820 + 0x183C, expected + 0x183C, 0x60) == 0 &&
                std::memcmp(lbl_80427820 + 0x18A0, expected + 0x18A0, 16) == 0 &&
                std::memcmp(lbl_80427820 + 0x18B4, expected + 0x18B4, 16) == 0 &&
                std::memcmp(lbl_80427820 + 0x18C8, expected + 0x18C8, 8) == 0 &&
                std::memcmp(lbl_80427820 + 0x18D4, expected + 0x18D4, 8) == 0 &&
                std::memcmp(lbl_80427820 + 0x18E0, expected + 0x18E0, 8) == 0 &&
                std::memcmp(lbl_80427820 + 0x18E8, expected + 0x18E8, 0x1BD0 - 0x18E8) == 0;
    check(same, "every serialized field of the root block comes back unchanged");

    patchSave(0x200, 0x5A);
    lbl_804CBFCC = 0;
    fn_802479A8();
    check(lbl_804CBFCC == -0x100, "a changed byte in the system block fails the CRC (-0x100)");
    std::memcpy(lbl_80427820, expected, sizeof(expected));
    fn_80247D88();
}

static void probeSlots()
{
    setHost32(lbl_80429400, 0x1C, 5);
    lbl_80429400[0x30] = 2;
    s8 slot = 1;
    lbl_804CBFCC = 1;
    fn_80248CCC(&slot);
    check(lbl_804CBFCC == 0 && host32(lbl_80429400, 0x1C) == 6 && lbl_80429400[0x30] == 1,
          "fn_80248CCC writes slot 1 and counts the save");
    size_t size = 0;
    u8* file = readSave(&size);
    if (!file || size != 0x124000) {
        check(false, "FE10_US.dat readable after the slot write");
        return;
    }
    size_t slot1 = 0x4000 + 0x18000;
    check(headerOk(file, slot1, 0x4645313041444154ULL, 0x20060920, 0x18000) && be32(file + slot1 + 0x1C) == 6 &&
          file[slot1 + 0x30] == 1, "slot 1: magic, date, count and CRC big-endian");
    check(headerOk(file, 0, 0x4645313041535953ULL, 0x20061002, 0x4000), "the system block is rewritten with it");
    std::free(file);

    slot = 0;
    lbl_804CBFCC = 1;
    fe10_native_8024A410(&slot);
    file = readSave(&size);
    check(lbl_804CBFCC == 0 && lbl_80429400[0x31] == 1 && lbl_80429400[0x32] == 1 && file &&
          headerOk(file, 0x94000, 0x4645313041444154ULL, 0x20060920, 0x18000),
          "fn_8024A410 (native) writes slot 0 of the region at 0x94000");
    std::free(file);

    Fe10SaveWorkerArgs copy = {1, 3, 0, 0, 0, 0};
    lbl_804CBFCC = 1;
    fn_8024953C(&copy);
    file = readSave(&size);
    size_t slot3 = 0x4000 + 3 * 0x18000;
    check(lbl_804CBFCC == 0 && file && headerOk(file, slot3, 0x4645313041444154ULL, 0x20060920, 0x18000) &&
          be32(file + slot3 + 0x1C) == 7 && file[slot3 + 0x30] == 3,
          "fn_8024953C copies slot 1 to 3: count + 1 big-endian, slot byte, new CRC");
    std::free(file);

    Fe10SaveWorkerArgs load = {3, 0, 0, 0, 0, 0};
    lbl_804CBFCC = 1;
    lbl_80429400[0x30] = 3;
    fn_802488B8(&load);
    check(lbl_804CBFCC == 0 && g_slot_reads == 1, "fn_802488B8 reads slot 3 and passes it on");
    check(g_reader_layout, "the reader has the native MemStream layout (data, cur 8, owned 0x18, vtable 0x20)");
    check(g_reader_copy, "fn_8008A43C copies from the cursor at offset 8 and moves it");
    check(lbl_80427820[0x1BC9] == 3, "the slot number goes back into the root block");

    patchSave((long)(slot3 + 0x100), 0x11);
    lbl_804CBFCC = 0;
    fn_802488B8(&load);
    check(lbl_804CBFCC == -0x100 && g_slot_reads == 1, "a damaged slot fails the CRC and is not passed on");
}

int main(int argc, char** argv)
{
    if (argc != 2) {
        std::fprintf(stderr, "usage: check-save <nand root>\n");
        return 2;
    }
    if (_putenv_s("FE10_NAND_ROOT", argv[1]) != 0)
        return 2;
    std::snprintf(g_save_path, sizeof(g_save_path), "%s/title/00010000/52464545/data/FE10_US.dat", argv[1]);
    std::strcpy(lbl_80372B4C + 0x70, "%s%s");
    lbl_804CBFD0 = (u8*)_aligned_malloc(0x18000, 0x40);
    const size_t window_size = 1 << 20;
    g_window = (u8*)std::calloc(window_size, 1);
    if (!fe10_native_ptr32_set_window(g_window, window_size))
        return 2;

    std::printf("SaveNames layout and lookup\n");
    probeNames();
    std::printf("conversation names\n");
    probeConversations();
    std::printf("file creation\n");
    probeCreate();
    std::printf("system block round trip\n");
    probeSystemBlock();
    std::printf("slots\n");
    probeSlots();
    std::printf("%d checks, %d failures\n", g_checks, g_failures);
    return g_failures ? 1 : 0;
}
