#ifndef PAPILIO_WINGS_ROWS_H
#define PAPILIO_WINGS_ROWS_H

#include "wings.h"

#include <string.h>

static inline size_t wings_len(size_t len, const WingsRows *rows)
{
    return rows ? rows->len : len;
}

static inline size_t wings_row(const WingsRows *rows, size_t position)
{
    if (rows && rows->ids) {
        size_t row;
        memcpy(&row, (const uint8_t *)rows->ids + position * sizeof(row), sizeof(row));
        return row;
    }
    return position;
}

/* Exporters may use different but binary-compatible C types for the same
   buffer format, so loads use the object representation rather than aliasing. */
#define WINGS_LOAD(name, T)                                                   \
    static inline T wings_load_##name(const void *data, size_t row)            \
    {                                                                        \
        T value;                                                             \
        memcpy(&value, (const uint8_t *)data + row * sizeof(value),             \
               sizeof(value));                                               \
        return value;                                                        \
    }

WINGS_LOAD(i64, int64_t)
WINGS_LOAD(u64, uint64_t)
WINGS_LOAD(f64, double)
WINGS_LOAD(size, size_t)
#undef WINGS_LOAD

static inline bool wings_bit_valid(const uint8_t *valid, size_t row)
{
    return !valid || (valid[row / 8] & (1u << (row % 8))) != 0;
}

static inline bool wings_valid(WingsI64 col, size_t row)
{
    return wings_bit_valid(col.valid, row);
}

static inline size_t wings_bitmap_size(size_t len)
{
    return len / 8 + (len % 8 != 0);
}

#endif
