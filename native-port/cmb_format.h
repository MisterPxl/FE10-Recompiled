#ifndef FE10_NATIVE_CMB_FORMAT_H
#define FE10_NATIVE_CMB_FORMAT_H

#include "pointer_slots.h"

typedef unsigned char CmbFile;
typedef unsigned char CmbCmd;
typedef struct Fe10CmbNativeCommand {
    const char *name;
    void *function;
    unsigned int arguments;
} Fe10CmbNativeCommand;

enum {
    FE10_CMB_NEXT = 0x1c,
    FE10_CMB_GLOBAL_BASE = 0x20,
    FE10_CMB_GLOBAL_COUNT = 0x22,
    FE10_CMB_STRINGS = 0x24,
    FE10_CMB_COMMANDS = 0x28,
    FE10_CMB_HEADER_SIZE = 0x2c,
    FE10_CMB_NAME = 0,
    FE10_CMB_CODE = 4,
    FE10_CMB_FILE = 8,
    FE10_CMB_KIND = 0xc,
    FE10_CMB_ARGUMENT_COUNT = 0xd,
    FE10_CMB_EVENT_WORD_COUNT = 0xe,
    FE10_CMB_INDEX = 0x10,
    FE10_CMB_LOCAL_COUNT = 0x12,
    FE10_CMB_COMMAND_SIZE = 0x14
};

static inline unsigned short fe10_cmb_host16(const unsigned char *field)
{
    unsigned short value;
    __builtin_memcpy(&value, field, sizeof value);
    return value;
}

static inline void fe10_cmb_store16(unsigned char *field, unsigned short value)
{
    __builtin_memcpy(field, &value, sizeof value);
}

static inline CmbFile *fe10_cmb_next(const CmbFile *file)
{
    return (CmbFile *)fe10_native_ptr32_load(file + FE10_CMB_NEXT);
}

static inline void fe10_cmb_set_next(CmbFile *file, CmbFile *next)
{
    fe10_native_ptr32_store(file + FE10_CMB_NEXT, next);
}

static inline CmbFile *fe10_cmb_owner(const CmbCmd *command)
{
    return (CmbFile *)fe10_native_ptr32_load(command + FE10_CMB_FILE);
}

static inline CmbCmd *fe10_cmb_command_at(const CmbFile *file, unsigned int index)
{
    const unsigned char *table = (const unsigned char *)fe10_native_ptr32_load(file + FE10_CMB_COMMANDS);
    return table ? (CmbCmd *)fe10_native_ptr32_load(table + index * 4) : 0;
}

static inline char *fe10_cmb_name(const CmbCmd *command)
{
    return (char *)fe10_native_ptr32_load(command + FE10_CMB_NAME);
}

static inline unsigned char *fe10_cmb_code(const CmbCmd *command)
{
    return (unsigned char *)fe10_native_ptr32_load(command + FE10_CMB_CODE);
}

static inline char *fe10_cmb_strings(const CmbCmd *command)
{
    const CmbFile *file = fe10_cmb_owner(command);
    return (char *)fe10_native_ptr32_load(file + FE10_CMB_STRINGS);
}

static inline const Fe10CmbNativeCommand *fe10_cmb_native_command(const void *candidate,
        const Fe10CmbNativeCommand *base, unsigned int count)
{
    __UINTPTR_TYPE__ distance = (__UINTPTR_TYPE__)candidate - (__UINTPTR_TYPE__)base;
    if (!candidate || !base || distance / sizeof(*base) >= count || distance % sizeof(*base) != 0)
        return 0;
    return (const Fe10CmbNativeCommand *)candidate;
}

#endif
