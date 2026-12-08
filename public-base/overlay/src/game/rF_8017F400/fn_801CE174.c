/* fn_801CE174: matched in our reconstruction of revision 0 (unit text_8017F3C0), absent from the public
 * project. Extracted by tools/public_base/public_base_export.py with the declarations it needs; checked with
 * tools/check_func.py against both revisions. */
typedef struct { float x, y, z; } FE10Vec801C83C4;
void fn_800E48C8(void *, void *);
extern const FE10Vec801C83C4 lbl_8036E9E8, lbl_8036E9F4;
extern const float lbl_804CF76C;
void fn_800106AC(int, void (*)(void *), void *);
void fn_801CDD5C(void *);
void fn_801CDD5C(void *obj);

void fn_801CE174(void *obj)
{
  char *p = obj;
  FE10Vec801C83C4 d;
  FE10Vec801C83C4 b;
  FE10Vec801C83C4 a;
  FE10Vec801C83C4 c;
  int limit;
  if ((*((short *) (p + 0x3a))) > 0x130)
  {
    FE10Vec801C83C4 *dst;
    a = lbl_8036E9E8;
    dst = (FE10Vec801C83C4 *) ((*((char **) (p + 0x30))) + 0x4c);
    if (dst)
    {
    }
    dst->x = a.x;
    dst->y = a.y;
    dst->z = a.z;
  }
  else
  {
    FE10Vec801C83C4 *dst;
    b = lbl_8036E9F4;
    dst = (FE10Vec801C83C4 *) ((*((char **) (p + 0x30))) + 0x4c);
    dst->x = b.x;
    dst->y = b.y;
    dst->z = b.z;
  }
  if (*((signed char *) (p + 0x40)))
  {
    fn_800106AC(0, fn_801CDD5C, p);
  }
  limit = *((short *) (p + 0x3c)) + (*((short *) (p + 0x36))) * 0x24;
  c = *((FE10Vec801C83C4 *) ((*((char **) (p + 0x30))) + 0x1c));
  if (c.y < ((float) limit))
  {
    c.y += lbl_804CF76C;
  }
  if (c.y > ((float) limit))
  {
    c.y -= lbl_804CF76C;
  }
  d = c;
  fn_800E48C8(p, &d);
}
