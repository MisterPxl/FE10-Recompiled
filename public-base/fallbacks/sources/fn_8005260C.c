#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
extern unsigned char lbl_803CAB38[];
extern unsigned char lbl_803CAB38[];
extern unsigned char lbl_804CB3F8;
extern void *fn_80062A9C(void *, unsigned int);
extern unsigned char *fn_800CD204(int);
extern void fn_80080508(unsigned char *);
#pragma cplusplus on
#pragma cplusplus reset

void fn_8005260C(void *p) {
 unsigned char *q, *s, color[4]; unsigned int id, n=3; void *base=lbl_803CAB38;
 if (lbl_804CB3F8 == 0x33) n=0;
 q=fn_80062A9C(base,n);
 if (q) { id=q[4]; if (id == (unsigned char)(*(int (**)(void *))(*(char **)p + 0x58))(p)) {
 n=6; if (lbl_804CB3F8 == 0x33) n=7;
 s=fn_800CD204(n); color[0]=s[0]; color[1]=s[1]; color[2]=s[2]; color[3]=s[3]; fn_80080508(color);
 } }
}
