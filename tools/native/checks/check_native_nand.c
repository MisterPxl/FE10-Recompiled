/* Probe of native-port/windows_nand.c: the NAND calls of FE10's saves on a host directory.
 *
 * The program takes the NAND root as its argument (it sets FE10_NAND_ROOT) and replays the game's
 * sequences: the save file created then written through NANDSafeOpen (fn_80246E68), a slot rewritten
 * at its offset (fn_80248154), the file read back (READ_FILE in rS_8023FD30), the banner
 * (fn_802465E0), then the error cases of the SDK. */

#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct NandFileInfo { uint8_t bytes[0x90]; } NandFileInfo;
typedef struct NandCommandBlock { void *user_data; void (*callback)(int32_t, struct NandCommandBlock *); uint8_t rest[0xB0]; } NandCommandBlock;

int32_t fn_80313A38(const char *path, uint8_t perm, uint8_t attr);
int32_t fn_80313B24(const char *path);
int32_t fn_80313C94(NandFileInfo *info, void *buffer, uint32_t length);
int32_t fn_80313CFC(NandFileInfo *info, void *buffer, uint32_t length, void (*callback)(int32_t, NandCommandBlock *),
                    NandCommandBlock *block);
int32_t fn_80313D74(NandFileInfo *info, const void *buffer, uint32_t length);
int32_t fn_80313E54(NandFileInfo *info, int32_t offset, int32_t whence);
void fn_80314474(NandCommandBlock *block, void *data);
void *fn_8031447C(NandCommandBlock *block);
int32_t fn_80314598(const char *path, NandFileInfo *info, uint8_t access);
int32_t fn_80314818(NandFileInfo *info);
int32_t fn_8031490C(const char *path, NandFileInfo *info, uint8_t access, void *buffer, uint32_t length);
int32_t fn_80314C40(NandFileInfo *info);
int32_t fn_80315A5C(const char *path);
int32_t fn_80315C6C(char *path);
void fn_803162AC(void *banner, uint32_t flags, const void *title, const void *subtitle);
int32_t fn_803164E0(uint32_t blocks, uint32_t inodes, uint32_t *answer);

int32_t fn_802F1C8C(int32_t chan);
int32_t fn_802F4224(int32_t chan, void *callback);
int32_t fn_802F4318(int32_t chan, void *mem_size, void *sector_size);
int32_t fn_802F4A64(int32_t chan, void *work_area, void *detach_callback, void *attach_callback);
int32_t fn_802F4C08(int32_t chan);
int32_t fn_802F4E04(int32_t chan, int32_t file_number, void *file_info);
int32_t fn_802F4FE8(void *file_info);
int32_t fn_802F531C(void *file_info, void *buffer, int32_t length, int32_t offset, void *callback);
int32_t fn_802F55B0(int32_t chan, int32_t file_number, void *status);
int32_t fn_802F56CC(int32_t chan, uint64_t *serial_number);

enum { SAVE_SIZE = 0x124000, SYSTEM_SIZE = 0x4000, SLOT_SIZE = 0x18000, BANNER_SIZE = 0xF0A0 };

static int g_checks;
static int g_failures;
static char g_root[512];

static void check(bool condition, const char *what, long long value)
{
    g_checks++;
    if (!condition) g_failures++;
    printf("%s: %s (%lld)\n", condition ? "ok" : "FAIL", what, value);
}

static long long host_size(const char *relative)
{
    char path[1024];
    snprintf(path, sizeof(path), "%s%s", g_root, relative);
    FILE *file = fopen(path, "rb");
    if (!file) return -1;
    fseek(file, 0, SEEK_END);
    long long size = ftell(file);
    fclose(file);
    return size;
}

