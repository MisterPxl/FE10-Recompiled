#pragma cplusplus on
#pragma cplusplus reset
extern unsigned int fn_80011E28(void), fn_80011EB4(void), fn_80011F38(void), fn_8017FA1C(void);
extern void fn_800140A0(void *, void *);
extern void fn_80013CF0(void *, void *, void *);
extern void fn_800125A8(void *, void *, void *, void *);
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma dont_inline off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma push
#pragma dont_inline off
#pragma pop
#pragma push
#pragma dont_inline off
#pragma pop
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma scheduling on
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma use_lmw_stmw on
#pragma use_lmw_stmw off
#pragma push
#pragma optimization_level 3
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma push
#pragma optimization_level 3
#pragma pop
#pragma push
#pragma opt_propagation off
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma peephole off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma dont_inline on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma scheduling 7400
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma dont_inline reset
#pragma push
#pragma scheduling on
#pragma push
#pragma scheduling on
#pragma pop
#pragma pop
#pragma dont_inline on
#pragma dont_inline reset
#pragma push
#pragma inline_depth(3)
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma scheduling 750
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma scheduling on
#pragma cplusplus reset
#pragma pop
#pragma dont_inline on
#pragma dont_inline reset
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma dont_inline off
#pragma pop
#pragma push
#pragma dont_inline on
#pragma pop
#pragma dont_inline on
#pragma dont_inline reset
#pragma push
#pragma dont_inline on
#pragma global_optimizer off
#pragma push
#pragma optimization_level 3
#pragma pop
#pragma pop
#pragma push
#pragma dont_inline on
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma dont_inline off
#pragma inline_depth 1
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma dont_inline on
#pragma push
#pragma dont_inline on
#pragma pop
#pragma pop
#pragma pop
#pragma push
#pragma dont_inline on
#pragma optimization_level 2
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma push
#pragma scheduling 750
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma scheduling off
#pragma pop
#pragma scheduling on
#pragma scheduling on
#pragma scheduling reset
#pragma push
#pragma use_lmw_stmw on
#pragma pop
void fn_80013C54(void *, void *, void *, void *, void *);
void fn_800140A0(void *, void *);
void fn_80013CF0(void *, void *, void *);
void fn_800125A8(void *, void *, void *, void *);
unsigned int fn_8017FA1C(void);
#pragma cplusplus on

extern "C" void fn_800FBC90(unsigned char *self, void *a, void *b, void *c) {
    unsigned char *obj = *(unsigned char **)(self + 0x84);
    unsigned char *aux = *(unsigned char **)(self + 0x88);
    unsigned char saved[4];
    float savedValue;
    saved[0] = self[8];
    saved[1] = self[9];
    saved[2] = self[10];
    saved[3] = self[11];
    savedValue = *(float *)(self + 0x58);
    if (obj != 0) {
        unsigned int range = *(unsigned int *)(obj + 0x18) - *(unsigned int *)(obj + 0x14);
        unsigned int roll = fn_8017FA1C();
        *(float *)(self + 0x58) = (float)(int)(*(unsigned int *)(obj + 0x14) + roll % range);
        if (*(unsigned int *)(aux + 0x10c) & 1) {
            self[8] = 0x40;
            self[9] = 0x40;
            self[10] = 0x40;
        } else {
            self[8] = 0x80;
            self[9] = 0x80;
            self[10] = 0x80;
        }
    }
    fn_80013C54(self, obj, a, b, c);
    fn_800140A0(self, a);
    fn_80013CF0(self, a, b);
    fn_800125A8(self, obj, a, b);
    self[8] = saved[0];
    self[9] = saved[1];
    self[10] = saved[2];
    self[11] = saved[3];
    *(float *)(self + 0x58) = savedValue;
}
