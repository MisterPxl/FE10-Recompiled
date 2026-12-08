/* The Wii's NAND file system for the game's saves, on a host directory.
 *
 * FE10 keeps its saves in its title's data directory: FE10_US.dat (0x124000 bytes: a 0x4000 system block,
 * then the slots of 0x18000 bytes) and banner.bin (0xF0A0 bytes), written by the functions of
 * rS_8023FD30 through the SDK's NAND library (callers in main.dol: docs/porting-notes.md, section 9.10).
 * This file gives those NAND functions under the names the game calls, with the SDK's behaviour
 * (lib/ogws/src/revolution/NAND and the IOS file system underneath):
 *
 * - paths are absolute, or relative to the current directory with "." and ".." (nandConvertPath);
 *   a path holds at most 63 characters and a name at most 12; /shared2 is private;
 * - the home and current directory start at /title/00010000/<title id>/data;
 * - a seek past the end of a file is refused, a write extends it;
 * - NANDSafeOpen for writing copies the file under /tmp/sys/<number>/ and NANDSafeClose renames the
 *   copy over the original, so that an interrupted save keeps the previous file;
 * - the results are the SDK's NAND_RESULT_* codes.
 *
 * The NAND tree is a host directory that reproduces the console's layout, so that the files are those
 * of a Wii (or of an emulator's NAND directory) byte for byte: FE10_NAND_ROOT, otherwise
 * FE10_AURORA_USER_DIR\nand, otherwise .\nand. Asynchronous calls complete before they return. */

#define WIN32_LEAN_AND_MEAN
#include <windows.h>

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>

enum {
    NAND_RESULT_OK = 0,
    NAND_RESULT_ACCESS = -1,
    NAND_RESULT_ALLOC_FAILED = -2,
    NAND_RESULT_BUSY = -3,
    NAND_RESULT_CORRUPT = -4,
    NAND_RESULT_EXISTS = -6,
    NAND_RESULT_INVALID = -8,
    NAND_RESULT_MAXBLOCKS = -9,
    NAND_RESULT_MAXFD = -10,
    NAND_RESULT_NOEXISTS = -12,
    NAND_RESULT_UNKNOWN = -64,
};

enum { NAND_SEEK_BEG = 0, NAND_SEEK_CUR = 1, NAND_SEEK_END = 2 };
enum { NAND_ACCESS_READ = 1, NAND_ACCESS_WRITE = 2, NAND_ACCESS_RW = 3 };
enum { NAND_MAX_PATH = 64, NAND_MAX_NAME = 12, NAND_MAX_FD = 15 };

/* NANDFileInfo marks (NANDOpenClose.c): open, closed, safe-open, safe-closed. */
enum { MARK_OPEN = 1, MARK_CLOSED = 2, MARK_SAFE_OPEN = 3, MARK_SAFE_CLOSED = 4 };

/* NANDFileInfo (revolution/nand.h): all its fields are 32-bit or bytes, so the console layout holds. */
typedef struct Fe10NandFileInfo {
    int32_t fd;
    int32_t original_fd;
    char open_path[NAND_MAX_PATH];
    char temp_path[NAND_MAX_PATH];
    uint8_t access;
    uint8_t stage;
    uint8_t mark;
} Fe10NandFileInfo;

_Static_assert(offsetof(Fe10NandFileInfo, temp_path) == 0x48, "NANDFileInfo.tempPath");
_Static_assert(offsetof(Fe10NandFileInfo, mark) == 0x8A, "NANDFileInfo.mark");

/* NANDCommandBlock starts with the user data and the callback; the rest belongs to the SDK. */
typedef struct Fe10NandCommandBlock Fe10NandCommandBlock;
typedef void (*Fe10NandCallback)(int32_t result, Fe10NandCommandBlock *block);
struct Fe10NandCommandBlock {
    void *user_data;
    Fe10NandCallback callback;
};

/* NANDBanner (revolution/nand.h), kept in the console's byte order since the game writes it as is. */
enum { BANNER_SIZE = 0xF0A0, BANNER_TITLE = 0x20, BANNER_SUBTITLE = 0x60, BANNER_TITLE_MAX = 32 };
static const uint32_t BANNER_MAGIC = 0x5749424Eu; /* "WIBN" */

