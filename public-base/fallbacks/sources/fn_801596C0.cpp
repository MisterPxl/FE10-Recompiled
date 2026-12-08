#pragma cplusplus on
#pragma cplusplus reset
void fn_80158C8C(void);
#pragma dont_inline fn_80158C8C
int fn_8016D1DC(int, int, int, int);
signed char *fn_800CFD3C(void *);
void fn_80160508(unsigned char, void *, signed char, signed char, int, int, int);
static inline void set_value_8015EC14(unsigned char *base, int index, int value) {
    *(int *)(base + index * 4 + 0x10) = value;
}
extern unsigned char lbl_803E7320[];
void fn_8015960C();
#pragma dont_inline fn_8015960C
extern unsigned char lbl_804183F0[592];
extern unsigned char lbl_803CA870[304];
extern unsigned char lbl_804183F0[592];
extern unsigned char lbl_803CA870[304];
extern void *lbl_804CB8B4;
void *fn_80129550(void *, void *);
extern unsigned int lbl_804CB8B8;
#pragma scheduling on
#pragma scheduling reset
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma scheduling on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma dont_inline on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma scheduling reset
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma dont_inline off
#pragma use_lmw_stmw on
#pragma scheduling on
#pragma push
#pragma optimize_for_size on
#pragma pop
#pragma push
#pragma optimize_for_size on
#pragma pop
#pragma dont_inline reset
#pragma use_lmw_stmw off
#pragma scheduling reset
#pragma push
#pragma dont_inline off
#pragma inline on
#pragma inline_depth(3)
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma pop
#pragma push
#pragma dont_inline on
void fn_80158C8C(void);
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma use_lmw_stmw on
#pragma pop
void fn_8015960C(void *self);
#pragma push
#pragma use_lmw_stmw on
#pragma cplusplus on

extern "C" void fn_801596C0(void *unit) {
 unsigned char *base=lbl_804183F0;
 char *entry=(char *)lbl_804CB8B8;
 int value;
 signed char x=(signed char)lbl_803CA870[0x11];
 signed char y=(signed char)lbl_803CA870[0x12];
 set_value_8015EC14(base,*(int *)(entry+4),0);
 value=*(int *)(entry+0xc);
 if(fn_8016D1DC(x,y,value,(*(unsigned int *)(entry+0x14)>>4)&1)) {
  if(*(unsigned int *)(entry+0x14)&0x10) {
   x=fn_800CFD3C(lbl_803E7320)[0];
   y=fn_800CFD3C(lbl_803E7320)[1];
  }
  fn_80160508((unsigned char)value,unit,x,y,-1,0,0);
 } else {
  set_value_8015EC14(base,*(int *)(entry+4),9);
  fn_80129550(unit,lbl_804CB8B4);
 }
}
