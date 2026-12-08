/* Host implementation of the CMB relocator exported by fn_800C358C.c. */
#include "cmb_format.h"

extern unsigned int fn_8023FB24(const void *);

static unsigned short read_le16(const unsigned char *field)
{
    return field[0] | ((unsigned short)field[1] << 8);
}

static unsigned int read_le32(const unsigned char *field)
{
    return field[0] | ((unsigned int)field[1] << 8)
         | ((unsigned int)field[2] << 16) | ((unsigned int)field[3] << 24);
}

static int file_has_field(unsigned int size, unsigned int offset, unsigned int width)
{
    return offset >= FE10_CMB_HEADER_SIZE && offset <= size && width <= size - offset;
}

static int validate_commands(const unsigned char *file, unsigned int size,
                             unsigned int table, unsigned int strings)
{
    if (!file_has_field(size, strings, 1) || !file_has_field(size, table, 4) || strings > table)
        return 0;
    unsigned int last = table;
    while (file_has_field(size, last, 4) && read_le32(file + last)) {
        if ((last - table) / 4 >= 0x8000)
            return 0;
        last += 4;
    }
    if (!file_has_field(size, last, 4))
        return 0;
    for (unsigned int slot = table; slot < last; slot += 4) {
        unsigned int offset = read_le32(file + slot);
        if (!file_has_field(size, offset, FE10_CMB_COMMAND_SIZE))
            return 0;
        const unsigned char *cmd = file + offset;
        unsigned int name = read_le32(cmd + FE10_CMB_NAME);
        unsigned int code = read_le32(cmd + FE10_CMB_CODE);
        unsigned int index = (slot - table) / 4;
        if (read_le16(cmd + FE10_CMB_INDEX) != index)
            return 0;
        if (name && (name < strings || name >= table || !__builtin_memchr(file + name, 0, table - name)))
            return 0;
        if (code && !file_has_field(size, code, 1))
            return 0;
        unsigned int length = FE10_CMB_COMMAND_SIZE + 2u * cmd[FE10_CMB_EVENT_WORD_COUNT];
        if (!file_has_field(size, offset, length) || (offset < last + 4 && table < offset + length))
            return 0;
        for (unsigned int earlier = table; earlier < slot; earlier += 4) {
            unsigned int other = read_le32(file + earlier);
            unsigned int other_end = other + FE10_CMB_COMMAND_SIZE
                                     + 2u * file[other + FE10_CMB_EVENT_WORD_COUNT];
            if (other < offset + length && offset < other_end)
                return 0;
        }
    }
    return 1;
}

static void relocate_commands(CmbFile *file, unsigned int table)
{
    for (unsigned char *slot = file + table; ; slot += 4) {
        unsigned int offset = read_le32(slot);
        if (!offset)
            break;
        CmbCmd *cmd = file + offset;
        unsigned int name = read_le32(cmd + FE10_CMB_NAME);
        unsigned int code = read_le32(cmd + FE10_CMB_CODE);
        fe10_native_ptr32_store(slot, cmd);
        fe10_native_ptr32_store(cmd + FE10_CMB_NAME, name ? file + name : 0);
        fe10_native_ptr32_store(cmd + FE10_CMB_CODE, code ? file + code : 0);
        fe10_native_ptr32_store(cmd + FE10_CMB_FILE, file);
    }
}

int fn_800C358C(char *data, int relocated)
{
    CmbFile *file = (CmbFile *)data;
    unsigned int size = file ? fn_8023FB24(data) : 0;
    if (size < FE10_CMB_HEADER_SIZE || __builtin_memcmp(file, "cmb", 3) != 0
        || !__builtin_memchr(file + 4, 0, 0x14)) {
        lbl_804CB6B8 = 8;
        return 0;
    }

    // The disk header and command scalars are little-endian, like the native host.
    unsigned int globals = read_le16(file + FE10_CMB_GLOBAL_COUNT);
    if (lbl_804CB6A6 + globals > lbl_804CB6A4) {
        lbl_804CB6B8 = 8;
        return 0;
    }
    if (!relocated) {
        unsigned int strings = read_le32(file + FE10_CMB_STRINGS);
        unsigned int table = read_le32(file + FE10_CMB_COMMANDS);
        if (!validate_commands(file, size, table, strings)) {
            lbl_804CB6B8 = 8;
            return 0;
        }
        fe10_native_ptr32_store(file + FE10_CMB_STRINGS, file + strings);
        fe10_native_ptr32_store(file + FE10_CMB_COMMANDS, file + table);
        relocate_commands(file, table);
    }

    fe10_cmb_store16(file + FE10_CMB_GLOBAL_BASE, lbl_804CB6A6);
    lbl_804CB6A6 += globals;
    for (unsigned int index = 0; ; ++index) {
        CmbCmd *cmd = fe10_cmb_command_at(file, index);
        if (!cmd)
            break;
        if (fe10_cmb_name(cmd))
            fn_80076D48(fe10_cmb_name(cmd), cmd);
    }
    return 1;
}