/* RFEE: Fire Emblem: Radiant Dawn, North America. */
static const char HOME_DIR[] = "/title/00010000/52464545/data";

typedef struct Fe10NandFile {
    HANDLE handle;
    uint8_t access;
} Fe10NandFile;

static SRWLOCK g_lock = SRWLOCK_INIT;
static bool g_ready;
static wchar_t g_root[MAX_PATH];
static char g_current_dir[NAND_MAX_PATH];
static Fe10NandFile g_files[NAND_MAX_FD];
static uint32_t g_unique;

static void lock(void) { AcquireSRWLockExclusive(&g_lock); }
static void unlock(void) { ReleaseSRWLockExclusive(&g_lock); }

static int32_t host_error(DWORD error)
{
    switch (error) {
    case ERROR_FILE_NOT_FOUND:
    case ERROR_PATH_NOT_FOUND:
        return NAND_RESULT_NOEXISTS;
    case ERROR_FILE_EXISTS:
    case ERROR_ALREADY_EXISTS:
        return NAND_RESULT_EXISTS;
    case ERROR_ACCESS_DENIED:
    case ERROR_SHARING_VIOLATION:
    case ERROR_LOCK_VIOLATION:
        return NAND_RESULT_ACCESS;
    case ERROR_DISK_FULL:
    case ERROR_HANDLE_DISK_FULL:
        return NAND_RESULT_MAXBLOCKS;
    case ERROR_NOT_ENOUGH_MEMORY:
    case ERROR_OUTOFMEMORY:
        return NAND_RESULT_ALLOC_FAILED;
    default:
        return NAND_RESULT_UNKNOWN;
    }
}

/* nandConvertPath: "." stays, ".." removes the last name, the other names are appended. */
static bool convert_path(char *absolute, size_t size, const char *dir, const char *relative)
{
    char result[256];
    size_t length = strlen(dir);
    if (length >= sizeof(result)) return false;
    memcpy(result, dir, length + 1);
    while (*relative) {
        const char *slash = strchr(relative, '/');
        size_t head = slash ? (size_t)(slash - relative) : strlen(relative);
        if (head == 1 && relative[0] == '.') {
        } else if (head == 2 && relative[0] == '.' && relative[1] == '.') {
            char *last = strrchr(result, '/');
            if (last == result) result[1] = '\0';
            else if (last) *last = '\0';
        } else if (head) {
            size_t current = strlen(result);
            bool root = current == 1 && result[0] == '/';
            if (current + 1 + head >= sizeof(result)) return false;
            if (!root) result[current++] = '/';
            memcpy(result + current, relative, head);
            result[current + head] = '\0';
        }
        relative += head;
        if (*relative == '/') relative++;
    }
    if (strlen(result) >= size) return false;
    strcpy(absolute, result);
    return true;
}

/* nandGenerateAbsPath, then the limits of the IOS file system. */
static int32_t absolute_path(char absolute[NAND_MAX_PATH], const char *path)
{
    if (!path || !*path) return NAND_RESULT_INVALID;
    if (path[0] == '/') {
        size_t length = strlen(path);
        if (length >= NAND_MAX_PATH) return NAND_RESULT_INVALID;
        memcpy(absolute, path, length + 1);
        if (length > 1 && absolute[length - 1] == '/') absolute[length - 1] = '\0';
    } else if (!convert_path(absolute, NAND_MAX_PATH, g_current_dir, path)) {
        return NAND_RESULT_INVALID;
    }
    const char *name = absolute + 1;
    while (*name) {
        const char *slash = strchr(name, '/');
        size_t length = slash ? (size_t)(slash - name) : strlen(name);
        if (length == 0 || length > NAND_MAX_NAME) return NAND_RESULT_INVALID;
        for (size_t index = 0; index < length; index++) {
            if (strchr("\\:*?\"<>|", name[index]) || (unsigned char)name[index] < 0x20) return NAND_RESULT_INVALID;
        }
        name += length;
        if (*name == '/') name++;
    }
    return NAND_RESULT_OK;
}

