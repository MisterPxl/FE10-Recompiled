typedef struct FE10Guard8024F2BC { void *vtable; void *object; } FE10Guard8024F2BC;
extern unsigned char lbl_80391888[12];
extern unsigned char lbl_80391888[12];
static inline void FE10Guard8024F2BC_Init(FE10Guard8024F2BC *guard, void *object) {
    guard->vtable = lbl_80391888;
    guard->object = object;
    ((void (*)(void *))(*(void ***)object)[2])(object);
}
static inline void FE10Guard8024F2BC_Destroy(FE10Guard8024F2BC *guard) {
    guard->vtable = lbl_80391888;
    ((void (*)(void *))(*(void ***)guard->object)[4])(guard->object);
}
extern unsigned char lbl_8042E798[152];
extern unsigned char lbl_80391888[12];
#pragma cplusplus on
extern float lbl_804D0068;
#pragma cplusplus reset
extern unsigned char lbl_8042E798[152];
extern unsigned char lbl_80391888[12];
extern const float lbl_804D0088[2];
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma scheduling on
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma scheduling on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus on
#pragma push
#pragma scheduling on
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma cplusplus on
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus reset
#pragma push
#pragma use_lmw_stmw on
#pragma cplusplus on
#pragma push
#pragma use_lmw_stmw on
#pragma cplusplus on
#pragma pop
#pragma cplusplus reset
#pragma pop
#pragma cplusplus reset
#pragma push
#pragma use_lmw_stmw on
#pragma cplusplus on
#pragma push
#pragma use_lmw_stmw on
#pragma cplusplus on
#pragma pop
#pragma cplusplus reset
#pragma pop
#pragma push
#pragma cplusplus on
#pragma use_lmw_stmw on
#pragma scheduling on
#pragma push
#pragma use_lmw_stmw on
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma auto_inline off
#pragma dont_inline off
#pragma cplusplus on
#pragma push
#pragma use_lmw_stmw on
#pragma auto_inline off
#pragma dont_inline off
#pragma cplusplus on
#pragma pop
#pragma cplusplus reset
#pragma pop
#pragma cplusplus off
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma cplusplus on
#pragma pop
#pragma dont_inline off
#pragma auto_inline off
#pragma cplusplus on
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus on
#pragma push
#pragma scheduling on
#pragma pop
#pragma cplusplus reset
#pragma cplusplus reset
#pragma cplusplus reset
#pragma auto_inline reset
#pragma dont_inline reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma cplusplus on
#pragma global_optimizer off
#pragma scheduling on
#pragma push
#pragma global_optimizer off
#pragma scheduling on
#pragma push
#pragma cplusplus on
#pragma pop
extern float lbl_804D0068;
#pragma push
#pragma cplusplus on
#pragma global_optimizer off
#pragma scheduling on
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma use_lmw_stmw on
#pragma scheduling on
#pragma cplusplus on
#pragma cplusplus reset
#pragma pop
#pragma cplusplus on
#pragma cplusplus on
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus reset
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma global_optimizer off
#pragma scheduling on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma global_optimizer off
#pragma scheduling on
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus reset
extern unsigned int lbl_804CBFE8[2];
#pragma cplusplus on
#pragma optimization_level 3
#pragma optimization_level reset
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus on
#pragma cplusplus off
extern void *lbl_804CBFF4;
#pragma push
#pragma global_optimizer off
#pragma scheduling on
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma scheduling on
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma scheduling on
#pragma pop
#define FE10_VCALL_I(o, off) (((int (*)(void *))(*(void ***)(o))[(off) / 4])(o))
#define FE10_VCALL_F(o, off) (((float (*)(void *))(*(void ***)(o))[(off) / 4])(o))
#define FE10_VCALL_VI(o, off, a) (((void (*)(void *, int))(*(void ***)(o))[(off) / 4])(o, a))
#define FE10_OVCALL_F(o, off) (((float (*)(void *))(*(void ***)((char *)(o) + 8))[(off) / 4])(o))
typedef struct FE10SoundInfo80258BC8 {
    unsigned char pad0[9]; unsigned char unk9; short unkA; signed char unkC; signed char unkD;
    signed char unkE; signed char unkF; unsigned char pad10; signed char unk11; signed char unk12;
    unsigned char pad13; unsigned char unk14; unsigned char pad15[9];
    signed char unk1E; unsigned char pad1F; signed char unk20; signed char unk21;
} FE10SoundInfo80258BC8;
extern float lbl_804D0028;
extern float lbl_804D0038;
extern float lbl_804D003C;
extern double lbl_804D0040;
extern float lbl_804D0048;
extern float lbl_804D0058;
extern float lbl_804D005C;
extern float lbl_804D0060;
typedef struct FE10Sound80258BC8 {
    void **vt; void *pad4; void *owner; FE10SoundInfo80258BC8 *info;
    unsigned char pad10[0x48]; int timer; void *handle;
} FE10Sound80258BC8;
extern float lbl_804CAACC;
void fn_802A2F5C(void *, float, int);
void fn_802A3000(void *, float);
void fn_802A3008(void *, float);
void fn_802A3010(void *, float);
void fn_802A3020(void *, float);
void fn_802A305C(void *, int, float);
int fn_80312DB4(void *, void *, void *);
float fn_80313508(void *);
void fn_802A3018(void *, float);
double fn_80295AA4(double, double);

