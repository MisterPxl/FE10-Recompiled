#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
extern unsigned char lbl_8037336C[148];
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
extern const char *lbl_803922E8[71][2];
int fn_80291188(const char *, const char *);
typedef struct FE8RelianceEntry {
    signed char id;
    unsigned char pad01[0x13];
    unsigned char partnerIds[8];
    unsigned char ranks[8];
} FE8RelianceEntry;
typedef struct FE8RelianceHeader {
    int coins;
    int count;
} FE8RelianceHeader;
typedef struct FE8RelianceTable {
    FE8RelianceHeader *header;
    FE8RelianceEntry *entries;
} FE8RelianceTable;
static inline FE8RelianceEntry *FE8Reliance_FindEntry(FE8RelianceTable *table, int id)
{
    int i;
    for (i = 0; i < table->header->count; i++) {
        FE8RelianceEntry *entry = &table->entries[i];
        if (entry->id == id) return entry;
    }
    return 0;
}
static inline const char *FE8Reliance_FindName(const char *name)
{
    int i;
    for (i = 0; i < 71; i++) {
        if (fn_80291188(name, lbl_803922E8[i][0]) == 0) {
            return lbl_803922E8[i][1] ? lbl_803922E8[i][1] : lbl_803922E8[i][0];
        }
    }
    return 0;
}
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
void *fn_8010B1D8(const char *);
void *fn_8024BC94();
#pragma cplusplus on
#pragma cplusplus reset
int fn_80291188(const char *, const char *);
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma scheduling on
#pragma optimization_level 4
#pragma peephole on
#pragma fp_contract on
#pragma pop
void *fn_8025F1D4(void *ptr, int destroy);
#pragma dont_inline on
#pragma dont_inline reset
#pragma push
#pragma scheduling off
#pragma pop
#pragma dont_inline fn_8025F1D4
#pragma push
#pragma use_lmw_stmw on
#pragma pop
void *fn_8024BC94(void);
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma optimization_level 4
#pragma scheduling on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma global_optimizer off
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma cplusplus on
#pragma cplusplus reset
void *fn_8024BC94();
#pragma push
#pragma scheduling 750
#pragma pop
#pragma push
#pragma global_optimizer off
#pragma use_lmw_stmw on
#pragma pop
#pragma push
#pragma use_lmw_stmw on
#pragma pop
#pragma cplusplus on
#pragma cplusplus reset
#pragma push
#pragma global_optimizer off
#pragma pop
#pragma push
#pragma opt_common_subs off
#pragma pop
#pragma cplusplus on
#pragma use_lmw_stmw on
#pragma scheduling 750
#pragma use_lmw_stmw reset
#pragma cplusplus reset
#pragma cplusplus on
extern unsigned char lbl_8037336C[148] __asm__("lbl_8037336C");
#pragma use_lmw_stmw reset
#pragma cplusplus reset
#pragma cplusplus reset
#pragma push
#pragma scheduling 750
#pragma cplusplus on
#pragma use_lmw_stmw on
#pragma cplusplus reset
#pragma cplusplus on
#pragma use_lmw_stmw on
#pragma use_lmw_stmw reset
#pragma cplusplus reset
#pragma pop
unsigned int fn_8010599C(unsigned char);
void fn_80105704(void *);
int fn_80105260(void *, const void *);
void fn_802452B4(void *, const char *);
void fn_80119BB4(void *, void *, signed char);
void fn_801130D4(void *, void *, unsigned char, unsigned char);
int fn_80290D04(char *, unsigned long, const char *, ...);
extern int lbl_804CB80C, lbl_804CB800;
#pragma push
#pragma use_lmw_stmw on

extern "C" void fn_8026D0F8(FE8RelianceTable *table)
{
    void *coinList;
    int coinCount;
    const char *coinStrings;
    int coin;
    unsigned int offset;
    int isLargo;
    FE8RelianceEntry *entry;
    const char *firstName;
    const char *secondName;
    int count;
    const char *name;
    unsigned int namePrefix;
    const char *partnerName;
    int i;
    int slot;

    coinList = (void *)fn_8010599C(3);

    fn_80105704(coinList);
    coinCount = table->header->coins;
    coinStrings = (const char *)lbl_8037336C;
    for (coin = 0; coin < coinCount; coin++) {
        fn_80105260(coinList, coinStrings + 0x38);
    }

    lbl_804CB80C = 0;
    lbl_804CB800 = 0;
    count = table->header->count;
    for (i = 0, offset = 0; i < count; offset += sizeof(*entry), i++) {
        entry = (FE8RelianceEntry *)((unsigned char *)table->entries + offset);
        name = lbl_803922E8[entry->id][0];
        namePrefix = *(const unsigned int *)name;

        for (slot = 0; slot < 8; slot++) {
            int partnerId;
            unsigned char rank = entry->ranks[slot];
            FE8RelianceEntry *partner;
            char flag[64];
            char firstPid[64];
            char secondPid[64];
            void *first;
            void *second;

            if (rank == 0) continue;
            partnerId = entry->partnerIds[slot];
            if (partnerId == 0) continue;

            partner = FE8Reliance_FindEntry(table, partnerId);
            if (partner == 0) continue;

            partnerName = lbl_803922E8[partner->id][0];
            if (namePrefix > *(const unsigned int *)partnerName) continue;

            if (rank >= 1) {
                fn_80290D04(flag, sizeof(flag), (const char *)&lbl_8037336C[0x41], name, partnerName);
                fn_802452B4(fn_8024BC94(), flag);
            }
            if (entry->ranks[slot] >= 2) {
                fn_80290D04(flag, sizeof(flag), (const char *)&lbl_8037336C[0x4F], name, partnerName);
                fn_802452B4(fn_8024BC94(), flag);
            }
            if (entry->ranks[slot] >= 3) {
                fn_80290D04(flag, sizeof(flag), (const char *)&lbl_8037336C[0x5D], name, partnerName);
                fn_802452B4(fn_8024BC94(), flag);
            }

            isLargo = 1;
            if (fn_80291188(name, (const char *)&lbl_8037336C[0x6B]) != 0 && fn_80291188(partnerName, (const char *)&lbl_8037336C[0x6B]) != 0) {
                isLargo = 0;
            }
            firstName = FE8Reliance_FindName(name);
            secondName = FE8Reliance_FindName(partnerName);

            if (firstName == 0 || secondName == 0) continue;
            fn_80290D04(firstPid, sizeof(firstPid), (const char *)&lbl_8037336C[0x71], firstName);
            fn_80290D04(secondPid, sizeof(secondPid), (const char *)&lbl_8037336C[0x71], secondName);
            first = fn_8010B1D8(firstPid);
            second = fn_8010B1D8(secondPid);
            if (first == 0 || second == 0) continue;
            fn_80119BB4(first, second, entry->ranks[slot]);
            if (!isLargo && entry->ranks[slot] >= 3) {
                fn_801130D4(first, second, 1, 5);
            }
        }
    }
}
