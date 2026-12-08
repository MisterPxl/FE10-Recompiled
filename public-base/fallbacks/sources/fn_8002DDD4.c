extern unsigned char lbl_803C8E80[5704], lbl_803C8E70[16], lbl_80379438[16];
void fn_80111B34(void *);
void fn_80111C24(void *);
void fn_80129150(void *);
void fn_8002E3D4(void *);
void fn_8002E26C(void *);
void fn_8028BFD8(void *, void (*)(void *), void (*)(void *), unsigned, unsigned);
void __register_global_object(void *, void (*)(void *), void *);
static inline void initSlot(unsigned char *slot, unsigned char *item)
{
    *(unsigned char **)slot = item;
    slot[4] = 2;
    slot[5] = 0;
    item=*(unsigned char **)slot;
    if (item) {
        unsigned int empty = item[0x20] == 0;
        slot[5] = empty | slot[5];
    }
}
static inline void initGroup(unsigned char *p)
{
    unsigned char *slot;
    *(short *)p = 0;
    *(int *)(p+0x108) = *(int *)(p+0x10c) = 0;
    p[0x119] = p[0x11a] = p[0x11b] = p[0x11c] = p[0x11d] = p[0x11e] = p[0x11f] = p[0x120] = 0;
    p[0x121] = p[0x122] = p[0x123] = p[0x124] = p[0x125] = p[0x126] = p[0x127] = p[0x128] = 0;
    slot=p+0x12c;
    do {
        initSlot(slot,0);
        slot+=8;
    } while (slot<p+0x1bc);
    fn_8028BFD8(p+0x1bc,fn_80111B34,fn_80111C24,0x28,7);
    *(short *)(p+0x382)=0;
    *(void **)(p+0x2ec)=lbl_80379438;
    *(void **)(p+0x348)=lbl_80379438;
    *(void **)(p+0x358)=lbl_80379438;
    *(void **)(p+0x368)=lbl_80379438;
    *(short *)(p+0x384)=0;
    *(short *)(p+0x386)=0;
    *(short *)(p+0x388)=0;
    *(short *)(p+0x38a)=0;
    *(short *)(p+0x38c)=0;
    p[0x38e]=0;
    p[0x38f]=0;
    fn_80129150(p+0x3c4);
    fn_80111B34(p+0x3f4);
    fn_80111B34(p+0x41c);
    *(short *)(p+0x45e)=0;
    p[0x493] = p[0x494] = p[0x495] = p[0x496] = p[0x497] = p[0x498] = p[0x499] = p[0x49a] = 0;
    fn_8002E3D4(p);
}

void fn_8002DDD4(void)
{
  unsigned char *new_var3;
  unsigned char *groups = lbl_803C8E80;
  volatile unsigned int new_var;
  int *new_var2;
  *((int *) (groups + 0x15ec)) = 0;
  new_var3 = (0, groups);
  initGroup(new_var3);
  {
    unsigned char *group = new_var3 + 0x4a0;
    initGroup(group);
  }
  {
    unsigned char *group = new_var3 + 0x940;
    initGroup(group);
  }
  new_var = (*new_var2 = 0);
  new_var2 = (int *) (new_var3 + 0x15ec);
  __register_global_object(lbl_803C8E80, fn_8002E26C, lbl_803C8E70);
}
