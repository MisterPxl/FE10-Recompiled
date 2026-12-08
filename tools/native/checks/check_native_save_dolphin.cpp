/* Probe of a real console save with the native save code (tools/native/checks/check_native_save_dolphin.py).
 *
 * 1. fn_802479A8 reads the system block of the copied FE10_US.dat (signature, date, CRC), fn_80247D88 writes it
 *    back, and the 0x4000 bytes are compared with the original.
 * 2. fn_802488B8 reads each used slot (signature, CRC) and passes it to fn_8024BED8, which is replaced here by
 *    the first sections of the game's reader: system data (fn_80245F9C), id tables (fn_80242BB0) and game
 *    data (fn_80062DE0), each followed by the DOL's section tag. The same sections are then written by the
 *    game's writers (fn_80245E44, fn_80242920, fn_80062AE8) and the bytes compared with the slot.
 * 3. fn_8024953C copies a used slot to a free one; the copy must keep every byte but count, slot and CRC.
 *
 * The game data tables (persons, jobs, items, skills, named tables) are not loaded: the probe builds records in
 * the pointer window from the names of the slot itself, so that the id tables write back the same names.
 * Usage: check-save-dolphin.exe <nand root> <original FE10_US.dat> <string pool> <report dir>.
 */
#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <malloc.h>

#include "save_name_vector.h"
#include "save_worker_args.h"

typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;