static bool is_private(const char *absolute) { return strncmp(absolute, "/shared2", 8) == 0; }

static bool host_path(wchar_t *out, size_t count, const char *absolute)
{
    int written = _snwprintf(out, count, L"%ls%hs", g_root, absolute);
    if (written < 0 || (size_t)written >= count) return false;
    for (wchar_t *character = out + wcslen(g_root); *character; character++) {
        if (*character == L'/') *character = L'\\';
    }
    return true;
}

static DWORD host_attributes(const char *absolute)
{
    wchar_t path[MAX_PATH];
    if (!host_path(path, MAX_PATH, absolute)) return INVALID_FILE_ATTRIBUTES;
    return GetFileAttributesW(path);
}

static bool make_directories(const wchar_t *path)
{
    wchar_t partial[MAX_PATH];
    size_t length = wcslen(path);
    if (length >= MAX_PATH) return false;
    for (size_t index = 0; index <= length; index++) {
        partial[index] = path[index];
        bool end = path[index] == L'\0';
        if ((path[index] == L'\\' || path[index] == L'/' || end) && index > 0 && partial[index - 1] != L':') {
            partial[index] = L'\0';
            if (!CreateDirectoryW(partial, NULL) && GetLastError() != ERROR_ALREADY_EXISTS) return false;
            partial[index] = path[index];
        }
    }
    return true;
}

static void initialize(void)
{
    if (g_ready) return;
    const wchar_t *root = _wgetenv(L"FE10_NAND_ROOT");
    const wchar_t *user = _wgetenv(L"FE10_AURORA_USER_DIR");
    if (root && *root) _snwprintf(g_root, MAX_PATH, L"%ls", root);
    else if (user && *user) _snwprintf(g_root, MAX_PATH, L"%ls\\nand", user);
    else wcscpy(g_root, L"nand");
    g_root[MAX_PATH - 1] = L'\0';
    size_t length = wcslen(g_root);
    while (length > 0 && (g_root[length - 1] == L'\\' || g_root[length - 1] == L'/')) g_root[--length] = L'\0';

    wchar_t home[MAX_PATH];
    if (!host_path(home, MAX_PATH, HOME_DIR) || !make_directories(home)) {
        fprintf(stderr, "fe10 nand: cannot create the home directory under %ls\n", g_root);
    }
    strcpy(g_current_dir, HOME_DIR);
    for (int32_t index = 0; index < NAND_MAX_FD; index++) g_files[index].handle = INVALID_HANDLE_VALUE;
    g_ready = true;
}

