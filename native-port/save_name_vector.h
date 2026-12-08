#ifndef FE10_NATIVE_SAVE_NAME_VECTOR_H
#define FE10_NATIVE_SAVE_NAME_VECTOR_H

/* In-memory table of pointers into a save stream. The stream stores the names as bytes. */
typedef struct Fe10SaveNameVector {
    char **data;
    unsigned int size;
    unsigned int cap;
} Fe10SaveNameVector;

#endif
