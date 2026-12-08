#ifndef FE10_NATIVE_FALLBACK_INTRINSICS_H
#define FE10_NATIVE_FALLBACK_INTRINSICS_H

/* CodeWarrior intrinsics used by the replacement sources. */
#define __abs(value) __builtin_abs(value)
#define __fmadds(left, right, addend) __builtin_fmaf((left), (right), (addend))
#define __fmsubs(left, right, subtrahend) __builtin_fmaf((left), (right), -(subtrahend))
#define __fnmsubs(left, right, subtrahend) (-__fmsubs((left), (right), (subtrahend)))

#endif
