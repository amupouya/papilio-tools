#include "load.h"

#include <float.h>
#include <math.h>

static int read_bool(const char *value) { return *value != 0; }

#define COPY_TO(T, read, Result, valid)                                             \
    for (ptrdiff_t i = 0; i < view->length; ++i) {                                  \
        const T x = read(view->data + i * view->stride);                            \
        if (!(valid)) { return -1; }                                                \
        const Result value = (Result)x;                                             \
        memcpy(out + i * (ptrdiff_t)sizeof(value), &value, sizeof(value));          \
    }                                                                               \
    return 0

#define PART_SIGNED(read, to)                                                       \
    switch (to) {                                                                   \
        case 'b': COPY_TO(int64_t, read, int8_t, x >= INT8_MIN && x <= INT8_MAX);   \
        case 'h': COPY_TO(int64_t, read, int16_t, x >= INT16_MIN && x <= INT16_MAX);\
        case 'i': COPY_TO(int64_t, read, int32_t, x >= INT32_MIN && x <= INT32_MAX);\
        case 'q': COPY_TO(int64_t, read, int64_t, 1);                               \
        case 'B': COPY_TO(int64_t, read, uint8_t, x >= 0 && x <= UINT8_MAX);        \
        case 'H': COPY_TO(int64_t, read, uint16_t, x >= 0 && x <= UINT16_MAX);      \
        case 'I': COPY_TO(int64_t, read, uint32_t, x >= 0 && x <= UINT32_MAX);      \
        case 'Q': COPY_TO(int64_t, read, uint64_t, x >= 0);                         \
        case 'f': COPY_TO(int64_t, read, float, 1);                                 \
        case 'd': COPY_TO(int64_t, read, double, 1);                                \
        default: break;                                                             \
    }

#define PART_UNSIGNED(read, to)                                                     \
    switch (to) {                                                                   \
        case 'b': COPY_TO(uint64_t, read, int8_t, x <= INT8_MAX);                   \
        case 'h': COPY_TO(uint64_t, read, int16_t, x <= INT16_MAX);                 \
        case 'i': COPY_TO(uint64_t, read, int32_t, x <= INT32_MAX);                 \
        case 'q': COPY_TO(uint64_t, read, int64_t, x <= INT64_MAX);                 \
        case 'B': COPY_TO(uint64_t, read, uint8_t, x <= UINT8_MAX);                 \
        case 'H': COPY_TO(uint64_t, read, uint16_t, x <= UINT16_MAX);               \
        case 'I': COPY_TO(uint64_t, read, uint32_t, x <= UINT32_MAX);               \
        case 'Q': COPY_TO(uint64_t, read, uint64_t, 1);                             \
        case 'f': COPY_TO(uint64_t, read, float, 1);                                \
        case 'd': COPY_TO(uint64_t, read, double, 1);                               \
        default: break;                                                             \
    }

#define PART_REAL(T, read, to)                                                      \
    switch (to) {                                                                   \
        case 'b': COPY_TO(T, read, int8_t, x > -129.0 && x < 128.0);                \
        case 'h': COPY_TO(T, read, int16_t, x > -32769.0 && x < 32768.0);           \
        case 'i': COPY_TO(T, read, int32_t, (double)x > -2147483649.0 &&            \
                                             (double)x < 2147483648.0);             \
        case 'q': COPY_TO(T, read, int64_t, (double)x >= -0x1p63 &&                 \
                                             (double)x < 0x1p63);                   \
        case 'B': COPY_TO(T, read, uint8_t, x > -1.0 && x < 0x1p8);                 \
        case 'H': COPY_TO(T, read, uint16_t, x > -1.0 && x < 0x1p16);               \
        case 'I': COPY_TO(T, read, uint32_t, x > -1.0 && x < 0x1p32);               \
        case 'Q': COPY_TO(T, read, uint64_t, x > -1.0 && x < 0x1p64);               \
        case 'f': COPY_TO(T, read, float, !isfinite(x) || fabs(x) <= FLT_MAX);      \
        case 'd': COPY_TO(T, read, double, 1);                                      \
        default: break;                                                             \
    }

#define TO_BOOL(read)                                                               \
    for (ptrdiff_t i = 0; i < view->length; ++i) {                                  \
        out[i] = read(view->data + i * view->stride) != 0;                          \
    }                                                                               \
    return 0

int num_cast_values(const NumView *view, char from, char to, char *out)
{
    if (to == '?') {
        switch (from) {
            case '?': TO_BOOL(read_bool);
            case 'b': TO_BOOL(num_i8);
            case 'h': TO_BOOL(num_i16);
            case 'i': TO_BOOL(num_i32);
            case 'q': TO_BOOL(num_i64);
            case 'B': TO_BOOL(num_u8);
            case 'H': TO_BOOL(num_u16);
            case 'I': TO_BOOL(num_u32);
            case 'Q': TO_BOOL(num_u64);
            case 'f': TO_BOOL(num_f32);
            case 'd': TO_BOOL(num_f64);
        }
    }
    switch (from) {
        case '?': PART_SIGNED(read_bool, to); break;
        case 'b': PART_SIGNED(num_i8, to); break;
        case 'h': PART_SIGNED(num_i16, to); break;
        case 'i': PART_SIGNED(num_i32, to); break;
        case 'q': PART_SIGNED(num_i64, to); break;
        case 'B': PART_UNSIGNED(num_u8, to); break;
        case 'H': PART_UNSIGNED(num_u16, to); break;
        case 'I': PART_UNSIGNED(num_u32, to); break;
        case 'Q': PART_UNSIGNED(num_u64, to); break;
        case 'f': PART_REAL(float, num_f32, to); break;
        case 'd': PART_REAL(double, num_f64, to); break;
    }
    return -1;
}
