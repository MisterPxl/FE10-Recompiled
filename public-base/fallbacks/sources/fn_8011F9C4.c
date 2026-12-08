#include <string.h>
typedef struct { unsigned char v[8]; } StatRow8011F984;
unsigned char fn_80126BA4(char *);
#pragma cplusplus on
#pragma cplusplus reset
extern char lbl_80369010[120];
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
void *fn_80077064(void *);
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
#pragma push
#pragma use_lmw_stmw on
#pragma dont_inline on
#pragma scheduling on
#pragma global_optimizer off
#pragma push
#pragma use_lmw_stmw on
#pragma dont_inline on
#pragma scheduling on
#pragma global_optimizer off
#pragma pop
#pragma pop
#pragma scheduling on
#pragma scheduling reset
extern int fn_80109A2C(unsigned char **);
#pragma push
#pragma use_lmw_stmw on
#pragma dont_inline on
#pragma pop
#pragma push
#pragma dont_inline on
#pragma pop
#pragma push
#pragma scheduling 750
#pragma pop
#pragma scheduling on
#pragma push
#pragma use_lmw_stmw on
#pragma global_optimizer off
#pragma pop
#pragma scheduling reset
#pragma push
#pragma use_lmw_stmw on

int fn_8011F9C4(char *self)
{
    unsigned char *entry = 0;
    const char *name = **(const char ***)(self + 0xec);
    signed char *info = *(signed char **)(self + 0xf4);
    if (info[8] == 1) goto found;
    {
        unsigned char *cursor = fn_80077064(lbl_80369010 + 0x1d);
        if (cursor) {
            int raw = fn_80109A2C(&cursor);
            unsigned short count;
            int i;
            fn_80109A2C(&cursor);
            entry = cursor;
            count = raw;
            for (i = 0; i < count; i++, entry += 0xc) {
                if (!strcmp(name, *(const char **)entry)) goto found;
            }
        }
        entry = 0;
    }
found:
    if (entry) {
        int lvl = fn_80126BA4(self);
        int d = lvl - entry[4];
        int diff = entry[5] - entry[4];
        StatRow8011F984 *rows = *(StatRow8011F984 **)(entry + 8);
#define STAT(k) rows[(unsigned char)(d > (unsigned char)diff ? (unsigned char)diff : d)].v[k] - ((signed char)(*(unsigned char **)(self + 0xec))[0x22 + k] + (signed char)(*(unsigned char **)(self + 0xf0))[0xfc + k])
        int s0 = STAT(0), s1 = STAT(1), s2 = STAT(2), s3 = STAT(3), s4 = STAT(4), s5 = STAT(5), s6 = STAT(6), s7 = STAT(7);
        self[0x119] = s0;
        self[0x11a] = s1;
        self[0x11b] = s2;
        self[0x11c] = s3;
        self[0x11d] = s4;
        self[0x11e] = s5;
        self[0x11f] = s6;
        self[0x120] = s7;
        return 1;
    }
    return 0;
}
