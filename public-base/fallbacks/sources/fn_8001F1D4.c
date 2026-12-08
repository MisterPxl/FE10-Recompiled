#pragma cplusplus on
#pragma cplusplus reset
extern const float lbl_804CCC28, lbl_804CCC40, lbl_804CCC44;
extern const double lbl_804CCC48;
#pragma dont_inline off
#pragma dont_inline reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma fp_hardware on
#pragma inline_depth(3)
#pragma push
#pragma inline_depth(3)
#pragma auto_inline on
#pragma pop
#pragma push
#pragma inline_depth(4)
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma use_lmw_stmw on
#pragma use_lmw_stmw on
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma use_lmw_stmw reset
#pragma push
#pragma dont_inline off
#pragma push
#pragma opt_loop_invariants off
#pragma pop
#pragma push
#pragma opt_propagation off
#pragma pop
#pragma optimization_level 3
#pragma optimization_level reset
#pragma push
#pragma optimization_level 2
#pragma pop
#pragma pop
#pragma push
#pragma dont_inline off
#pragma optimization_level 3
#pragma optimization_level reset
#pragma inline_depth(2)
#pragma push
#pragma inline_depth(4)
#pragma auto_inline on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma use_lmw_stmw off
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma optimization_level 3
#pragma optimization_level reset
#pragma inline_depth(4)
#pragma optimization_level 3
#pragma optimization_level reset
#pragma optimization_level 3
#pragma optimization_level reset
#pragma push
#pragma scheduling on
#pragma pop
#pragma dont_inline on
#pragma dont_inline reset
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma dont_inline on
#pragma dont_inline reset
#pragma push
#pragma use_lmw_stmw on
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma pop
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma dont_inline on
#pragma dont_inline reset
#pragma dont_inline on
#pragma push
#pragma use_lmw_stmw on
#pragma push
#pragma use_lmw_stmw on
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma dont_inline reset
#pragma dont_inline on
#pragma dont_inline reset
#pragma dont_inline on
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma dont_inline reset
#pragma push
#pragma optimization_level 1
#pragma pop
#pragma dont_inline on
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma dont_inline reset
#pragma dont_inline on
#pragma dont_inline reset
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma dont_inline on
#pragma push
#pragma dont_inline off
#pragma inline_depth(4)
#pragma pop
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma dont_inline on
#pragma push
#pragma dont_inline off
#pragma pop
#pragma intrinsic on
#pragma push
#pragma scheduling off
#pragma pop
#pragma push
#pragma scheduling on
#pragma pop
#pragma dont_inline on
#pragma dont_inline reset
void fn_8001F0A4(float *a, float *b, float *c, float *d);

int fn_8001F1D4(void *src, void *dst, int count, int divisions, int adjust)
{
    float (*input)[3] = src, (*output)[3] = dst;
    float points[4][3];
    float step = lbl_804CCC28 / divisions;
    int written = 0, i, j;
    output[written][0] = input[0][0];
        output[written][1] = input[0][1];
        output[written][2] = input[0][2];
    ++written;
    for (i = 0; i + 1 < count; ++i, ++input) {
        float *a = *input, *c = *input, *d = *input;
        int k;
        if (i > 0) a -= 3;
        if (i < count - 1) d = c = input[1];
        if (i < count - 2) d += 3;
        points[0][0] = (a)[0];
        points[0][1] = (a)[1];
        points[0][2] = (a)[2];
        points[1][0] = (*input)[0];
        points[1][1] = (*input)[1];
        points[1][2] = (*input)[2];
        points[2][0] = (c)[0];
        points[2][1] = (c)[1];
        points[2][2] = (c)[2];
        points[3][0] = (d)[0];
        points[3][1] = (d)[1];
        points[3][2] = (d)[2];
        if (adjust) fn_8001F0A4(points[0], points[1], points[2], points[3]);
        for (k = 1; k < divisions; ++k, ++written) {
            float t = k * step;
            float h1 = (lbl_804CCC40 * t + lbl_804CCC28) * ((t - lbl_804CCC28) * (t - lbl_804CCC28));
            float h2 = (lbl_804CCC44 - lbl_804CCC40 * t) * (t * t);
            float h3 = t * ((lbl_804CCC28 - t) * (lbl_804CCC28 - t));
            float h4 = t * ((t - lbl_804CCC28) * t);
            output[written][0] = h1 * points[1][0] + h2 * points[2][0] + h3 * (lbl_804CCC48 * (points[2][0] - points[0][0])) + h4 * (lbl_804CCC48 * (points[3][0] - points[1][0]));
            output[written][1] = h1 * points[1][1] + h2 * points[2][1] + h3 * (lbl_804CCC48 * (points[2][1] - points[0][1])) + h4 * (lbl_804CCC48 * (points[3][1] - points[1][1]));
            output[written][2] = h1 * points[1][2] + h2 * points[2][2] + h3 * (lbl_804CCC48 * (points[2][2] - points[0][2])) + h4 * (lbl_804CCC48 * (points[3][2] - points[1][2]));
        }
        output[written][0] = points[2][0];
        output[written][1] = points[2][1];
        output[written][2] = points[2][2];
        ++written;
    }
    return written;
}
