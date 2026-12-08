/* fn_800C358C: matched in our reconstruction of revision 0 (unit text_800A3D48), absent from the public
 * project. Extracted by tools/public_base/public_base_export.py with the declarations it needs; checked with
 * tools/check_func.py against both revisions. */
extern void fn_80076D48(void *, void *);
extern unsigned int lbl_804CB6B8;
extern unsigned short lbl_804CB6A4, lbl_804CB6A6;

void fn_800C358C(char *data, int swapped) {
    char *entry;
    char *q;
    int i, j;
    char c, b, a;
    unsigned short size;
    unsigned short off;
    if (swapped) {
        for (i = 0; ; i += 4) {
            void **e = *(void ***)(*(char **)(data + 0x28) + i);
            if (!e) break;
            if (*e) fn_80076D48(*e, e);
        }
        return;
    }
    if (*(int *)(data + 0x24)) *(int *)(data + 0x24) += (int)data;
    if (*(int *)(data + 0x28)) *(int *)(data + 0x28) += (int)data;
    off = lbl_804CB6A6;
    size = *(unsigned short *)(data + 0x22);
    *(unsigned short *)(data + 0x20) = off;
    lbl_804CB6A6 = lbl_804CB6A6 + size;
    if (lbl_804CB6A6 > lbl_804CB6A4) {
        lbl_804CB6B8 = 8;
        return;
    }
    for (i = 0; ; i += 4) {
        char *slot = *(char **)(data + 0x28) + i;
        if (*(int *)slot == 0) break;
        c = slot[2]; b = slot[1]; a = slot[0];
        slot[0] = slot[3]; slot[1] = c; slot[2] = b; slot[3] = a;
        *(int *)(*(char **)(data + 0x28) + i) += (int)data;
        entry = *(char **)(*(char **)(data + 0x28) + i);
        c = entry[2]; b = entry[1]; a = entry[0];
        entry[0] = entry[3]; entry[1] = c; entry[2] = b; entry[3] = a;
        c = entry[6]; b = entry[5]; a = entry[4];
        entry[4] = entry[7]; entry[5] = c; entry[6] = b; entry[7] = a;
        a = entry[0x12]; entry[0x12] = entry[0x13]; entry[0x13] = a;
        a = entry[0x10]; entry[0x10] = entry[0x11]; entry[0x11] = a;
        if (entry[0xc]) {
            q = entry + 0x14;
            for (j = 0; j < entry[0xe]; j++, q += 2) {
                a = q[0];
                q[0] = q[1];
                q[1] = a;
            }
        }
        *(char **)(entry + 8) = data;
        if (*(int *)entry) {
            fn_80076D48(*(void **)entry = (void *)(*(int *)entry + (int)data), entry);
        }
        if (*(int *)(entry + 4)) *(int *)(entry + 4) += (int)data;
    }
}
