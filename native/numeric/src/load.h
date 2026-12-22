#ifndef PAPILIO_NUMERIC_LOAD_H
#define PAPILIO_NUMERIC_LOAD_H

#include "numeric.h"
#include <string.h>

#define NUM_LOADER(name, type)                                                      \
    static inline type name(const char *data)                                       \
    {                                                                               \
        type value;                                                                 \
        memcpy(&value, data, sizeof(value));                                        \
        return value;                                                               \
    }

NUM_LOADER(num_i8, int8_t)
NUM_LOADER(num_i16, int16_t)
NUM_LOADER(num_i32, int32_t)
NUM_LOADER(num_i64, int64_t)
NUM_LOADER(num_u8, uint8_t)
NUM_LOADER(num_u16, uint16_t)
NUM_LOADER(num_u32, uint32_t)
NUM_LOADER(num_u64, uint64_t)
NUM_LOADER(num_f32, float)
NUM_LOADER(num_f64, double)
#undef NUM_LOADER

#endif
