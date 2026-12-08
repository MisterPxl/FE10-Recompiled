extern const char lbl_803631E0[];
extern unsigned char *lbl_804CB608;
typedef struct FE10CostList8D71C { char names[8][32]; int values[8]; int total; int count; int unk128; } FE10CostList8D71C;
extern char *strcpy(char *, const char *);
int fn_8008D91C(void *p);
#pragma cplusplus on
#pragma cplusplus reset
const char *fn_800D0864(const char *);
extern unsigned char lbl_803CAB38[2440];
#pragma cplusplus on
#pragma cplusplus reset
extern unsigned char lbl_803E4EF8[13];
#pragma push
#pragma use_lmw_stmw on
#pragma push
#pragma use_lmw_stmw on
#pragma inline_depth(3)
#pragma pop
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
extern int fn_80062780(void *);
extern void fn_8009EAB8(int, int (*)(void *));
extern void fn_8006198C(void *, float);

void fn_8008D75C(void)
{
  FE10CostList8D71C *obj = (FE10CostList8D71C *) lbl_803E4EF8;
  int new_var[2];
  unsigned char *new_var2;
  obj->unk128 = fn_80062780(lbl_803CAB38);
  obj->count = 0;
  obj->total = 0;
  lbl_804CB608 = (unsigned char *) obj;
  fn_8009EAB8(12, fn_8008D91C);
  new_var2 = lbl_803CAB38;
  if ((*((short *) (new_var2 + 0xba))) != 0)
  {
    int t;
    int c;
    strcpy(obj->names[obj->count], fn_800D0864(lbl_803631E0));
    obj->values[obj->count] = *((short *) (new_var2 + 0xba));
    c = obj->count + 1;
    t = obj->total + 1;
    obj->count = c;
    obj->total = t;
  }
  new_var[1] = 0;
  for (new_var[0] = 0; new_var[0] < obj->count; new_var[0]++)
  {
    new_var[1] += obj->values[new_var[0]];
  }

  *((int *) (lbl_803CAB38 + 0xbc)) = new_var[1];
  fn_8006198C(new_var2, (float) new_var[1]);
}
