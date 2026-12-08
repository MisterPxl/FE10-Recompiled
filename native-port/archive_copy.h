#ifndef FE10_NATIVE_ARCHIVE_COPY_H
#define FE10_NATIVE_ARCHIVE_COPY_H

/* Copy endpoints are archive words. Callback and context are native addresses. */
typedef void (*FE10ArchiveCopyCallback)(__UINT32_TYPE__, __UINT32_TYPE__, __UINT32_TYPE__, void *);

typedef struct {
    __UINT32_TYPE__ destination;
    __UINT32_TYPE__ source;
    __UINT32_TYPE__ size;
    int priority;
    FE10ArchiveCopyCallback callback;
    void *context;
} FE10ArchiveCopyCommand;

/* DVD and decompression completion messages share a queue with the archive loader. */
typedef struct {
    unsigned char kind;
    void *entry;
    __UINT32_TYPE__ payload;
} FE10ArchiveMessage;

#ifdef __cplusplus
extern "C" {
#endif
extern unsigned char fe10_archive_copy_pending[0x40];
extern unsigned char fe10_archive_copy_free[0x40];
#ifdef __cplusplus
}
#endif

#endif
