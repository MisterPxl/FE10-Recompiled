/* fn_8001ECE4: exact. Interpolation from a to b by the ratio d^n / c^n (name guessed: an ease of degree n).
 * The integer parameter comes first, as in fn_8001EBC8: declared last, the same body is 2 words off.
 * Checked with tools/check_func.py against both revisions. */

float fn_8001ECE4(int n, float a, float b, float c, float d) {
    float range;
    float num;
    float den;
    int i;
    range = b - a;
    num = d;
    den = c;
    for (i = 1; i < n; i++) {
        num *= d;
        den *= c;
    }
    return a + (range * num) / den;
}
