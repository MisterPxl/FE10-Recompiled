/* fn_8001EBC8: matched in our reconstruction of revision 0 (unit text_80008870), absent from the public
 * project. Extracted by tools/public_base/public_base_export.py with the declarations it needs; checked with
 * tools/check_func.py against both revisions. */

float fn_8001EBC8(int n, float a, float b, float c, float d) {
    float range;
    float diff;
    float num;
    float den;
    int i;
    diff = c - d;
    range = b - a;
    num = diff;
    den = c;
    for (i = 1; i < n; i++) {
        num *= diff;
        den *= c;
    }
    return a + (range - (range * num) / den);
}
