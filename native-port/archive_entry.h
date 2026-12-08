#ifndef FE10_NATIVE_ARCHIVE_ENTRY_H
#define FE10_NATIVE_ARCHIVE_ENTRY_H

/* The game opens its archives with Aurora's DVD, so the file record has the native DVDFileInfo layout
   (display.c checks it): pointers are eight bytes, the user pointer is the command block's userData. */
typedef struct FE10ArchiveFile {
    unsigned char command[0x40];
    void *user;
    __UINT32_TYPE__ start;
    __UINT32_TYPE__ length;
    void *callback;
    void *handle;
} FE10ArchiveFile;

/* In-memory entry shared by the archive manager and its C and C++ callbacks. */
typedef struct FE {
    void *vt;
    int a4;
    int a8;
    char name[0x3f];
    signed char a4b;
    __UINT32_TYPE__ hash;
    volatile __UINT32_TYPE__ flags;
    __UINT16_TYPE__ rc;
    signed char a56;
    unsigned char p57;
    __UINT32_TYPE__ a58;
    struct FE *parent;
    __UINT32_TYPE__ data;
    __UINT32_TYPE__ size;
    __UINT32_TYPE__ pos;
    __attribute__((aligned(8))) unsigned char task[sizeof(FE10ArchiveFile)];
    struct FE *a98;
} FE;

#endif
