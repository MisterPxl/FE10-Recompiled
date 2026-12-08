#pragma cplusplus on
#pragma cplusplus reset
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

int fn_800FAE08(unsigned char *p)
{
  float x = (*((float *) (p + 0x10))) + (*((float *) (p + 4)));
  float *new_var;
  float y = (*((signed char *) (p + ((long) 0x102)))) + 0.5f;
  if (x != y)
  {
    return 1;
  }
  ;
  new_var = &y;
  y = (*((signed char *) (p + 0x103))) + 0.50f;
  return ((*((float *) (p + 0x14))) + (*((float *) (p + 8)))) != (*new_var);
}
