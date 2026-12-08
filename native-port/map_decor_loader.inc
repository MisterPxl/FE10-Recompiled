/* Native reader for the original big-endian map decor stream. */
extern unsigned char fn_80109A18(unsigned char **);
extern unsigned short fn_80109A2C(unsigned char **);
extern unsigned int fn_80109A50(unsigned char **);
extern unsigned int fn_80109A88(unsigned char **);
extern float fn_80109AD0(unsigned char **);
extern char *fn_8017F37C(const char *, const char *, const char *);
extern int fn_8023F838(const char *);
extern void *fn_8001D3B4(const char *);
extern struct GModel *fn_8000EB68(void *);
extern struct GMatSet *fn_80017F10(void *);
extern void fn_80006E94(GActor *);
extern void fn_80006F20(GActor *);
extern void fn_80007ABC(GActor *, int);
extern void fn_80008F6C(GActor *, const char *);
extern const char lbl_8036E9AC[0x3c];

unsigned char *fn_801C9FC4(MapGroup *group, unsigned char *stream, const char *path)
{
    group->xA0 = fn_80109AD0(&stream);
    group->xA4 = fn_80109AD0(&stream);
    group->xA8 = fn_80109AD0(&stream);
    group->xAC = fn_80109AD0(&stream);
    group->xB0 = fn_80109AD0(&stream);
    group->xB4 = fn_80109AD0(&stream);
    group->flags = fn_80109A50(&stream);
    group->name = fe10_p32(fn_80109A88(&stream));
    group->xBC = fn_80109A18(&stream);
    group->xBD = fn_80109A18(&stream);
    fn_80109A2C(&stream);

    GActor *actor = &group->actor;
    const char *name = group->name;
    const char *suffixes = lbl_8036E9AC;
    fn_80006E94(actor);
    actor->model = fn_8000EB68(fn_8017F37C(path, name, suffixes));
    actor->x48 = (struct GRes48 *)fn_80017F10(fn_8017F37C(path, name, suffixes + 3));
    if (fn_8023F838(fn_8017F37C(path, suffixes + 7, suffixes + 0xF))) {
        actor->x4C = fn_8001D3B4(fn_8017F37C(path, suffixes + 7, suffixes + 0xF));
    }
    if (group->flags & 0x200) {
        fn_80008F6C(actor, fn_8017F37C(path, name, suffixes + 0x14));
    }
    fn_80006F20(actor);
    fn_80007ABC(actor, 1);
    return stream;
}
