/* fn_8017EA78: matched in our reconstruction of revision 0 (unit text_80175E1C), absent from the public
 * project. Extracted by tools/public_base/public_base_export.py with the declarations it needs; checked with
 * tools/check_func.py against both revisions. */
void fn_80083DC4(void *, int);
void *fn_80010BB0(void *);
void *fn_80010DA4(void *, int);
void *fn_800893E4(void *, int (*)(void *, void *), void *);
typedef struct { unsigned char r, g, b, a; } ColorBytes;
void *fn_80081050(void *, void *);
extern void fn_80083DC4(void *, int);
void *fn_8017EA60(void *p, int *value);
extern unsigned char lbl_80387C10[40];
#pragma use_lmw_stmw on

void *fn_8017EA78(int id, int primaryPercent, int secondaryPercent, int duration, int delay, void *parent)
{
    int key = id;
    unsigned char *process;
    unsigned char *material;
    ColorBytes secondaryResult, primaryResult;
    ColorBytes secondary, primary;
    int r, g, b;

    process = (unsigned char *)fn_800893E4(lbl_80387C10, (int (*)(void *, void *))fn_8017EA60, &key);
    if (!process) {
        if (primaryPercent == 100 && secondaryPercent == 100) return 0;
        process = (unsigned char *)fn_80081050(lbl_80387C10, parent);
        *(short *)(process + 0x30) = id;
        material = (unsigned char *)fn_80010BB0((void *)id);
        process[0x38] = material[2];
        process[0x39] = material[3];
        process[0x3a] = material[4];
        process[0x3b] = material[5];
        process[0x40] = material[2];
        process[0x41] = material[3];
        process[0x42] = material[4];
        process[0x43] = material[5];
        process[0x3c] = material[2];
        process[0x3d] = material[3];
        process[0x3e] = material[4];
        process[0x3f] = material[5];
        process[0x44] = material[2];
        process[0x45] = material[3];
        process[0x46] = material[4];
        process[0x47] = material[5];
        material = (unsigned char *)fn_80010DA4(material, 1);
        if (material) {
            process[0x48] = material[4];
            process[0x49] = material[5];
            process[0x4a] = material[6];
            process[0x4b] = material[7];
            process[0x50] = material[4];
            process[0x51] = material[5];
            process[0x52] = material[6];
            process[0x53] = material[7];
            process[0x4c] = material[4];
            process[0x4d] = material[5];
            process[0x4e] = material[6];
            process[0x4f] = material[7];
            process[0x54] = material[4];
            process[0x55] = material[5];
            process[0x56] = material[6];
            process[0x57] = material[7];
        }
    }

    primary.r = process[0x44];
    primary.g = process[0x45];
    primary.b = process[0x46];
    primary.a = process[0x47];
    r = primary.r * primaryPercent / 100;
    g = primary.g * primaryPercent / 100;
    b = primary.b * primaryPercent / 100;
    primary.r = r > 255 ? 255 : r;
    primary.g = g > 255 ? 255 : g;
    primary.b = b > 255 ? 255 : b;

    secondary.r = process[0x54];
    secondary.g = process[0x55];
    secondary.b = process[0x56];
    secondary.a = process[0x57];
    r = secondary.r * secondaryPercent / 100;
    g = secondary.g * secondaryPercent / 100;
    b = secondary.b * secondaryPercent / 100;
    secondary.r = r > 255 ? 255 : r;
    secondary.g = g > 255 ? 255 : g;
    secondary.b = b > 255 ? 255 : b;

    secondaryResult = secondary;
    primaryResult = primary;
    if (duration <= 0) duration = 1;
    process[0x40] = process[0x38];
    process[0x41] = process[0x39];
    process[0x42] = process[0x3a];
    process[0x43] = process[0x3b];
    process[0x50] = process[0x48];
    process[0x51] = process[0x49];
    process[0x52] = process[0x4a];
    process[0x53] = process[0x4b];
    process[0x3c] = primaryResult.r;
    process[0x3d] = primaryResult.g;
    process[0x3e] = primaryResult.b;
    process[0x3f] = primaryResult.a;
    process[0x4c] = secondaryResult.r;
    process[0x4d] = secondaryResult.g;
    process[0x4e] = secondaryResult.b;
    process[0x4f] = secondaryResult.a;
    *(short *)(process + 0x36) = 0;
    *(short *)(process + 0x32) = duration;
    *(short *)(process + 0x34) = delay;
    fn_80083DC4(process, 0);
    return process;
}
