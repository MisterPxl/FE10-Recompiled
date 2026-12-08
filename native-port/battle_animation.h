#ifndef FE10_NATIVE_BATTLE_ANIMATION_H
#define FE10_NATIVE_BATTLE_ANIMATION_H

#include "proc_layout.h"

/* Native forms of the process payloads identified by scripts 8038224C,
 * 80382580 (character), 803824E0 (picture), and 80382688 (title). */
typedef struct BattleAnimationVec {
    float x, y, z;
} BattleAnimationVec;

typedef struct BattleAnimationRotation {
    float x, y, z, w;
} BattleAnimationRotation;

typedef struct BattleAnimationEntry {
    unsigned char pad[8];
    unsigned short flags;
} BattleAnimationEntry;

#define FE10_BATTLE_CHARACTER_WITH_ROTATION(Model, Effect, Data, State, Peer, Blend, Vector, Rotation) \
    unsigned char header[FE10_PROC_PAYLOAD_OFFSET]; \
    union { Model *mdl; Model *m30; }; \
    void *m34, *m38; \
    union { Effect *e[2]; Effect *m3c[2]; }; \
    Vector m44; \
    union { unsigned int flags, m50; }; \
    signed char m54, m55; \
    unsigned char m56; \
    signed char m57; \
    short m58, m5a, m5c; \
    signed char m5e; \
    unsigned char m5f, m60, m61, pad62[6]; \
    Rotation m68; \
    union { Data *data; Data *m78; }; \
    State *m7c; \
    union { Peer *m80; Peer *m80x; }; \
    float m84, m88; \
    Blend *m8c, *m90, *m94; \
    void *m98

#define FE10_BATTLE_CHARACTER_FIELDS(Model, Effect, Data, State, Peer, Blend, Vector) \
    FE10_BATTLE_CHARACTER_WITH_ROTATION(Model, Effect, Data, State, Peer, Blend, Vector, BattleAnimationRotation)

typedef struct BattleAnimationCharacter {
    FE10_BATTLE_CHARACTER_FIELDS(void, void, void, BattleAnimationEntry,
                                 struct BattleAnimationCharacter, void, BattleAnimationVec);
} BattleAnimationCharacter;

#define FE10_BATTLE_EVENT_FIELDS(Model, Resource, Vector) \
    unsigned char header[FE10_PROC_PAYLOAD_OFFSET]; \
    unsigned char m30, m31, m32, m33, m34; \
    unsigned char pad35[3]; \
    Vector m38; \
    float m44, m48; \
    unsigned char m4c, m4d, m4e, pad4f; \
    Model *m50; \
    Resource *m54; \
    void *m58

typedef struct BattleAnimationEvent {
    FE10_BATTLE_EVENT_FIELDS(void, void, BattleAnimationVec);
} BattleAnimationEvent;

#define FE10_BATTLE_PICTURE_FIELDS(Model, Child) \
    unsigned char header[FE10_PROC_PAYLOAD_OFFSET]; \
    unsigned char m30; \
    unsigned char pad31[3]; \
    float m34; \
    void *m38; \
    Model *m3c; \
    Child *m40; \
    void *m44

typedef struct BattleAnimationPicture {
    FE10_BATTLE_PICTURE_FIELDS(void, void);
} BattleAnimationPicture;

#define FE10_BATTLE_TITLE_FIELDS(Unit, Item) \
    unsigned char header[FE10_PROC_PAYLOAD_OFFSET]; \
    short x, y, m34; \
    unsigned char m36, m37, m38, m39; \
    short m3a, m3c; \
    unsigned char pad3e[2]; \
    float m40; \
    unsigned char m44, pad45[3]; \
    Unit *m48; \
    unsigned char m4c, pad4d[3]; \
    union { short m50, from; }; \
    union { short m52, to; }; \
    union { unsigned int m54, elapsed; }; \
    union { unsigned int m58, duration; }; \
    short m5c; \
    unsigned char pad5e[2]; \
    Item *m60; \
    void *m64

typedef struct BattleAnimationTitle {
    FE10_BATTLE_TITLE_FIELDS(void, void);
} BattleAnimationTitle;

typedef struct BattleAnimationStatusTitle {
    unsigned char header[FE10_PROC_PAYLOAD_OFFSET];
    short x, y, m34;
    unsigned char m36, m37, m38, pad39[3];
    char *m3c;
    void *m40;
} BattleAnimationStatusTitle;

#define FE10_BATTLE_CONTROLLER_FIELDS(Event, Picture, Character, Body, Status, Title, Hud, Script) \
    unsigned char header[FE10_PROC_PAYLOAD_OFFSET]; \
    Event *m30; \
    Picture *m34, *m38; \
    union { Character *ch[2]; Character *e[2]; }; \
    Body *m44; \
    int m48; \
    unsigned char m4c, m4d, m4e, m4f; \
    int m50; \
    Status *m54[2]; \
    union { Title *q[2]; Title *m5c[2]; }; \
    Hud *m64; \
    signed char m68, m69; \
    unsigned char m6a, m6b, m6c, pad6d[3]; \
    Character *m70, *m74; \
    signed char m78; \
    unsigned char m79; \
    signed char m7a; \
    unsigned char m7b; \
    unsigned short m7c; \
    short m7e; \
    unsigned char m80, m81, m82, m83, m84, m85, pad86[2]; \
    Script *m88; \
    void *m8c[2]; \
    int m94

typedef struct BattleAnimation {
    FE10_BATTLE_CONTROLLER_FIELDS(BattleAnimationEvent, BattleAnimationPicture,
                                  BattleAnimationCharacter, void, void,
                                  BattleAnimationTitle, void, void);
} BattleAnimation;

typedef struct BattleAnimationTransition {
    unsigned char header_before_parent[FE10_PROC_PARENT_OFFSET];
    BattleAnimation *parent;
    unsigned char header_after_parent[FE10_PROC_PAYLOAD_OFFSET - 7 * sizeof(void*)];
    int mode;
    unsigned short key;
} BattleAnimationTransition;

#endif
