typedef struct FE10FlagGrid { int width, height; unsigned char pad[0x508e - 8]; unsigned short cells[64*64]; } FE10FlagGrid;
#pragma cplusplus on
#pragma cplusplus reset
typedef struct { unsigned int width, height; signed char left, top, right, bottom; unsigned char pad[0x15190-12]; void *buffer; } FE10MapBounds;
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
extern unsigned char lbl_804CA4D0[8];
#pragma push
#pragma use_lmw_stmw on

extern int fn_80089C88(int);
unsigned char *fn_80116680(void *object, void *output, int x, int y)
{
    FE10MapBounds *map = object;
    unsigned char *out = output;
    unsigned char choices[8];
    unsigned char reversed[256];
    unsigned char *start = out;
    unsigned char *dst;
    unsigned char *src;
    unsigned short *cost;
    unsigned short right, left, down, up;
    unsigned short best;
    unsigned char count;
    unsigned char direction;
    int index;
    int row;
    while ((short)(cost = map->buffer)[(signed char)x + (row = (signed char)y * 64)] != 0) {
        if ((signed char)x < map->right - 1 && !(((FE10FlagGrid *)map)->cells[index = (signed char)(x + 1) + row] & 0x10))
            right = cost[index];
        else right = (unsigned short)-1;
        if ((signed char)x > map->left && !(((FE10FlagGrid *)map)->cells[index = (signed char)(x - 1) + row] & 0x20))
            left = ((unsigned short *)map->buffer)[index];
        else left = 0xffff;
        if ((signed char)y < map->bottom - 1 && !(((FE10FlagGrid *)map)->cells[index = (signed char)x + (signed char)(y + 1) * 64] & 0x80))
            down = ((unsigned short *)map->buffer)[index];
        else down = 0xffff;
        if ((signed char)y > map->top && !(((FE10FlagGrid *)map)->cells[index = (signed char)x + (signed char)(y - 1) * 64] & 0x40))
            up = ((unsigned short *)map->buffer)[index];
        else up = 0xffff;
        best = 0xffff;
        count = 0;
        if (best > right) best = right;
        if (best > left) best = left;
        if (best > up) best = up;
        if (best > down) best = down;
        if (best == right) choices[count++] = lbl_804CA4D0[0];
        if (best == left) choices[count++] = lbl_804CA4D0[1];
        if (best == up) choices[count++] = lbl_804CA4D0[2];
        if (best == down) choices[count++] = lbl_804CA4D0[3];
        switch (count) {
        case 1:
            direction = choices[0];
            break;
        case 2:
        case 3:
        case 4:
            direction = choices[fn_80089C88(count)];
            break;
        }
        *out++ = direction;
        switch (direction) {
        case 1: x++; break;
        case 2: x--; break;
        case 8: y++; break;
        case 4: y--; break;
        }
    }
    dst = reversed;
    while (out > start) *dst++ = *--out;
    *dst = 0x40;
    src = reversed;
    dst = start;
    while (*src != 0x40) *dst++ = *src++;
    *dst = 0x40;
    return start;
}
