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
void fn_80116294(void *, void *, int, int, int);
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma optimization_level 1
#pragma pop
#pragma global_optimizer reset
#pragma scheduling reset
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma scheduling reset
#pragma cplusplus off
#pragma scheduling reset
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma use_lmw_stmw on
#pragma pop
#pragma use_lmw_stmw on
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma optimize_for_size off
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma scheduling on
#pragma scheduling on
#pragma scheduling reset
#pragma push
#pragma use_lmw_stmw on
#pragma dont_inline on
#pragma scheduling on
#pragma global_optimizer off
#pragma push
#pragma use_lmw_stmw on
#pragma dont_inline on
#pragma scheduling on
#pragma global_optimizer off
#pragma pop
#pragma pop
#pragma scheduling on
#pragma scheduling reset
#pragma push
#pragma use_lmw_stmw on
#pragma dont_inline on
#pragma pop
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma scheduling 750
#pragma pop
#pragma scheduling on
#pragma push
#pragma use_lmw_stmw on
#pragma global_optimizer off
#pragma pop
#pragma scheduling reset
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma fp_contract on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma use_lmw_stmw on
#pragma dont_inline on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma use_lmw_stmw on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma global_optimizer off
#pragma dont_inline on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma dont_inline off
#pragma auto_inline on
#pragma pop
#pragma push
#pragma use_lmw_stmw off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma dont_inline on
#pragma dont_inline reset
#pragma push
#pragma optimization_level 3
#pragma pop
#pragma push
#pragma inline_depth(0)
#pragma pop
#pragma push
#pragma inline_depth(0)
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma inline_depth(0)
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma opt_common_subs off
#pragma pop
#pragma push
#pragma opt_common_subs off
#pragma pop
#pragma cplusplus off
#pragma optimization_level 0
#pragma optimization_level reset
#pragma push
#pragma use_lmw_stmw off
#pragma opt_propagation off
#pragma pop
#pragma scheduling off
#pragma scheduling reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma fp_contract on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma opt_propagation off
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma push
#pragma dont_inline off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma optimize_for_size reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma optimize_for_size reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma optimize_for_size reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma optimize_for_size reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma optimize_for_size reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma optimize_for_size reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma optimize_for_size reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma optimize_for_size reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma optimize_for_size reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma optimize_for_size reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma optimize_for_size reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma optimize_for_size reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on
#pragma pop
#pragma push
#pragma optimize_for_size reset
#pragma scheduling reset
#pragma use_lmw_stmw reset
#pragma cplusplus on

namespace rd_fn_801161B0 {
#pragma auto_inline off
extern "C" unsigned char lbl_804CA4CC[4];

extern "C" unsigned char *fn_80116294(FE10MapBounds *map, unsigned char *out, int x, int y, int maxLength)
{
    unsigned char choices[8];
    unsigned char reversed[256];
    unsigned char *start = out;
    unsigned char *dst, *src;
    unsigned short *cost;
    unsigned short best, up, down, left, right;
    unsigned char count, direction;
    int index, row;
    int upMask, downMask, leftMask, rightMask;
    int upValue, downValue, leftValue, rightValue;
    rightValue = 1;
    leftValue = 2;
    downValue = 8;
    upValue = 4;
    rightMask = 1;
    leftMask = 2;
    downMask = 8;
    upMask = 4;

    if (((unsigned char *)map)[0x2623d]) {
        rightMask = 0x10;
        leftMask = 0x20;
        downMask = 0x80;
        upMask = 0x40;
        rightValue = 0;
        leftValue = 0;
        downValue = 0;
        upValue = 0;
    }
    while ((short)(cost = (unsigned short *)map->buffer)[(signed char)x + (row = (signed char)y * 64)] != 0) {
        if ((signed char)x >= (int)map->width ||
            (((FE10FlagGrid *)map)->cells[index = (signed char)(x + 1) + row] & rightMask) != rightValue)
            right = 0xffff;
        else
            right = cost[index];
        if ((signed char)x <= 0 ||
            (((FE10FlagGrid *)map)->cells[index = (signed char)(x - 1) + row] & leftMask) != leftValue)
            left = 0xffff;
        else
            left = *((unsigned short *)*(void **)((unsigned char *)map + 0x15190) + index);
        if ((signed char)y >= (int)map->height ||
            (((FE10FlagGrid *)map)->cells[index = (signed char)x + (signed char)(y + 1) * 64] & downMask) != downValue)
            down = 0xffff;
        else
            down = *((unsigned short *)*(void **)((unsigned char *)map + 0x15190) + index);
        if ((signed char)y <= 0 ||
            (((FE10FlagGrid *)map)->cells[index = (signed char)x + (signed char)(y - 1) * 64] & upMask) != upValue)
            up = 0xffff;
        else
            up = *((unsigned short *)*(void **)((unsigned char *)map + 0x15190) + index);
        count = 0;
        best = 0xffff;
        if (best > right) best = right;
        if (best > left) best = left;
        if (best > up) best = up;
        if (best > down) best = down;
        if (best == right) {
            choices[0] = lbl_804CA4CC[0];
            count = 1;
        }
        if (best == left) choices[count++] = lbl_804CA4CC[1];
        if (best == up) choices[count++] = lbl_804CA4CC[2];
        if (best == down) choices[count++] = lbl_804CA4CC[3];
        switch (count) {
        case 1:
            direction = choices[0];
            break;
        case 2:
        case 3:
        case 4:
            direction = choices[0];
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
}
