/* fn_80236738: matched in our reconstruction of revision 0 (unit text_801DD72C), absent from the public
 * project. Extracted by tools/public_base/public_base_export.py with the declarations it needs; checked with
 * tools/check_func.py against both revisions. */
void DCInvalidateRange(unsigned long, unsigned int);
extern unsigned char lbl_80420420[512];
#pragma use_lmw_stmw on

int fn_80236738(unsigned char *buffer)
{
    unsigned char *cursor;
    unsigned int i;
    unsigned char *entry;
    unsigned int frame;
    unsigned int pixels, ySize, chromaSize;

    if (*(int *)(lbl_80420420 + 0xa0) == 0 || lbl_80420420[0xa4] != 0)
        goto unavailable;

    cursor = buffer;
    if (*(int *)(lbl_80420420 + 0xb0)) {
        *(unsigned char **)(lbl_80420420 + 0xb4) = cursor;
        cursor += *(unsigned int *)(lbl_80420420 + 0x58);
    } else {
        for (i = 0; i < 10; ++i) {
            *(unsigned char **)(lbl_80420420 + 0x104 + 12 * i) = cursor;
            cursor += (*(unsigned int *)(lbl_80420420 + 0x44) + 31) & ~31u;
        }
    }

    entry = lbl_80420420;
    pixels = *(unsigned int *)(entry + 0x80) * *(unsigned int *)(entry + 0x84);
    ySize = (pixels + 31) & ~31u;
    chromaSize = (pixels / 4 + 31) & ~31u;
    for (frame = 0; frame < 3; ++frame, entry += 16) {
        *(unsigned char **)(entry + 0x17c) = cursor;
        DCInvalidateRange((unsigned long)cursor, ySize);
        cursor += ySize;
        *(unsigned char **)(entry + 0x180) = cursor;
        DCInvalidateRange((unsigned long)cursor, chromaSize);
        cursor += chromaSize;
        *(unsigned char **)(entry + 0x184) = cursor;
        DCInvalidateRange((unsigned long)cursor, chromaSize);
        cursor += chromaSize;
    }

    if (lbl_80420420[0xa7]) {
        for (i = 0; i < 6; ++i) {
            entry = lbl_80420420 + 0x1ac + 12 * i;
            ((unsigned char **)entry)[0] = cursor;
            ((unsigned char **)entry)[1] = cursor;
            *(int *)(entry + 8) = 0;
            cursor += (*(unsigned int *)(lbl_80420420 + 0x48) * 4 + 31) & ~31u;
        }
    }
    *(unsigned char **)(lbl_80420420 + 0x9c) = cursor;
    return 1;
unavailable:
    return 0;
}
