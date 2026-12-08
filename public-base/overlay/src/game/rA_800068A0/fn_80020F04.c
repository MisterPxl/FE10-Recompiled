/* fn_80020F04: matched in our reconstruction of revision 0 (unit text_80008870), absent from the public
 * project. Extracted by tools/public_base/public_base_export.py with the declarations it needs; checked with
 * tools/check_func.py against both revisions. */
extern float lbl_804CCC54, lbl_804CCC58;
extern const float lbl_804CCC28, lbl_804CCC40, lbl_804CCC44;
extern float lbl_804CCBFC;
void *fn_8000FB94(void);
void fn_803133E8(const void *matrix, const void *input, void *output);
extern float lbl_804CCC50;

int fn_80020F04(const float *min, const float *max)
{
    float corners[8][3];
    float minX, minY, maxX, maxY;
    int i;
    {
        int outside;
        corners[0][0] = min[0];
        corners[0][1] = min[1];
        corners[0][2] = min[2];
        fn_803133E8(fn_8000FB94(), corners[0], corners[0]);
        if (corners[0][0] * corners[0][0] < lbl_804CCC28 && corners[0][1] * corners[0][1] < lbl_804CCC28 &&
            corners[0][2] > lbl_804CCC50 && corners[0][2] < lbl_804CCBFC)
            outside = 0;
        else outside = 1;
        if (!outside) return 0;
    }
    {
        int outside;
        corners[1][0] = max[0];
        corners[1][1] = min[1];
        corners[1][2] = min[2];
        fn_803133E8(fn_8000FB94(), corners[1], corners[1]);
        if (corners[1][0] * corners[1][0] < lbl_804CCC28 && corners[1][1] * corners[1][1] < lbl_804CCC28 &&
            corners[1][2] > lbl_804CCC50 && corners[1][2] < lbl_804CCBFC)
            outside = 0;
        else outside = 1;
        if (!outside) return 0;
    }
    {
        int outside;
        corners[2][0] = max[0];
        corners[2][1] = max[1];
        corners[2][2] = min[2];
        fn_803133E8(fn_8000FB94(), corners[2], corners[2]);
        if (corners[2][0] * corners[2][0] < lbl_804CCC28 && corners[2][1] * corners[2][1] < lbl_804CCC28 &&
            corners[2][2] > lbl_804CCC50 && corners[2][2] < lbl_804CCBFC)
            outside = 0;
        else outside = 1;
        if (!outside) return 0;
    }
    {
        int outside;
        corners[3][0] = min[0];
        corners[3][1] = max[1];
        corners[3][2] = min[2];
        fn_803133E8(fn_8000FB94(), corners[3], corners[3]);
        if (corners[3][0] * corners[3][0] < lbl_804CCC28 && corners[3][1] * corners[3][1] < lbl_804CCC28 &&
            corners[3][2] > lbl_804CCC50 && corners[3][2] < lbl_804CCBFC)
            outside = 0;
        else outside = 1;
        if (!outside) return 0;
    }
    {
        int outside;
        corners[4][0] = min[0];
        corners[4][1] = min[1];
        corners[4][2] = max[2];
        fn_803133E8(fn_8000FB94(), corners[4], corners[4]);
        if (corners[4][0] * corners[4][0] < lbl_804CCC28 && corners[4][1] * corners[4][1] < lbl_804CCC28 &&
            corners[4][2] > lbl_804CCC50 && corners[4][2] < lbl_804CCBFC)
            outside = 0;
        else outside = 1;
        if (!outside) return 0;
    }
    {
        int outside;
        corners[5][0] = max[0];
        corners[5][1] = min[1];
        corners[5][2] = max[2];
        fn_803133E8(fn_8000FB94(), corners[5], corners[5]);
        if (corners[5][0] * corners[5][0] < lbl_804CCC28 && corners[5][1] * corners[5][1] < lbl_804CCC28 &&
            corners[5][2] > lbl_804CCC50 && corners[5][2] < lbl_804CCBFC)
            outside = 0;
        else outside = 1;
        if (!outside) return 0;
    }
    {
        int outside;
        corners[6][0] = max[0];
        corners[6][1] = max[1];
        corners[6][2] = max[2];
        fn_803133E8(fn_8000FB94(), corners[6], corners[6]);
        if (corners[6][0] * corners[6][0] < lbl_804CCC28 && corners[6][1] * corners[6][1] < lbl_804CCC28 &&
            corners[6][2] > lbl_804CCC50 && corners[6][2] < lbl_804CCBFC)
            outside = 0;
        else outside = 1;
        if (!outside) return 0;
    }
    {
        int outside;
        corners[7][0] = min[0];
        corners[7][1] = max[1];
        corners[7][2] = max[2];
        fn_803133E8(fn_8000FB94(), corners[7], corners[7]);
        if (corners[7][0] * corners[7][0] < lbl_804CCC28 && corners[7][1] * corners[7][1] < lbl_804CCC28 &&
            corners[7][2] > lbl_804CCC50 && corners[7][2] < lbl_804CCBFC)
            outside = 0;
        else outside = 1;
        if (!outside) return 0;
    }
    for (i = 0; i < 8; ++i) {
        if (corners[i][2] < lbl_804CCBFC) goto visible_depth;
    }
    return 1;
visible_depth:
    minY = minX = lbl_804CCC54;
    maxY = maxX = lbl_804CCC58;
    for (i = 0; i < 8; ++i) {
        float x = corners[i][0];
        float z = corners[i][2];
        float y = corners[i][1];
        if (z > lbl_804CCBFC) {
            x *= lbl_804CCC50;
            y *= lbl_804CCC50;
        }
        if (minX > x) minX = x;
        if (minY > y) minY = y;
        if (maxX < x) maxX = x;
        if (maxY < y) maxY = y;
    }
    if (minX < lbl_804CCC50 && maxX > lbl_804CCC28 &&
        minY < lbl_804CCC50 && maxY > lbl_804CCC28) return 0;
    if (minX * minX < lbl_804CCC28 && minY * minY < lbl_804CCC28) return 0;
    if (maxX * maxX < lbl_804CCC28 && minY * minY < lbl_804CCC28) return 0;
    if (maxX * maxX < lbl_804CCC28 && maxY * maxY < lbl_804CCC28) return 0;
    if (minX * minX < lbl_804CCC28 && maxY * maxY < lbl_804CCC28) return 0;
    if (minX < lbl_804CCC50 && maxX > lbl_804CCC28) {
        if (minY * minY < lbl_804CCC28) return 0;
        if (maxY * maxY < lbl_804CCC28) return 0;
    }
    if (minY < lbl_804CCC50 && maxY > lbl_804CCC28) {
        if (minX * minX < lbl_804CCC28) return 0;
        if (maxX * maxX < lbl_804CCC28) return 0;
    }
    return 1;
}
