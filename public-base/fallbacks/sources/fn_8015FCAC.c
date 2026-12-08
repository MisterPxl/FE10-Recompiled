#pragma cplusplus on
#pragma cplusplus reset
void fn_80158C8C(void);
#pragma dont_inline fn_80158C8C
signed char fn_8012408C(void *);
void fn_8015960C();
#pragma dont_inline fn_8015960C
extern unsigned char lbl_804183F0[592];
extern unsigned char lbl_803CA870[304];
extern unsigned char lbl_804183F0[592];
extern unsigned char lbl_803CA870[304];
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
signed char fn_8012408C(void *);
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
unsigned char fn_80158EE0(void *self);
unsigned int fn_80159244(void *self);
#pragma push
#pragma global_optimizer off
#pragma use_lmw_stmw on
#pragma pop
void fn_8015960C(void *self);
#pragma push
#pragma use_lmw_stmw on
#pragma cplusplus on
#pragma pop
#pragma scheduling off
#pragma push
#pragma scheduling reset
#pragma pop
#pragma scheduling reset
#pragma push
#pragma scheduling on
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma push
#pragma scheduling on
#pragma push
#pragma scheduling on
#pragma push
#pragma scheduling on
#pragma pop
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma push
#pragma scheduling on
#pragma push
#pragma scheduling on
#pragma pop
#pragma push
#pragma scheduling on
#pragma push
#pragma scheduling on
#pragma pop
#pragma pop
#pragma push
#pragma scheduling on
#pragma push
#pragma scheduling on
#pragma push
#pragma scheduling on
#pragma pop
#pragma push
#pragma scheduling on
#pragma optimization_level 3
#pragma pop
#pragma push
#pragma scheduling on
#pragma push
#pragma scheduling on
#pragma pop
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma push
#pragma scheduling on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma pop
#pragma pop
#pragma pop
#pragma pop
#pragma push
#pragma scheduling on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma pop
#pragma push
#pragma scheduling on
#pragma push
#pragma scheduling on
#pragma pop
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
#pragma push
#pragma use_lmw_stmw on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma push
#pragma scheduling on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma opt_propagation off
#pragma pop
#pragma cplusplus on
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus reset
void fn_8015960C();
extern unsigned char lbl_804183F0[592];
#pragma push
#pragma optimization_level 2
#pragma pop
extern unsigned char lbl_803CA870[304];
#pragma push
#pragma scheduling on
#pragma pop
void fn_800453CC(void *);
void fn_800453FC(void *);
int fn_8016D0B0(void *);
unsigned char fn_80158EE0(void *);
unsigned int fn_80159244(void *);
#pragma push
#pragma optimization_level 2

void fn_8015FCAC(void)
{
  unsigned char *unit;
  int value;
  int count;
  unsigned char *base = lbl_804183F0;
  base[0x22c] = 0;
  unit = *((unsigned char **) lbl_803CA870);
  fn_800453CC(lbl_803CA870);
  fn_800453FC(lbl_803CA870);
  value = lbl_803CA870[0x15];
  count = (signed char) fn_8012408C(unit);
  count = value - count;
  unit[0x116] = count + unit[0x116];
  unit[0x3bb] = count;
  if (!(base[2] & 4))
  {
    if (fn_8016D0B0(unit))
    {
      fn_80158EE0(unit);
    }
    else
    {
      for (count = 0;; count++)
      {
        if (fn_80159244(unit) == 1)
        {
          break;
        }
        if (count > 255)
        {
          fn_80158EE0(unit);
          break;
        }
      }

    }
  }
  unit[0x116] -= count;
  unit[0x3bb] = 0;
}
