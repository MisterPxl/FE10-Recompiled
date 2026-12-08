#pragma cplusplus on
#pragma cplusplus reset
typedef struct { void *ptr; unsigned char type, flags, pad[2]; } FE10Entry18CE4;
static inline FE10Entry18CE4 *FE10FindEntryB918(void *target, FE10Entry18CE4 *entries) {
 FE10Entry18CE4 *entry;
 int i;
 if (!target) return 0;
 entry = entries;
 for (i=0;i<18;entry++,i++) { if (entry && entry->ptr && entry->ptr==target) return entry; }
 return 0;
}
static inline FE10Entry18CE4 *FE10FindFreeEntry(FE10Entry18CE4 *entries) {
 int i;
 for (i=0;i<18;i++) { if (!entries[i].ptr) return &entries[i]; }
 return 0;
}
typedef struct { unsigned int id; unsigned char type, flags, pad[2]; } FE10EntrySourceB918;
static inline void FE10StoreEntryB918(FE10Entry18CE4 *entries, FE10Entry18CE4 *src) {
 FE10Entry18CE4 *dst;
 dst = FE10FindEntryB918(src->ptr, entries);
 if (!dst) dst = FE10FindFreeEntry(entries);
 ((FE10EntrySourceB918 *)dst)->id = ((FE10EntrySourceB918 *)src)->id;
 dst->type = src->type;
 dst->flags = src->flags;
}
static inline void init_entry_18CE4(FE10Entry18CE4 *entry, unsigned char *ptr) { entry->ptr=ptr; entry->type=2; entry->flags=0; if (ptr) entry->flags |= ptr[0x20]==0; }
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma optimization_level 1
#pragma pop
#pragma global_optimizer reset
#pragma scheduling reset
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma scheduling reset
#pragma cplusplus off
#pragma scheduling reset
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma use_lmw_stmw on
#pragma pop
#pragma use_lmw_stmw on
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma optimize_for_size off
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma scheduling on
#pragma scheduling on
#pragma scheduling reset
void fn_8011BD2C(unsigned char *, unsigned char *, void *);

void fn_8011A36C(void *list)
{
    FE10Entry18CE4 *entries = list;
    FE10Entry18CE4 saved[18], *entry, *dst;
    int i, used;
    unsigned char count = 0;
    unsigned char compare = 0;
    entry = saved;
    do {
        init_entry_18CE4(entry, 0);
    } while (++entry < saved + 18);
    used = 0;
    for (i=0,entry=entries; i<18; ++i,++entry)
        if (entry && entry->ptr) ++count;
    if (count <= 1) return;
    for (i=0,entry=entries; i<18; ++i,++entry) {
        if (entry && entry->ptr && entry->type == 2) {
            dst = &saved[used++];
            dst->ptr=entry->ptr;
            dst->type=entry->type;
            dst->flags=entry->flags;
            entry->ptr = 0;
        }
    }
    count = 0;
    for (i=0,entry=entries; i<18; ++i,++entry)
        if (entry && entry->ptr) ++count;
    if (count) fn_8011BD2C((unsigned char *)entries,(unsigned char *)(entries+18),&compare);
    for (i=0; i<used; ++i)
        FE10StoreEntryB918(entries,&saved[i]);
}
