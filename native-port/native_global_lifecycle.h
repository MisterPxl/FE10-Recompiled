#ifndef FE10_NATIVE_GLOBAL_LIFECYCLE_H
#define FE10_NATIVE_GLOBAL_LIFECYCLE_H

extern "C" int atexit(void (*)(void));

struct NativeGlobalDestructor {
    NativeGlobalDestructor *next;
    void (*destroy)(void *, int);
    void *object;
};

inline NativeGlobalDestructor *&fe10_global_destructors() {
    static NativeGlobalDestructor *head;
    return head;
}

inline void fe10_destroy_globals() {
    NativeGlobalDestructor *&head = fe10_global_destructors();
    while (head) {
        NativeGlobalDestructor *entry = head;
        head = entry->next;
        entry->destroy(entry->object, -1);
        entry->destroy = 0;
    }
}

inline void fe10_register_global(void *object, void (*destroy)(void *, int),
                                 NativeGlobalDestructor &entry) {
    NativeGlobalDestructor *&head = fe10_global_destructors();
    static const int registered = atexit(fe10_destroy_globals);
    if (registered != 0 || entry.destroy) {
        return;
    }
    entry.next = head;
    entry.destroy = destroy;
    entry.object = object;
    head = &entry;
}

template <typename Object, typename Result, Result (*Destroy)(Object *, int)>
void fe10_global_destructor(void *object, int release) {
    Destroy(static_cast<Object *>(object), release);
}

#endif
