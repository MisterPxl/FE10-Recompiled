/* fn_801E2424: matched in our reconstruction of revision 0 (unit text_801DD72C), absent from the public
 * project. Extracted by tools/public_base/public_base_export.py with the declarations it needs; checked with
 * tools/check_func.py against both revisions. */
extern float lbl_804CF8E0, lbl_804CF8E4, lbl_804CF8E8;
float fn_801E3300(char *);
float fn_801E33B4(char *);
void fn_8007E154(void);
void fn_8007E164(void);
void fn_8007E7E8(int);
extern void fn_8007E5C0(float, float, float, float, float, float, float, float);
void fn_8007E7DC(int);
void fn_8007E174(int, int);
extern void *fn_801E2204(void *, unsigned short *, unsigned short *);
typedef struct { short x, y; } FE10Pair801E215C;
typedef struct FE10Node801E215C {
    char pad0[0xa];
    unsigned short ox, oy;
    short pad10[2];
    short dx, dy;
    char pad16[0x26];
    struct FE10Node801E215C *parent;
} FE10Node801E215C;
extern float fn_801E3468();
#pragma cplusplus on
void *fn_801E2204(void *self, unsigned short *out, unsigned short *pos);

extern "C" void fn_801E2424(char *self)
{
FE10Pair801E215C point0, result3, offset3, point4, sum4, result2, offset2, point3, sum3, result1, offset1, point2, sum2, sum1, point1, offset4, result4;
FE10Node801E215C *node = (FE10Node801E215C *)self;

*(unsigned short *)&point0.x = node->ox;
*(unsigned short *)&point0.y = node->oy;
FE10Node801E215C *parent1 = node->parent;
if (parent1) {

*(unsigned short *)&point1.x = parent1->ox;
*(unsigned short *)&point1.y = parent1->oy;
FE10Node801E215C *parent2 = parent1->parent;
if (parent2) {

*(unsigned short *)&point2.x = parent2->ox;
*(unsigned short *)&point2.y = parent2->oy;
FE10Node801E215C *parent3 = parent2->parent;
if (parent3) {

*(unsigned short *)&point3.x = parent3->ox;
*(unsigned short *)&point3.y = parent3->oy;
FE10Node801E215C *parent4 = parent3->parent;
if (parent4) {
*(unsigned short *)&point4.x = parent4->ox;
*(unsigned short *)&point4.y = parent4->oy;
FE10Node801E215C *parent5 = parent4->parent;
if (parent5) {
fn_801E2204(parent5, (unsigned short *)&point4, (unsigned short *)&point4);
}
offset4 = point4;
offset4.x += parent4->dx;
offset4.y += parent4->dy;
result4 = offset4;
result4.x += point3.x;
result4.y += point3.y;
sum4 = result4;
point3.x = sum4.x;
point3.y = sum4.y;
}

offset3 = point3;
offset3.x += parent3->dx;
offset3.y += parent3->dy;
result3 = offset3;
result3.x += point2.x;
result3.y += point2.y;
sum3 = result3;
point2.x = sum3.x;
point2.y = sum3.y;
}
offset2 = point2;
offset2.x += parent2->dx;
offset2.y += parent2->dy;
result2 = offset2;
result2.x += point1.x;
result2.y += point1.y;
sum2 = result2;
point1.x = sum2.x;
point1.y = sum2.y;
}
offset1 = point1;
offset1.x += parent1->dx;
offset1.y += parent1->dy;
result1 = offset1;
result1.x += point0.x;
result1.y += point0.y;
sum1 = result1;
point0.x = sum1.x;
point0.y = sum1.y;
}
fn_8007E154();
float v3, v2, v1, sx;
sx = *(float *)(self + 44);
{ char *p1 = *(char **)(self + 0x3c);
if (p1) {
v1 = *(float *)(p1 + 44);
{ char *p2 = *(char **)(p1 + 0x3c);
if (p2) {
v2 = *(float *)(p2 + 44);
{ char *p3 = *(char **)(p2 + 0x3c);
if (p3) {
v3 = *(float *)(p3 + 44);
{ char *p4 = *(char **)(p3 + 0x3c);
if (p4) {
v3 *= fn_801E3300(p4);
} }
v2 *= v3;
} }
v1 *= v2;
} }
sx *= v1;
} }
float scaleY3, scaleY2, scaleY1, sy;
sy = *(float *)(self + 44);
{ char *p1 = *(char **)(self + 0x3c);
if (p1) {
scaleY1 = *(float *)(p1 + 44);
{ char *p2 = *(char **)(p1 + 0x3c);
if (p2) {
scaleY2 = *(float *)(p2 + 44);
{ char *p3 = *(char **)(p2 + 0x3c);
if (p3) {
scaleY3 = *(float *)(p3 + 44);
{ char *p4 = *(char **)(p3 + 0x3c);
if (p4) {
scaleY3 *= fn_801E3300(p4);
} }
scaleY2 *= scaleY3;
} }
scaleY1 *= scaleY2;
} }
sy *= scaleY1;
} }
fn_8007E5C0(point0.x, point0.y, *(short *)(self + 0x26), ((short)(node->pad10[0]-(short)node->ox) >> 1), ((short)(node->pad10[1]-(short)node->oy) >> 1), sx, sy, lbl_804CF8E0);
fn_8007E174(0,(unsigned short)(*(unsigned *)(self+0x38)|2));
float alpha = *(float *)(self + 48);
{ char *p1 = *(char **)(self + 0x3c);
if (p1) {
float v1 = *(float *)(p1 + 48);
{ char *p2 = *(char **)(p1 + 0x3c);
if (p2) {
float v2 = *(float *)(p2 + 48);
{ char *p3 = *(char **)(p2 + 0x3c);
if (p3) {
float v3 = *(float *)(p3 + 48);
{ char *p4 = *(char **)(p3 + 0x3c);
if (p4) {
v3 *= fn_801E33B4(p4);
} }
v2 *= v3;
} }
v1 *= v2;
} }
alpha *= v1;
} }
fn_8007E7DC((unsigned char)(int)(lbl_804CF8E4 * alpha));
float shade = *(float *)(self + 52);
{ char *p1 = *(char **)(self + 0x3c);
if (p1) {
float v1 = *(float *)(p1 + 52);
{ char *p2 = *(char **)(p1 + 0x3c);
if (p2) {
float v2 = *(float *)(p2 + 52);
{ char *p3 = *(char **)(p2 + 0x3c);
if (p3) {
float v3 = *(float *)(p3 + 52);
{ char *p4 = *(char **)(p3 + 0x3c);
if (p4) {
v3 *= fn_801E3468(p4);
} }
v2 *= v3;
} }
v1 *= v2;
} }
shade *= v1;
} }
fn_8007E7E8((unsigned char)(int)(lbl_804CF8E8 * shade));
fn_8007E164();
}