extern "C" {
int fe10_native_ptr32_set_window(void* base, size_t size);
u32 fe10_native_ptr32_encode(const void* pointer);

int fn_802479A8(void);
int fn_80247D88(void);
int fn_802488B8(Fe10SaveWorkerArgs* arg);
int fn_8024953C(Fe10SaveWorkerArgs* arg);
void fn_80245F9C(void* sys, void* stream);
void fn_80245E44(void* sys, void* stream);
int fn_8008A518(void* stream, const char* tag);
void fn_8008A820(void* stream, const char* tag);
int fn_80242BB0(Fe10SaveNameVector* lists, void* stream);
void fn_80242920(void* stream);
void fn_80062DE0(void* state, void* stream);
void fn_80062AE8(void* state, void* stream);

alignas(32) u8 lbl_80427820[0x1BE0];
alignas(32) u8 lbl_80429400[0x1070];
alignas(32) u8 lbl_803CAB38[0xC00];
alignas(8) u8 lbl_804CB558[0x10];
u8* lbl_804CBFD0;
s32 lbl_804CBFCC;
void* lbl_804CBFC8;
int lbl_804CB790;
int lbl_804CB798;
int lbl_804CB7A0;
int lbl_804CB7A8;
const char* lbl_804CAAB0 = "./";
const char* lbl_804CAAB4 = "banner.bin";
const char* lbl_804CAAB8 = "FE10_US.dat";
char lbl_80372B4C[0x134];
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
static u32 host32(const u8* block, u32 offset) { u32 v; std::memcpy(&v, block + offset, 4); return v; }
static void setBe32(u8* p, u32 v) { p[0] = (u8)(v >> 24); p[1] = (u8)(v >> 16); p[2] = (u8)(v >> 8); p[3] = (u8)v; }
static void setBe16(u8* p, u16 v) { p[0] = (u8)(v >> 8); p[1] = (u8)v; }
static u8*& cursor(void* stream) { return *(u8**)((u8*)stream + sizeof(void*)); }

/* Native MemStream layout: data 0, cur 8, size 0x10, sizeHi 0x14, owned 0x18, vtable 0x20. */
struct Stream {
    void* data;
    u8* cur;
    u32 size;
    u32 sizeHi;
    u8 own;
    void* vt;
};

static u8* g_window;
static size_t g_window_used = 0x100;

static u8* windowAlloc(size_t size)
{
    g_window_used = (g_window_used + 7) & ~(size_t)7;
    u8* at = g_window + g_window_used;
    g_window_used += size;
    return at;
}

static char* windowString(const char* prefix, const char* s)
{
    size_t a = std::strlen(prefix), b = std::strlen(s);
    char* at = (char*)windowAlloc(a + b + 1);
    std::memcpy(at, prefix, a);
    std::memcpy(at + a, s, b + 1);
    return at;
}

/* Records built from the names of the slot being read (see the header). */
static Fe10SaveNameVector* g_lists;
static u8* g_records[4];
static u8* g_tables[4];
static u8* g_empty_table;
static const int kRecordSize[4] = {0xFC, 0x120, 0x50, 0x40};
static const char* const kRecordPrefix[4] = {"PID_", "J_", "I_", "S_"};
static const int kTableOffset[4] = {0, 0xF, 0x1E, 0x2E};
static const int kTableSkip[4] = {4, 4, 4, 6};

static void buildRecords(Fe10SaveNameVector* lists)
{
    for (int k = 0; k < 4; k++) {
        u32 n = lists[k].size;
        g_records[k] = windowAlloc((n ? n : 1) * kRecordSize[k]);
        for (u32 i = 0; i < n; i++) {
            u8* r = g_records[k] + i * kRecordSize[k];
            setBe32(r, fe10_native_ptr32_encode(windowString(kRecordPrefix[k], lists[k].data[i])));
            if (k == 0)
                setBe16(r + 0x1c, (u16)(i + 1));
        }
    }
    lbl_804CB790 = (int)lists[0].size;
    lbl_804CB798 = (int)lists[1].size;
    lbl_804CB7A0 = (int)lists[2].size;
    lbl_804CB7A8 = (int)lists[3].size;
    for (int k = 0; k < 4; k++) {
        u32 n = lists[4 + k].size;
        g_tables[k] = windowAlloc(4 * (n + 1));
        for (u32 i = 0; i < n; i++)
            setBe32(g_tables[k] + 4 * i,
                    fe10_native_ptr32_encode(windowString(kTableSkip[k] == 4 ? "____" : "______", lists[4 + k].data[i])));
        setBe32(g_tables[k] + 4 * n, 0);
    }
}

static char g_name[256];

extern "C" {
/* The rest of the game the save code calls. */
s32 fn_80076D18(const char* s) { s32 h = 0; while (*s) h += (u8)*s++; return h; }
int fn_80291188(const char* a, const char* b) { return std::strcmp(a, b); }
char* fn_802910CC(char* to, const char* from, u32 n) { return std::strncpy(to, from, n); }
void* fn_80079958(u32 size, u32 align) { return _aligned_malloc(size, align); }
void* fn_80079940(u32 size, u32 align) { return _aligned_malloc(size, align); }
void fn_80079978(void* p) { _aligned_free(p); }
void fn_80078E24(void* p) { _aligned_free(p); }
void* fn_80079150(u32 size) { return std::malloc(size ? size : 1); }
void fn_80079210(void* p) { std::free(p); }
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
void* fn_8024BCA0(void) { return lbl_80429400; }
void* fn_80076F54(const char*) { return g_empty_table; }
s64 OSGetTime(void) { return 0x0123456789ABCDEFLL; }
int fn_802465E0(void*) { lbl_804CBFCC = 0; return 0; }
int fn_80246ADC(void) { return 0; }
int fn_8024BD18(void*) { return 0; }

void* fn_8010B1B4(int i) { return g_records[0] + (i - 1) * kRecordSize[0]; }
void* fn_8010B1DC(int i) { return g_records[1] + (i - 1) * kRecordSize[1]; }
void* fn_8010B204(int i) { return g_records[2] + (i - 1) * kRecordSize[2]; }
void* fn_8010B22C(int i) { return g_records[3] + i * kRecordSize[3]; }
void* fn_80077064(const char* name)
{
    for (int k = 0; k < 4; k++)
        if (name == lbl_80372B4C + kTableOffset[k])
            return g_tables[k];
    return g_empty_table;
}
const char* fn_80244470(void* lists, s32 i)
{
    Fe10SaveNameVector* v = (Fe10SaveNameVector*)lists;
    std::snprintf(g_name, sizeof(g_name), "%s%s", lbl_80372B4C + 0x50, v[0].data[i - 1]);
    return g_name;
}
void* fn_8010B1D8(const char* name)
{
    for (int i = 0; i < lbl_804CB790; i++) {
        u8* r = g_records[0] + i * kRecordSize[0];
        char full[256];
        std::snprintf(full, sizeof(full), "%s%s", lbl_80372B4C + 0x50, g_lists[0].data[i]);
        if (std::strcmp(full, name) == 0)
            return r;
    }
    return 0;
}

/* The cursor records of the game data keep their unit number here. */
struct CursorRef { u32 unit; u8 b4, b5; s8 x, y; };
unsigned char fe10_native_cursor_unit_id(const CursorRef* record) { return (u8)record->unit; }
void fe10_native_cursor_restore_unit(CursorRef* record, unsigned char id) { record->unit = id; }
}

static u8* g_original;
static size_t g_original_size;
static const char* g_report;
static char g_save_path[1024];

static u8* readFile(const char* path, size_t* size)
{
    FILE* f = std::fopen(path, "rb");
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

static size_t compare(const u8* a, const u8* b, size_t n, const char* what)
{
    size_t diff = 0, first = n;
    for (size_t i = 0; i < n; i++)
        if (a[i] != b[i]) {
            if (first == n)
                first = i;
            diff++;
        }
    if (diff)
        std::printf("    %s: %zu bytes differ, first at 0x%zX (%02X written, %02X original)\n", what, diff, first,
                    a[first], b[first]);
    return diff;
}

static void probeSystemBlock()
{
    lbl_804CBFCC = 1;
    fn_802479A8();
    check(lbl_804CBFCC == 0, "fn_802479A8 reads the console system block (FE10ASYS, date, CRC)");
    std::printf("    root: version %u, slot byte %u\n", be32(g_original + 0xC), lbl_80427820[0x1BC9]);
    lbl_804CBFCC = 1;
    fn_80247D88();
    check(lbl_804CBFCC == 0, "fn_80247D88 writes the system block back");
    size_t size = 0;
    u8* file = readFile(g_save_path, &size);
    check(file && size == g_original_size, "FE10_US.dat keeps its size");
    if (!file || size != g_original_size)
        return;
    check(compare(file, g_original, 0x4000, "system block") == 0,
          "the rewritten system block is byte for byte the console one (0x4000 bytes)");
    check(compare(file + 0x4000, g_original + 0x4000, size - 0x4000, "slots") == 0, "the slots are untouched");
    std::free(file);
}

struct SlotResult {
    bool called;
    bool tags[3];
    size_t read_end;
    size_t write_end;
    size_t diff;
    u32 v40;
    u32 options[2];
    u32 counts[8];
    char first[4][32];
};
static SlotResult g_slot;

extern "C" int fn_8024BED8(void* r)
{
    SlotResult& out = g_slot;
    std::memset(&out, 0, sizeof(out));
    out.called = true;
    u8* data = (u8*)((Stream*)r)->data;
    fn_80245F9C(lbl_80429400, r);
    out.v40 = host32(lbl_80429400, 0x40);
    out.options[0] = host32(lbl_80429400, 0x44);
    out.options[1] = host32(lbl_80429400, 0x48);
    Fe10SaveNameVector* lists = (Fe10SaveNameVector*)std::calloc(16, sizeof(Fe10SaveNameVector));
    g_lists = lists;
    lbl_804CBFC8 = lists;
    out.tags[0] = fn_8008A518(r, lbl_80372B4C + 0xBF) != 0;
    fn_80242BB0(lists, r);
    for (int k = 0; k < 8; k++)
        out.counts[k] = lists[k].size;
    for (int k = 0; k < 4; k++)
        if (lists[k].size)
            std::snprintf(out.first[k], sizeof(out.first[k]), "%s", lists[k].data[0]);
    buildRecords(lists);
    out.tags[1] = fn_8008A518(r, lbl_80372B4C + 0xC4) != 0;
    fn_80062DE0(lbl_803CAB38, r);
    out.read_end = (size_t)(cursor(r) - data);
    out.tags[2] = fn_8008A518(r, lbl_80372B4C + 0xC9) != 0;

    /* The writer stores x934/y938 where the reader loaded the two bytes at 0x9A/0x9B. */
    float x = lbl_803CAB38[0x9A], y = lbl_803CAB38[0x9B];
    std::memcpy(lbl_803CAB38 + 0x934, &x, 4);
    std::memcpy(lbl_803CAB38 + 0x938, &y, 4);
    u8* written = (u8*)_aligned_malloc(0x18000, 0x40);
    std::memset(written, 0xFF, 0x18000);
    Stream w = {written, written, 0x18000, 0, 0, lbl_80380928};
    fn_80245E44(lbl_80429400, &w);
    fn_8008A820(&w, lbl_80372B4C + 0xBF);
    fn_80242920(&w);
    fn_8008A820(&w, lbl_80372B4C + 0xC4);
    fn_80062AE8(lbl_803CAB38, &w);
    out.write_end = (size_t)(w.cur - written);
    size_t n = out.read_end < out.write_end ? out.read_end : out.write_end;
    out.diff = compare(written, data, n, "slot sections");
    _aligned_free(written);
    lbl_804CBFC8 = 0;
    return 1;
}

static void probeSlot(int k)
{
    size_t at = 0x4000 + (size_t)k * 0x18000;
    std::printf("slot %d at 0x%zX: count %u, slot byte %u\n", k, at, be32(g_original + at + 0x1C),
                g_original[at + 0x30]);
    lbl_80429400[0x30] = (u8)k;
    Fe10SaveWorkerArgs load = {(s8)k, 0, 0, 0, 0, 0};
    lbl_804CBFCC = 1;
    fn_802488B8(&load);
    check(lbl_804CBFCC == 0 && g_slot.called, "fn_802488B8 reads the console slot (FE10ADAT, date, CRC)");
    if (!g_slot.called)
        return;
    std::printf("    word 0x40 = 0x%08X, options = 0x%08X 0x%08X\n", g_slot.v40, g_slot.options[0], g_slot.options[1]);
    check(g_slot.v40 == be32(g_original + at + 0x3C) && g_slot.options[0] == be32(g_original + at + 0x40) &&
          g_slot.options[1] == be32(g_original + at + 0x44),
          "the word 0x40 and the option words load as the console numbers");
    std::printf("    id tables: %u persons (%s), %u jobs (%s), %u items (%s), %u skills (%s), tables %u %u %u %u\n",
                g_slot.counts[0], g_slot.first[0], g_slot.counts[1], g_slot.first[1], g_slot.counts[2],
                g_slot.first[2], g_slot.counts[3], g_slot.first[3], g_slot.counts[4], g_slot.counts[5],
                g_slot.counts[6], g_slot.counts[7]);
    check(g_slot.tags[0] && g_slot.tags[1] && g_slot.tags[2],
          "the section tags of the DOL are found before and after the id tables and the game data");
    std::printf("    sections read: 0x%zX bytes, written: 0x%zX bytes\n", g_slot.read_end, g_slot.write_end);
    check(g_slot.read_end == g_slot.write_end && g_slot.diff == 0,
          "system data, id tables and game data are written back byte for byte");
}

static void probeCopy(int from, int to)
{
    Fe10SaveWorkerArgs copy = {(s8)from, (s8)to, 0, 0, 0, 0};
    lbl_804CBFCC = 1;
    fn_8024953C(&copy);
    size_t size = 0;
    u8* file = readFile(g_save_path, &size);
    if (!file || size != g_original_size) {
        check(false, "FE10_US.dat readable after the copy");
        return;
    }
    const u8* a = g_original + 0x4000 + (size_t)from * 0x18000;
    const u8* b = file + 0x4000 + (size_t)to * 0x18000;
    size_t diff = 0;
    for (size_t i = 0; i < 0x18000; i++)
        if (a[i] != b[i] && !(i >= 0x18 && i < 0x20) && i != 0x30)
            diff++;
    check(lbl_804CBFCC == 0 && diff == 0 && be32(b + 0x1C) == be32(a + 0x1C) + 1 && b[0x30] == (u8)to,
          "fn_8024953C copies a console slot: same bytes but count + 1, slot byte and CRC");
    std::free(file);
}

int main(int argc, char** argv)
{
    std::setvbuf(stdout, 0, _IONBF, 0);
    if (argc != 5) {
        std::fprintf(stderr, "usage: check-save-dolphin <nand root> <FE10_US.dat> <string pool> <report>\n");
        return 2;
    }
    if (_putenv_s("FE10_NAND_ROOT", argv[1]) != 0)
        return 2;
    std::snprintf(g_save_path, sizeof(g_save_path), "%s/title/00010000/52464545/data/FE10_US.dat", argv[1]);
    g_report = argv[4];
    g_original = readFile(argv[2], &g_original_size);
    size_t pool_size = 0;
    u8* pool = readFile(argv[3], &pool_size);
    if (!g_original || g_original_size != 0x124000 || !pool || pool_size != sizeof(lbl_80372B4C)) {
        std::fprintf(stderr, "bad save or string pool\n");
        return 2;
    }
    std::memcpy(lbl_80372B4C, pool, sizeof(lbl_80372B4C));
    std::printf("tags %.4s %.4s %.4s, person prefix \"%s\", file name format \"%s\"\n", lbl_80372B4C + 0xBF,
                lbl_80372B4C + 0xC4, lbl_80372B4C + 0xC9, lbl_80372B4C + 0x50, lbl_80372B4C + 0x70);
    lbl_804CBFD0 = (u8*)_aligned_malloc(0x18000, 0x40);
    const size_t window_size = 16 << 20;
    g_window = (u8*)std::calloc(window_size, 1);
    if (!fe10_native_ptr32_set_window(g_window, window_size))
        return 2;
    g_empty_table = windowAlloc(8);

    std::printf("system block\n");
    probeSystemBlock();
    int used = -1, free_slot = -1;
    for (int k = 0; k < 6; k++) {
        const u8* at = g_original + 0x4000 + (size_t)k * 0x18000;
        if (std::memcmp(at, "FE10ADAT", 8) == 0) {
            probeSlot(k);
            if (used < 0)
                used = k;
        } else if (free_slot < 0) {
            free_slot = k;
        }
    }
    if (used >= 0 && free_slot >= 0) {
        std::printf("slot copy %d -> %d\n", used, free_slot);
        probeCopy(used, free_slot);
    }
    std::printf("%d checks, %d failures\n", g_checks, g_failures);
    return g_failures ? 1 : 0;
}
