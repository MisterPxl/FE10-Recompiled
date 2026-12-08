/* fn_80170664: matched in our reconstruction of revision 0 (unit text_8016CAD8), absent from the public
 * project. Extracted by tools/public_base/public_base_export.py with the declarations it needs; checked with
 * tools/check_func.py against both revisions. */
extern int fn_8012408C(void *);
int fn_8028DB44(int);
int fn_801107C0(void *, void *);

int fn_80170664(unsigned char *a, unsigned char *b, void **item)
{
    int y, distance, bonus, range, otherRange;
    y = fn_8028DB44((signed char)a[0x103] - (signed char)b[0x103]);
    distance = fn_8028DB44((signed char)a[0x102] - (signed char)b[0x102]);
    distance += y;
    if (*item) bonus = (unsigned char)fn_801107C0(*item, a); else bonus = 0;
    range = (signed char)fn_8012408C(b);
    otherRange = (signed char)fn_8012408C(a);
    otherRange += range;
    bonus += otherRange;
    return distance <= bonus;
}