static int32_t open_file(const char *absolute, uint8_t access)
{
    if (access < NAND_ACCESS_READ || access > NAND_ACCESS_RW) return NAND_RESULT_INVALID;
    DWORD attributes = host_attributes(absolute);
    if (attributes == INVALID_FILE_ATTRIBUTES) return NAND_RESULT_NOEXISTS;
    if (attributes & FILE_ATTRIBUTE_DIRECTORY) return NAND_RESULT_INVALID;
    int32_t fd = 0;
    while (fd < NAND_MAX_FD && g_files[fd].handle != INVALID_HANDLE_VALUE) fd++;
    if (fd == NAND_MAX_FD) return NAND_RESULT_MAXFD;
    wchar_t path[MAX_PATH];
    if (!host_path(path, MAX_PATH, absolute)) return NAND_RESULT_INVALID;
    DWORD desired = (access & NAND_ACCESS_READ ? GENERIC_READ : 0) | (access & NAND_ACCESS_WRITE ? GENERIC_WRITE : 0);
    HANDLE handle = CreateFileW(path, desired, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, NULL,
                                OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (handle == INVALID_HANDLE_VALUE) return host_error(GetLastError());
    g_files[fd].handle = handle;
    g_files[fd].access = access;
    return fd;
}

static Fe10NandFile *file_of(const Fe10NandFileInfo *info)
{
    if (!info || info->fd < 0 || info->fd >= NAND_MAX_FD) return NULL;
    Fe10NandFile *file = &g_files[info->fd];
    return file->handle == INVALID_HANDLE_VALUE ? NULL : file;
}

static int32_t close_fd(int32_t fd)
{
    if (fd < 0 || fd >= NAND_MAX_FD || g_files[fd].handle == INVALID_HANDLE_VALUE) return NAND_RESULT_INVALID;
    BOOL closed = CloseHandle(g_files[fd].handle);
    g_files[fd].handle = INVALID_HANDLE_VALUE;
    return closed ? NAND_RESULT_OK : host_error(GetLastError());
}

static int32_t read_file(Fe10NandFile *file, void *buffer, uint32_t length)
{
    if (!(file->access & NAND_ACCESS_READ)) return NAND_RESULT_ACCESS;
    DWORD done = 0;
    if (!ReadFile(file->handle, buffer, length, &done, NULL)) return host_error(GetLastError());
    return (int32_t)done;
}

static int32_t write_file(Fe10NandFile *file, const void *buffer, uint32_t length)
{
    if (!(file->access & NAND_ACCESS_WRITE)) return NAND_RESULT_ACCESS;
    DWORD done = 0;
    if (!WriteFile(file->handle, buffer, length, &done, NULL)) return host_error(GetLastError());
    return (int32_t)done;
}

static int32_t delete_tree(const wchar_t *path)
{
    DWORD attributes = GetFileAttributesW(path);
    if (attributes == INVALID_FILE_ATTRIBUTES) return host_error(GetLastError());
    if (!(attributes & FILE_ATTRIBUTE_DIRECTORY)) {
        return DeleteFileW(path) ? NAND_RESULT_OK : host_error(GetLastError());
    }
    wchar_t pattern[MAX_PATH];
    if (_snwprintf(pattern, MAX_PATH, L"%ls\\*", path) < 0) return NAND_RESULT_INVALID;
    WIN32_FIND_DATAW entry;
    HANDLE search = FindFirstFileW(pattern, &entry);
    if (search != INVALID_HANDLE_VALUE) {
        do {
            if (wcscmp(entry.cFileName, L".") == 0 || wcscmp(entry.cFileName, L"..") == 0) continue;
            wchar_t child[MAX_PATH];
            if (_snwprintf(child, MAX_PATH, L"%ls\\%ls", path, entry.cFileName) < 0) continue;
            int32_t result = delete_tree(child);
            if (result != NAND_RESULT_OK) {
                FindClose(search);
                return result;
            }
        } while (FindNextFileW(search, &entry));
        FindClose(search);
    }
    return RemoveDirectoryW(path) ? NAND_RESULT_OK : host_error(GetLastError());
}

/* NANDCreate(path, perm, attr). The permissions and attributes have no host equivalent. */
int32_t fn_80313A38(const char *path, uint8_t perm, uint8_t attr)
{
    (void)perm; (void)attr;
    lock();
    initialize();
    char absolute[NAND_MAX_PATH];
    int32_t result = absolute_path(absolute, path);
    if (result == NAND_RESULT_OK && is_private(absolute)) result = NAND_RESULT_ACCESS;
    if (result == NAND_RESULT_OK) {
        char parent[NAND_MAX_PATH];
        strcpy(parent, absolute);
        char *last = strrchr(parent, '/');
        if (last == parent) parent[1] = '\0';
        else *last = '\0';
        DWORD attributes = host_attributes(parent);
        if (attributes == INVALID_FILE_ATTRIBUTES || !(attributes & FILE_ATTRIBUTE_DIRECTORY)) {
            result = NAND_RESULT_NOEXISTS;
        } else if (host_attributes(absolute) != INVALID_FILE_ATTRIBUTES) {
            result = NAND_RESULT_EXISTS;
        } else {
            wchar_t host[MAX_PATH];
            HANDLE handle = host_path(host, MAX_PATH, absolute)
                ? CreateFileW(host, GENERIC_WRITE, 0, NULL, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, NULL)
                : INVALID_HANDLE_VALUE;
            if (handle == INVALID_HANDLE_VALUE) result = host_error(GetLastError());
            else CloseHandle(handle);
        }
    }
    unlock();
    return result;
}

/* NANDDelete(path): a directory goes with its contents, like on the console. */
int32_t fn_80313B24(const char *path)
{
    lock();
    initialize();
    char absolute[NAND_MAX_PATH];
    int32_t result = absolute_path(absolute, path);
    if (result == NAND_RESULT_OK && is_private(absolute)) result = NAND_RESULT_ACCESS;
    if (result == NAND_RESULT_OK && strcmp(absolute, "/") == 0) result = NAND_RESULT_ACCESS;
    if (result == NAND_RESULT_OK) {
        wchar_t host[MAX_PATH];
        if (!host_path(host, MAX_PATH, absolute)) result = NAND_RESULT_INVALID;
        else if (GetFileAttributesW(host) == INVALID_FILE_ATTRIBUTES) result = NAND_RESULT_NOEXISTS;
        else result = delete_tree(host);
    }
    unlock();
    return result;
}

/* NANDRead(info, buffer, length): the number of bytes read. */
int32_t fn_80313C94(Fe10NandFileInfo *info, void *buffer, uint32_t length)
{
    lock();
    initialize();
    Fe10NandFile *file = file_of(info);
    int32_t result = file ? read_file(file, buffer, length) : NAND_RESULT_INVALID;
    unlock();
    return result;
}

/* NANDReadAsync(info, buffer, length, callback, block): completes before returning. */
int32_t fn_80313CFC(Fe10NandFileInfo *info, void *buffer, uint32_t length, Fe10NandCallback callback,
                    Fe10NandCommandBlock *block)
{
    int32_t result = fn_80313C94(info, buffer, length);
    if (block) block->callback = callback;
    if (callback) callback(result, block);
    return NAND_RESULT_OK;
}

/* NANDWrite(info, buffer, length): the number of bytes written. */
int32_t fn_80313D74(Fe10NandFileInfo *info, const void *buffer, uint32_t length)
{
    lock();
    initialize();
    Fe10NandFile *file = file_of(info);
    int32_t result = file ? write_file(file, buffer, length) : NAND_RESULT_INVALID;
    unlock();
    return result;
}

/* NANDSeek(info, offset, whence): the new position, which may not pass the end of the file. */
int32_t fn_80313E54(Fe10NandFileInfo *info, int32_t offset, int32_t whence)
{
    lock();
    initialize();
    Fe10NandFile *file = file_of(info);
    int32_t result = NAND_RESULT_INVALID;
    LARGE_INTEGER size;
    LARGE_INTEGER current;
    LARGE_INTEGER zero = {0};
    if (file && GetFileSizeEx(file->handle, &size) && SetFilePointerEx(file->handle, zero, &current, FILE_CURRENT)) {
        int64_t base = whence == NAND_SEEK_BEG ? 0 : whence == NAND_SEEK_CUR ? current.QuadPart
                     : whence == NAND_SEEK_END ? size.QuadPart : -1;
        int64_t target = base + offset;
        if (base >= 0 && target >= 0 && target <= size.QuadPart) {
            LARGE_INTEGER position = {.QuadPart = target};
            result = SetFilePointerEx(file->handle, position, NULL, FILE_BEGIN) ? (int32_t)target
                                                                               : host_error(GetLastError());
        }
    }
    unlock();
    return result;
}

/* NANDSetUserData and NANDGetUserData: the first word of the command block. */
void fn_80314474(Fe10NandCommandBlock *block, void *data) { block->user_data = data; }
void *fn_8031447C(Fe10NandCommandBlock *block) { return block->user_data; }

/* NANDOpen(path, info, access). */
int32_t fn_80314598(const char *path, Fe10NandFileInfo *info, uint8_t access)
{
    lock();
    initialize();
    char absolute[NAND_MAX_PATH];
    int32_t result = absolute_path(absolute, path);
    if (result == NAND_RESULT_OK && is_private(absolute)) result = NAND_RESULT_ACCESS;
    if (result == NAND_RESULT_OK) {
        int32_t fd = open_file(absolute, access);
        if (fd >= 0) {
            info->fd = fd;
            info->mark = MARK_OPEN;
        } else {
            result = fd;
        }
    }
    unlock();
    return result;
}

/* NANDClose(info). */
int32_t fn_80314818(Fe10NandFileInfo *info)
{
    lock();
    initialize();
    int32_t result = NAND_RESULT_INVALID;
    if (info->mark == MARK_OPEN) {
        result = close_fd(info->fd);
        if (result == NAND_RESULT_OK) info->mark = MARK_CLOSED;
    }
    unlock();
    return result;
}

static int32_t copy_file(Fe10NandFile *to, Fe10NandFile *from, void *buffer, uint32_t length)
{
    if (!buffer || length == 0) return NAND_RESULT_INVALID;
    for (;;) {
        DWORD done = 0;
        if (!ReadFile(from->handle, buffer, length, &done, NULL)) return host_error(GetLastError());
        if (done == 0) return NAND_RESULT_OK;
        DWORD written = 0;
        if (!WriteFile(to->handle, buffer, done, &written, NULL)) return host_error(GetLastError());
        if (written != done) return NAND_RESULT_MAXBLOCKS;
    }
}

/* NANDSafeOpen(path, info, access, buffer, length): for writing, the game works on a copy of the file
   made with its buffer; the original stays until NANDSafeClose. */
int32_t fn_8031490C(const char *path, Fe10NandFileInfo *info, uint8_t access, void *buffer, uint32_t length)
{
    lock();
    initialize();
    info->access = access;
    info->stage = 0;
    int32_t result = absolute_path(info->open_path, path);
    if (result == NAND_RESULT_OK && is_private(info->open_path)) result = NAND_RESULT_ACCESS;
    if (result == NAND_RESULT_OK && access == NAND_ACCESS_READ) {
        int32_t fd = open_file(info->open_path, NAND_ACCESS_READ);
        if (fd >= 0) {
            info->fd = fd;
            info->original_fd = -1;
            info->stage = 2;
            info->mark = MARK_SAFE_OPEN;
        } else {
            result = fd;
        }
    } else if (result == NAND_RESULT_OK && (access == NAND_ACCESS_WRITE || access == NAND_ACCESS_RW)) {
        int32_t original = open_file(info->open_path, NAND_ACCESS_READ);
        if (original < 0) {
            result = original;
        } else {
            char directory[NAND_MAX_PATH];
            const char *name = strrchr(info->open_path, '/') + 1;
            snprintf(directory, sizeof(directory), "/tmp/sys/%08x", (unsigned)g_unique++);
            snprintf(info->temp_path, sizeof(info->temp_path), "%s/%s", directory, name);
            wchar_t host_directory[MAX_PATH];
            wchar_t host_temp[MAX_PATH];
            bool made_directory = false;
            if (!host_path(host_directory, MAX_PATH, directory) || !host_path(host_temp, MAX_PATH, info->temp_path)) {
                result = NAND_RESULT_INVALID;
            } else if (!make_directories(host_directory)) {
                result = host_error(GetLastError());
            } else {
                made_directory = true;
                HANDLE created = CreateFileW(host_temp, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
                if (created == INVALID_HANDLE_VALUE) result = host_error(GetLastError());
                else CloseHandle(created);
            }
            int32_t fd = result == NAND_RESULT_OK ? open_file(info->temp_path, access) : result;
            if (fd < 0) {
                result = fd;
            } else {
                result = copy_file(&g_files[fd], &g_files[original], buffer, length);
                LARGE_INTEGER zero = {0};
                if (result == NAND_RESULT_OK && !SetFilePointerEx(g_files[fd].handle, zero, NULL, FILE_BEGIN)) {
                    result = host_error(GetLastError());
                }
                if (result == NAND_RESULT_OK) {
                    info->fd = fd;
                    info->stage = 5;
                    info->mark = MARK_SAFE_OPEN;
                } else {
                    close_fd(fd);
                }
            }
            close_fd(original);
            info->original_fd = -1;
            if (result != NAND_RESULT_OK && made_directory) delete_tree(host_directory);
        }
    } else if (result == NAND_RESULT_OK) {
        result = NAND_RESULT_INVALID;
    }
    unlock();
    return result;
}

/* NANDSafeClose(info): the copy replaces the original, then its directory goes. */
int32_t fn_80314C40(Fe10NandFileInfo *info)
{
    lock();
    initialize();
    int32_t result = NAND_RESULT_INVALID;
    if (info->mark == MARK_SAFE_OPEN && info->access == NAND_ACCESS_READ) {
        result = close_fd(info->fd);
        if (result == NAND_RESULT_OK) {
            info->stage = 7;
            info->mark = MARK_SAFE_CLOSED;
        }
    } else if (info->mark == MARK_SAFE_OPEN && (info->access == NAND_ACCESS_WRITE || info->access == NAND_ACCESS_RW)) {
        Fe10NandFile *file = file_of(info);
        if (file && !FlushFileBuffers(file->handle)) result = host_error(GetLastError());
        else result = close_fd(info->fd);
        wchar_t host_temp[MAX_PATH];
        wchar_t host_original[MAX_PATH];
        if (result == NAND_RESULT_OK) {
            info->stage = 7;
            if (!host_path(host_temp, MAX_PATH, info->temp_path) || !host_path(host_original, MAX_PATH, info->open_path)) {
                result = NAND_RESULT_INVALID;
            } else if (!MoveFileExW(host_temp, host_original, MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH)) {
                result = host_error(GetLastError());
            }
        }
        if (result == NAND_RESULT_OK) {
            info->stage = 8;
            *wcsrchr(host_temp, L'\\') = L'\0';
            result = delete_tree(host_temp);
            if (result == NAND_RESULT_OK) {
                info->stage = 9;
                info->mark = MARK_SAFE_CLOSED;
            }
        }
    }
    unlock();
    return result;
}

/* NANDChangeDir(path): the directory must exist. */
int32_t fn_80315A5C(const char *path)
{
    lock();
    initialize();
    char absolute[NAND_MAX_PATH];
    int32_t result = absolute_path(absolute, path);
    if (result == NAND_RESULT_OK && is_private(absolute)) result = NAND_RESULT_ACCESS;
    if (result == NAND_RESULT_OK) {
        DWORD attributes = host_attributes(absolute);
        if (attributes == INVALID_FILE_ATTRIBUTES) result = NAND_RESULT_NOEXISTS;
        else if (!(attributes & FILE_ATTRIBUTE_DIRECTORY)) result = NAND_RESULT_INVALID;
        else strcpy(g_current_dir, absolute);
    }
    unlock();
    return result;
}

/* NANDGetHomeDir(path): path holds NAND_MAX_PATH bytes. */
int32_t fn_80315C6C(char *path)
{
    lock();
    initialize();
    strcpy(path, HOME_DIR);
    unlock();
    return NAND_RESULT_OK;
}

static void store_be32(uint8_t *at, uint32_t value)
{
    at[0] = (uint8_t)(value >> 24);
    at[1] = (uint8_t)(value >> 16);
    at[2] = (uint8_t)(value >> 8);
    at[3] = (uint8_t)value;
}

/* The game's strings are big-endian UTF-16 words, copied byte for byte (wcsncpy, " " when empty). */
static void copy_banner_text(uint8_t *to, const uint8_t *from)
{
    if (from[0] == 0 && from[1] == 0) {
        to[0] = 0;
        to[1] = ' ';
        return;
    }
    for (int32_t index = 0; index < BANNER_TITLE_MAX; index++) {
        to[2 * index] = from[2 * index];
        to[2 * index + 1] = from[2 * index + 1];
        if (from[2 * index] == 0 && from[2 * index + 1] == 0) break;
    }
}

/* NANDInitBanner(banner, flags, title, subtitle). */
void fn_803162AC(void *banner, uint32_t flags, const void *title, const void *subtitle)
{
    uint8_t *bytes = banner;
    memset(bytes, 0, BANNER_SIZE);
    store_be32(bytes, BANNER_MAGIC);
    store_be32(bytes + 4, flags);
    copy_banner_text(bytes + BANNER_TITLE, title);
    copy_banner_text(bytes + BANNER_SUBTITLE, subtitle);
}

/* NANDCheck(blocks, inodes, answer): the host directory is taken to have room. */
int32_t fn_803164E0(uint32_t blocks, uint32_t inodes, uint32_t *answer)
{
    (void)blocks; (void)inodes;
    lock();
    initialize();
    unlock();
    *answer = 0;
    return NAND_RESULT_OK;
}
