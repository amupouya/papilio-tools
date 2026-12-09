#include "keys.h"
#include "rows.h"

#include <math.h>
#include <string.h>

static int cmp_bytes(WingsColumn a, size_t i, WingsColumn b, size_t j)
{
    const size_t al = wings_load_size(a.offsets, i + 1) - wings_load_size(a.offsets, i);
    const size_t bl = wings_load_size(b.offsets, j + 1) - wings_load_size(b.offsets, j);
    const size_t width = al < bl ? al : bl;
    if (width) {
        const uint8_t *ad = a.data, *bd = b.data;
        const int cmp = memcmp(ad + wings_load_size(a.offsets, i), bd + wings_load_size(b.offsets, j), width);
        if (cmp) {
            return (cmp > 0) - (cmp < 0);
        }
    }
    return (al > bl) - (al < bl);
}

#define CMP_VALUE(kind, T)                                                         \
    do {                                                                     \
        const T left = wings_load_##kind(a.data, i), right = wings_load_##kind(b.data, j);                              \
        return (left > right) - (left < right);                   \
    } while (0)

static int cmp_value(WingsColumn a, size_t i, WingsColumn b, size_t j)
{
    switch (a.type) {
        case WINGS_I64: CMP_VALUE(i64, int64_t);
        case WINGS_U64: CMP_VALUE(u64, uint64_t);
        case WINGS_F64: {
            const double x = wings_load_f64(a.data, i), y = wings_load_f64(b.data, j);
            const bool xn = isnan(x), yn = isnan(y);
            if (xn || yn) {
                return (int)yn - (int)xn;
            }
            return (x > y) - (x < y);
        }
        case WINGS_BYTES: return cmp_bytes(a, i, b, j);
    }
    return 0;
}

bool wings_keys_valid(WingsKeys keys)
{
    if (!keys.width || !keys.cols) {
        return false;
    }
    for (size_t i = 0; i < keys.width; ++i) {
        if ((unsigned)keys.cols[i].type > WINGS_BYTES ||
            (keys.len && keys.cols[i].type == WINGS_BYTES && !keys.cols[i].offsets)) {
            return false;
        }
    }
    return true;
}

bool wings_keys_match(WingsKeys a, WingsKeys b)
{
    if (a.width != b.width || !wings_keys_valid(a) || !wings_keys_valid(b)) {
        return false;
    }
    for (size_t i = 0; i < a.width; ++i) {
        if (a.cols[i].type != b.cols[i].type) {
            return false;
        }
    }
    return true;
}

bool wings_key_missing(WingsKeys keys, size_t row)
{
    for (size_t i = 0; i < keys.width; ++i) {
        if (!wings_bit_valid(keys.cols[i].valid, row)) {
            return true;
        }
    }
    return false;
}

int wings_key_cmp(WingsKeys a, size_t i, WingsKeys b, size_t j, const WingsOrder *rules)
{
    for (size_t k = 0; k < a.width; ++k) {
        const WingsColumn left = a.cols[k], right = b.cols[k];
        const bool ok1 = wings_bit_valid(left.valid, i);
        const bool ok2 = wings_bit_valid(right.valid, j);
        if (ok1 != ok2) {
            const int cmp = ok1 ? -1 : 1;
            return rules && rules[k].nulls_first ? -cmp : cmp;
        }
        if (ok1) {
            const int cmp = cmp_value(left, i, right, j);
            if (cmp) {
                return rules && rules[k].descending ? -cmp : cmp;
            }
        }
    }
    return 0;
}

static uint64_t mix(uint64_t bits)
{
    bits = (bits ^ (bits >> 30)) * UINT64_C(0xbf58476d1ce4e5b9);
    bits = (bits ^ (bits >> 27)) * UINT64_C(0x94d049bb133111eb);
    return bits ^ (bits >> 31);
}

static uint64_t hash_value(WingsColumn col, size_t row)
{
    switch (col.type) {
        case WINGS_I64: return (uint64_t)wings_load_i64(col.data, row);
        case WINGS_U64: return wings_load_u64(col.data, row);
        case WINGS_F64: {
            const double value = wings_load_f64(col.data, row);
            uint64_t bits;
            _Static_assert(sizeof(bits) == sizeof(value), "double must be 64-bit");
            if (isnan(value)) {
                return UINT64_C(0x7ff8000000000000);
            }
            if (value == 0) {
                return 0;
            }
            memcpy(&bits, &value, sizeof(bits));
            return bits;
        }
        case WINGS_BYTES: {
            const uint8_t *data = col.data;
            uint64_t hash = UINT64_C(14695981039346656037);
            for (size_t p = wings_load_size(col.offsets, row); p < wings_load_size(col.offsets, row + 1); ++p) {
                hash = (hash ^ data[p]) * UINT64_C(1099511628211);
            }
            return hash;
        }
    }
    return 0;
}

uint64_t wings_key_hash(WingsKeys keys, size_t row)
{
    uint64_t hash = 0;
    for (size_t k = 0; k < keys.width; ++k) {
        const WingsColumn col = keys.cols[k];
        const uint64_t bits = wings_bit_valid(col.valid, row)
                            ? hash_value(col, row) : UINT64_C(0xa6ad3cf3e30d6b3f);
        hash = mix(hash ^ bits);
    }
    return hash;
}