static bool host_bytes(const char *relative, long offset, const uint8_t *expected, size_t length)
{
    char path[1024];
    snprintf(path, sizeof(path), "%s%s", g_root, relative);
    FILE *file = fopen(path, "rb");
    if (!file) return false;
    uint8_t *actual = malloc(length);
    bool same = fseek(file, offset, SEEK_SET) == 0 && fread(actual, 1, length, file) == length
                && memcmp(actual, expected, length) == 0;
    free(actual);
    fclose(file);
    return same;
}

static int32_t g_async_result = 1;
static void *g_async_data;
static void async_done(int32_t result, NandCommandBlock *block)
{
    g_async_result = result;
    g_async_data = fn_8031447C(block);
}

int main(int argc, char **argv)
{
    if (argc != 2) {
        fprintf(stderr, "probe: usage: check-nand <nand root>\n");
        return 2;
    }
    snprintf(g_root, sizeof(g_root), "%s", argv[1]);
    char setting[600];
    snprintf(setting, sizeof(setting), "FE10_NAND_ROOT=%s", g_root);
    _putenv(setting);

    static const char save[] = "/title/00010000/52464545/data/FE10_US.dat";
    static const char banner_file[] = "/title/00010000/52464545/data/banner.bin";
    char home[64] = {0};
    check(fn_80315C6C(home) == 0 && strcmp(home, "/title/00010000/52464545/data") == 0, "NANDGetHomeDir", 0);
    check(fn_80315A5C(home) == 0, "NANDChangeDir to the home directory", 0);
    uint32_t answer = 7;
    check(fn_803164E0(0x4D, 2, &answer) == 0 && answer == 0, "NANDCheck(0x4D, 2) answers 0", answer);

    NandFileInfo info;
    int32_t result = fn_80314598("./FE10_US.dat", &info, 1);
    check(result == -12, "NANDOpen of a missing file: NOEXISTS", result);
    result = fn_8031490C("./FE10_US.dat", &info, 2, malloc(0x2000), 0x2000);
    check(result == -12, "NANDSafeOpen for writing of a missing file: NOEXISTS", result);
    result = fn_80313B24("./FE10_US.dat");
    check(result == -12, "NANDDelete of a missing file: NOEXISTS", result);

    /* fn_80246E68: delete, create, safe-open, write the whole file, safe-close. */
    result = fn_80313A38("./FE10_US.dat", 0x3C, 0);
    check(result == 0, "NANDCreate", result);
    check(host_size(save) == 0, "the file exists under the root, empty", host_size(save));
    result = fn_80313A38("./FE10_US.dat", 0x3C, 0);
    check(result == -6, "NANDCreate again: EXISTS", result);
    uint8_t *data = malloc(SAVE_SIZE);
    for (uint32_t index = 0; index < SAVE_SIZE; index++) data[index] = (uint8_t)(index * 7 + 3);
    void *work = malloc(0x2000);
    result = fn_8031490C("./FE10_US.dat", &info, 2, work, 0x2000);
    check(result == 0, "NANDSafeOpen for writing", result);
    result = fn_80313D74(&info, data, SAVE_SIZE);
    check(result == SAVE_SIZE, "NANDWrite of 0x124000 bytes", result);
    check(host_size(save) == 0, "the original stays empty before NANDSafeClose", host_size(save));
    result = fn_80314818(&info);
    check(result == -8, "NANDClose of a safe-open file: INVALID", result);
    result = fn_80314C40(&info);
    check(result == 0, "NANDSafeClose", result);
    check(host_size(save) == SAVE_SIZE && host_bytes(save, 0, data, SAVE_SIZE), "the file holds the bytes written",
          host_size(save));
    check(host_size("/tmp/sys/00000000/FE10_US.dat") == -1, "the temporary copy is gone", 0);
    result = fn_80314C40(&info);
    check(result == -8, "NANDSafeClose again: INVALID", result);

    /* fn_80248154: the system block at 0, slot 2 at 0x4000 + 2 * 0x18000. */
    uint8_t *slot = malloc(SLOT_SIZE);
    memset(slot, 0xA5, SLOT_SIZE);
    uint8_t system[SYSTEM_SIZE];
    memset(system, 0x5A, sizeof(system));
    int32_t position = SYSTEM_SIZE + 2 * SLOT_SIZE;
    result = fn_8031490C("./FE10_US.dat", &info, 2, work, 0x2000);
    check(result == 0, "NANDSafeOpen of the existing file", result);
    result = fn_80313E54(&info, 0, 0);
    check(result == 0, "NANDSeek to 0", result);
    result = fn_80313D74(&info, system, SYSTEM_SIZE);
    check(result == SYSTEM_SIZE, "NANDWrite of the system block", result);
    result = fn_80313E54(&info, position, 0);
    check(result == position, "NANDSeek to slot 2", result);
    result = fn_80313D74(&info, slot, SLOT_SIZE);
    check(result == SLOT_SIZE, "NANDWrite of the slot", result);
    result = fn_80314C40(&info);
    check(result == 0, "NANDSafeClose after the slot", result);
    memcpy(data, system, SYSTEM_SIZE);
    memcpy(data + position, slot, SLOT_SIZE);
    check(host_size(save) == SAVE_SIZE && host_bytes(save, 0, data, SAVE_SIZE),
          "the file keeps its other slots and holds the new blocks", host_size(save));

    /* READ_FILE: open for reading, seek, read, close. */
    result = fn_80314598("./FE10_US.dat", &info, 1);
    check(result == 0, "NANDOpen for reading", result);
    result = fn_80313E54(&info, position, 0);
    check(result == position, "NANDSeek to slot 2 for reading", result);
    uint8_t *back = malloc(SLOT_SIZE);
    result = fn_80313C94(&info, back, SLOT_SIZE);
    check(result == SLOT_SIZE && memcmp(back, slot, SLOT_SIZE) == 0, "NANDRead gives the slot back", result);
    result = fn_80313D74(&info, back, 16);
    check(result == -1, "NANDWrite on a read-only file: ACCESS", result);
    result = fn_80313E54(&info, SAVE_SIZE + 1, 0);
    check(result == -8, "NANDSeek past the end: INVALID", result);
    result = fn_80313E54(&info, -16, 2);
    check(result == SAVE_SIZE - 16, "NANDSeek from the end", result);
    result = fn_80313C94(&info, back, 64);
    check(result == 16, "NANDRead at the end gives the bytes left", result);
    result = fn_80313E54(&info, 0, 0);
    NandCommandBlock block = {0};
    fn_80314474(&block, &block);
    result = fn_80313CFC(&info, back, 32, async_done, &block);
    check(result == 0 && g_async_result == 32 && g_async_data == &block,
          "NANDReadAsync calls back with the count and the user data", g_async_result);
    result = fn_80314818(&info);
    check(result == 0, "NANDClose", result);
    result = fn_80314818(&info);
    check(result == -8, "NANDClose again: INVALID", result);

    /* A safe open for writing that is never closed leaves the original as it was. */
    result = fn_8031490C("./FE10_US.dat", &info, 2, work, 0x2000);
    check(result == 0, "NANDSafeOpen without closing", result);
    memset(slot, 0x11, SLOT_SIZE);
    fn_80313D74(&info, slot, SLOT_SIZE);
    check(host_bytes(save, 0, data, SAVE_SIZE), "the original is unchanged while the copy is written", 0);
    fn_80314C40(&info);

    /* fn_802465E0: the banner, built by NANDInitBanner, then delete, create, write. */
    uint8_t *banner = malloc(BANNER_SIZE);
    memset(banner, 0xFF, BANNER_SIZE);
    static const uint8_t title[] = {0, 'F', 0, 'E', 0, '1', 0, '0', 0, 0};
    static const uint8_t empty[] = {0, 0};
    fn_803162AC(banner, 0, title, empty);
    static const uint8_t head[] = {'W', 'I', 'B', 'N', 0, 0, 0, 0, 0, 0};
    static const uint8_t subtitle[] = {0, ' ', 0, 0};
    bool zero = true;
    for (int index = 0x28; index < 0x60; index++) zero = zero && banner[index] == 0;
    for (int index = 0xA0; index < BANNER_SIZE; index++) zero = zero && banner[index] == 0;
    check(memcmp(banner, head, sizeof(head)) == 0 && memcmp(banner + 0x20, title, sizeof(title)) == 0
          && memcmp(banner + 0x60, subtitle, sizeof(subtitle)) == 0 && zero,
          "NANDInitBanner: WIBN, the title as given, \" \" for an empty subtitle, zeros elsewhere", 0);
    result = fn_80313B24("./banner.bin");
    check(result == -12, "NANDDelete of the missing banner: NOEXISTS (accepted by fn_802465E0)", result);
    result = fn_80313A38("./banner.bin", 0x30, 0);
    check(result == 0, "NANDCreate of the banner", result);
    result = fn_8031490C("./banner.bin", &info, 2, work, 0x2000);
    result = result == 0 ? fn_80313D74(&info, banner, BANNER_SIZE) : result;
    check(result == BANNER_SIZE, "NANDWrite of the banner", result);
    result = fn_80314C40(&info);
    check(result == 0 && host_bytes(banner_file, 0, banner, BANNER_SIZE), "banner.bin holds the banner", result);

    /* Paths. */
    result = fn_80315A5C("/shared2");
    check(result == -1, "NANDChangeDir to /shared2: ACCESS", result);
    result = fn_80315A5C("/title/00010000/52464545/nothing");
    check(result == -12, "NANDChangeDir to a missing directory: NOEXISTS", result);
    result = fn_80315A5C("./FE10_US.dat");
    check(result == -8, "NANDChangeDir to a file: INVALID", result);
    result = fn_80313A38("./name_too_long.dat", 0x30, 0);
    check(result == -8, "NANDCreate of a 17-character name: INVALID", result);
    result = fn_80313A38("/title/00010000/52464545/data/aaaaaaaaaaaa/bbbbbbbbbbbb/cccccccc", 0x30, 0);
    check(result == -8, "NANDCreate of a 64-character path: INVALID", result);
    result = fn_80313A38("./missing/file", 0x30, 0);
    check(result == -12, "NANDCreate in a missing directory: NOEXISTS", result);
    result = fn_80315A5C("..");
    check(result == 0, "NANDChangeDir(\"..\")", result);
    result = fn_80314598("data/./../data/FE10_US.dat", &info, 1);
    check(result == 0, "NANDOpen through \".\" and \"..\" from the parent directory", result);
    fn_80314818(&info);
    result = fn_80313B24("data/banner.bin");
    check(result == 0 && host_size(banner_file) == -1, "NANDDelete of the banner", result);

    /* windows_card.c: an empty slot A for the Path of Radiance import and the random seed. */
    static int g_callbacks;
    int32_t size = 77;
    uint64_t serial = 0;
    uint8_t scratch[0x200];
    int32_t card[] = {
        fn_802F4318(0, &size, &size), fn_802F4A64(0, scratch, &g_callbacks, &g_callbacks),
        fn_802F4224(0, &g_callbacks), fn_802F4E04(0, 0, scratch), fn_802F55B0(0, 0, scratch),
        fn_802F531C(scratch, scratch, 0x2000, 0, &g_callbacks), fn_802F4FE8(scratch), fn_802F4C08(0),
        fn_802F1C8C(0), fn_802F56CC(0, &serial),
    };
    bool no_card = true;
    for (size_t index = 0; index < sizeof(card) / sizeof(card[0]); index++) no_card = no_card && card[index] == -3;
    check(no_card && size == 77 && serial == 0,
          "CARD: the ten calls answer NOCARD and leave their outputs alone", card[0]);

    printf("%d checks, %d failures\n", g_checks, g_failures);
    return g_failures ? 1 : 0;
}
