#include "keys.h"
#include "rows.h"

/* Dispatch the comparison once, before the scan. */
#define WHERE(symbol)                                                        \
    do {                                                                     \
        size_t used = 0;                                                     \
        for (size_t i = 0; i < count; ++i) {                                  \
            const size_t row = wings_row(rows, i);                            \
            if (wings_valid(col, row) && wings_load_i64(col.data, row) symbol value) {         \
                out[used++] = row;                                           \
            }                                                                \
        }                                                                    \
        *len = used;                                                         \
        return WINGS_OK;                                                      \
    } while (0)

WingsStatus wings_where_i64(WingsI64 col, const WingsRows *rows, WingsCmp cmp, int64_t value,
                            size_t *out, size_t *len)
{
    const size_t count = wings_len(col.len, rows);
    switch (cmp) {
        case WINGS_EQ: WHERE(==);
        case WINGS_NE: WHERE(!=);
        case WINGS_LT: WHERE(<);
        case WINGS_LE: WHERE(<=);
        case WINGS_GT: WHERE(>);
        case WINGS_GE: WHERE(>=);
    }
    return WINGS_INVALID;
}

#undef WHERE
#define WHERE(symbol)                                                        \
    do {                                                                     \
        size_t used = 0;                                                     \
        for (size_t i = 0; i < count; ++i) {                                  \
            const size_t id = wings_row(rows, i);                             \
            if (wings_key_cmp(keys, id, needle, row, NULL) symbol 0) {        \
                out[used++] = id;                                            \
            }                                                                \
        }                                                                    \
        *len = used;                                                         \
        return WINGS_OK;                                                      \
    } while (0)

WingsStatus wings_where_keys(WingsKeys keys, const WingsRows *rows, WingsCmp cmp,
                             WingsKeys needle, size_t row, size_t *out, size_t *len)
{
    if (!wings_keys_match(keys, needle) || row >= needle.len) {
        return WINGS_INVALID;
    }
    const size_t count = wings_len(keys.len, rows);
    switch (cmp) {
        case WINGS_EQ: WHERE(==);
        case WINGS_NE: WHERE(!=);
        case WINGS_LT: WHERE(<);
        case WINGS_LE: WHERE(<=);
        case WINGS_GT: WHERE(>);
        case WINGS_GE: WHERE(>=);
    }
    return WINGS_INVALID;
}

size_t wings_where_null(WingsColumn col, size_t count, const WingsRows *rows,
                        bool missing, size_t *out)
{
    const size_t n = wings_len(count, rows);
    size_t used = 0;
    for (size_t i = 0; i < n; ++i) {
        const size_t row = wings_row(rows, i);
        if (wings_bit_valid(col.valid, row) != missing) {
            out[used++] = row;
        }
    }
    return used;
}

WingsStatus wings_contains(WingsKeys keys, const WingsRows *rows, WingsKeys needle,
                           size_t row, bool *out)
{
    if (!wings_keys_match(keys, needle) || row >= needle.len) {
        return WINGS_INVALID;
    }
    const size_t n = wings_len(keys.len, rows);
    for (size_t i = 0; i < n; ++i) {
        if (!wings_key_cmp(keys, wings_row(rows, i), needle, row, NULL)) {
            *out = true;
            return WINGS_OK;
        }
    }
    *out = false;
    return WINGS_OK;
}

WingsStatus wings_sequence_equal(WingsKeys left, const WingsRows *left_rows,
                                 WingsKeys right, const WingsRows *right_rows, bool *out)
{
    if (!wings_keys_match(left, right)) {
        return WINGS_INVALID;
    }
    const size_t n = wings_len(left.len, left_rows);
    if (n != wings_len(right.len, right_rows)) {
        *out = false;
        return WINGS_OK;
    }
    for (size_t i = 0; i < n; ++i) {
        if (wings_key_cmp(left, wings_row(left_rows, i), right, wings_row(right_rows, i), NULL)) {
            *out = false;
            return WINGS_OK;
        }
    }
    *out = true;
    return WINGS_OK;
}
