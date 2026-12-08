#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
extern unsigned char lbl_803EC898[];
typedef struct FE10Color800D6CD0 { unsigned char r, g, b, a; } FE10Color800D6CD0;
extern unsigned char lbl_803EC898[88295];
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus reset
#pragma cplusplus reset
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma scheduling on
#pragma scheduling reset
#pragma scheduling on
#pragma scheduling reset
#pragma push
#pragma global_optimizer off
#pragma scheduling off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus on
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus reset
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma use_lmw_stmw on
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
extern const float lbl_804CD860;
#pragma push
#pragma optimization_level 3
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
extern void fn_8013E7FC(void);
extern void fn_8013EE5C(int, int, const void *);
extern void fn_80021BA4(unsigned int, unsigned int, unsigned int, unsigned int);
extern float fn_8001EF44(int, int, float, float);
extern int fn_8028DB44(int);
extern void *fn_80117A0C(void *, signed char, signed char);
extern void *fn_801181E8(void *, signed char, signed char);
extern void fn_80011838(int);

void fn_800D6D10(void *obj)
{
    unsigned char *self = (unsigned char *)obj;
    FE10Color800D6CD0 color, copy;
    int radius, cx, y, x;
    fn_8013E7FC();
    fn_80021BA4(1, 4, 5, 0);
    color.r = self[0x44];
    color.g = self[0x45];
    color.b = self[0x46];
    color.a = self[0x47];
    color.a = (int)fn_8001EF44(*(int *)(self + 0x40), *(int *)(self + 0x3c), lbl_804CD860, (float)self[0x47]);
    radius = *(int *)(self + 0x38);
    for (y = *(int *)(self + 0x34) - radius; y <= *(int *)(self + 0x34) + radius; y++) {
        for (x = *(int *)(self + 0x30) - radius; x <= (cx = *(int *)(self + 0x30)) + (radius = *(int *)(self + 0x38)); x++) {
            if (fn_8028DB44(y - *(int *)(self + 0x34)) + fn_8028DB44(x - cx) > radius) continue;
            if (fn_80117A0C(lbl_803EC898, (signed char)x, (signed char)y)) continue;
            if ((*(unsigned char **)((unsigned char *)fn_801181E8(lbl_803EC898, (signed char)x, (signed char)y) + 8))[7] & 1) continue;
            copy = color;
            fn_8013EE5C(x, y, &copy);
        }
    }
    fn_80011838(-1);
}
