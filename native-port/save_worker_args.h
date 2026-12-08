#ifndef FE10_NATIVE_SAVE_WORKER_ARGS_H
#define FE10_NATIVE_SAVE_WORKER_ARGS_H

typedef struct Fe10SaveWorkerArgs {
    signed char slot;
    signed char copy_slot;
    unsigned char options;
    void *input;
    void *destination;
    int *status;
} Fe10SaveWorkerArgs;

#ifdef __cplusplus
extern "C" {
#endif

void fn_8024B450(int *status, void *parent);
void fn_8024B6D4(unsigned char slot, unsigned char options, void *input, void *parent);
void fn_8024B978(unsigned char slot, void *destination, void *parent);
void fn_8024BB8C(unsigned char slot, void *destination, void *parent);
void *fe10_file_menu_save_blob(void);

#ifdef __cplusplus
}
#endif

#endif