extern void fn_802A1E30(void *);
void fn_80258C70(FE10Sound80258BC8 *self) {
    FE10Guard8024F2BC guard1;
    FE10Guard8024F2BC guard2;
    FE10Guard8024F2BC guard3;
    void **lock = (void **)lbl_8042E798;
    void *vt = lbl_80391888;
    unsigned int a, b;
    float vec[3];
    float vol, base, f, pitch, pan, dist, atten, range;
    void (*cb)(void *);
    float *p;
    float sum;
    guard1.vtable = vt;
    guard1.object = lock;
    ((void (*)(void *))(*(void ***)lock)[2])(lock);
    if (FE10_VCALL_I(self, 0x18) == 0 || FE10_VCALL_I(self, 0x10) != 0) {
        guard2.vtable = vt;
        guard2.object = lock;
        ((void (*)(void *))(*(void ***)lock)[2])(lock);
        if (FE10_VCALL_I(self, 0x18) != 0 && FE10_VCALL_I(self, 0x10) == 0) {
            FE10Guard8024F2BC_Destroy(&guard2);
        } else {
            if (FE10_VCALL_I(self, 0x34) == 0) {
                ((void (*)(void *))(*(void ***)lock)[2])(lock);
                a = lbl_804CBFE8[1] & 1;
                ((void (*)(void *))(*(void ***)lock)[4])(lock);
                if (a == 0) {
                    ((void (*)(void *))(*(void ***)lock)[2])(lock);
                    b = (lbl_804CBFE8[1] >> 1) & 1;
                    ((void (*)(void *))(*(void ***)lock)[4])(lock);
                    if (b != 0) FE10_VCALL_VI(self, 0x28, 0);
                } else {
                    FE10_VCALL_VI(self, 0x28, 0);
                }
            }
            if (FE10_VCALL_I(self, 0x98) > 0) {
                self->timer = (int)((float)self->timer - lbl_804D0088[0]);
                if (self->timer <= 0) {
                    FE10Guard8024F2BC_Init(&guard3, lbl_8042E798);
                    ((void (*)(void *))(*(void ***)lock)[2])(lock);
                    cb = (void (*)(void *))lbl_804CBFF4;
                    ((void (*)(void *))(*(void ***)lock)[4])(lock);
                    if (cb != 0) {
                        ((void (*)(void *))(*(void ***)lock)[2])(lock);
                        cb = (void (*)(void *))lbl_804CBFF4;
                        ((void (*)(void *))(*(void ***)lock)[4])(lock);
                        cb(self);
                    }
                    FE10Guard8024F2BC_Destroy(&guard3);
                    if (self->handle != 0) fn_802A1E30((void *)(__UINTPTR_TYPE__)self->handle);
                }
            }
            base = (float)self->info->unk9 / lbl_804D0028;
            f = FE10_VCALL_F(self, 0x8c);
            sum = FE10_VCALL_F(self, 0x64) + f;
            p = (lbl_804CAACC < sum) ? &sum : &lbl_804CAACC;
            vol = FE10_OVCALL_F(self->owner, 0x3c);
            if (self->handle != 0) fn_802A2F5C(self->handle, *p * (vol * base), 0);
            if (self->info->unkA >= 0)
                pitch = (float)fn_80295AA4(lbl_804D0040, (float)self->info->unkC / lbl_804D0038 * ((float)self->info->unkA / lbl_804D003C));
            else
                pitch = (float)fn_80295AA4(lbl_804D0040, (float)self->info->unkC / lbl_804D0038 * ((float)self->info->unkA / lbl_804D0048));
            pitch = pitch * FE10_VCALL_F(self, 0x6c);
            if (self->handle != 0) fn_802A3000(self->handle, FE10_VCALL_F(self, 0x88) * pitch);
            pan = lbl_804D0058 * ((float)self->info->unkD / lbl_804D0028) - lbl_804D005C;
            if (self->handle != 0) fn_802A3008(self->handle, pan + FE10_VCALL_F(self, 0x70));
            if (self->info->unkE >= 0) f = (float)self->info->unkE / lbl_804D0028;
            else f = (float)self->info->unkE * lbl_804D0060;
            pan = lbl_804D0058 * f;
            if (self->handle != 0) fn_802A3010(self->handle, pan + FE10_VCALL_F(self, 0x74));
            pan = -((float)self->info->unkF / lbl_804D0028);
            if (self->handle != 0) fn_802A3018(self->handle, pan + FE10_VCALL_F(self, 0x78));
            if (self->info->unk14 != 1) {
                pan = FE10_OVCALL_F(self->owner, 0x40) + (float)(self->info->unk11 - 0x7f) / lbl_804D0028;
                if (self->handle != 0) fn_802A3020(self->handle, FE10_VCALL_F(self, 0x80) + pan);
                pan = FE10_OVCALL_F(self->owner, 0x44) + (float)self->info->unk12 / lbl_804D0028;
                if (self->handle != 0) fn_802A305C(self->handle, 0, FE10_VCALL_F(self, 0x84) + pan);
                pan = FE10_OVCALL_F(self->owner, 0x44) + (float)self->info->unk12 / lbl_804D0028;
                if (self->handle != 0) fn_802A305C(self->handle, 1, FE10_VCALL_F(self, 0x84) + pan);
            } else {
                if (self->handle != 0) fn_802A3020(self->handle, lbl_804D0068);
                if (self->handle != 0) fn_802A305C(self->handle, 0, lbl_804D0068);
                if (self->handle != 0) fn_802A305C(self->handle, 1, lbl_804D0068);
            }
            FE10Guard8024F2BC_Destroy(&guard2);
            ((void (*)(void *))(*(void ***)lbl_8042E798)[2])(lbl_8042E798);
            ((void (*)(void *))(*(void ***)lbl_8042E798)[4])(lbl_8042E798);
            fn_80312DB4(lbl_8042E798 + 0x98, (void *)FE10_VCALL_I(self, 0xb4), vec);
            dist = fn_80313508(vec);
            ((void (*)(void *))(*(void ***)lbl_8042E798)[2])(lbl_8042E798);
            atten = *(float *)(lbl_8042E798 + 0x9ec + 8);
            ((void (*)(void *))(*(void ***)lbl_8042E798)[4])(lbl_8042E798);
            atten = dist - atten;
            if (atten < lbl_804D0068) atten = lbl_804D0068;
            ((void (*)(void *))(*(void ***)lbl_8042E798)[2])(lbl_8042E798);
            range = *(float *)(lbl_8042E798 + 0xa00 + 8);
            ((void (*)(void *))(*(void ***)lbl_8042E798)[4])(lbl_8042E798);
            atten = atten / range;
            pan = -((float)self->info->unk1E / lbl_804D0028) * atten;
            f = -((float)self->info->unkF / lbl_804D0028);
            if (self->handle != 0) fn_802A3018(self->handle, FE10_VCALL_F(self, 0x78) + (f + pan));
            if (self->info->unk14 != 1) {
                f = (float)(self->info->unk11 - 0x7f) / lbl_804D0028;
                pan = atten * ((float)self->info->unk20 / lbl_804D0028);
                pan = pan + (FE10_OVCALL_F(self->owner, 0x40) + f);
                if (self->handle != 0) fn_802A3020(self->handle, FE10_VCALL_F(self, 0x80) + pan);
                f = (float)self->info->unk12 / lbl_804D0028;
                pan = atten * ((float)self->info->unk21 / lbl_804D0028);
                pan = pan + (FE10_OVCALL_F(self->owner, 0x44) + f);
                if (self->handle != 0) fn_802A305C(self->handle, 0, FE10_VCALL_F(self, 0x84) + pan);
                f = (float)self->info->unk12 / lbl_804D0028;
                atten = atten * ((float)self->info->unk21 / lbl_804D0028);
                atten = atten + (FE10_OVCALL_F(self->owner, 0x44) + f);
                if (self->handle != 0) fn_802A305C(self->handle, 1, FE10_VCALL_F(self, 0x84) + atten);
            }
        }
    }
    FE10Guard8024F2BC_Destroy(&guard1);
}
