#include "stats.h"

#include <math.h>

static bool overflow_i64(int64_t sum, int64_t value)
{
    return (value > 0 && sum > INT64_MAX - value) ||
           (value < 0 && sum < INT64_MIN - value);
}

static bool overflow_u64(uint64_t sum, uint64_t value)
{
    return sum > UINT64_MAX - value;
}

static bool overflow_f64(double sum, double value)
{
    (void)sum;
    (void)value;
    return false;
}

#define ACCUMULATE(kind, T, missing)                                         \
    static WingsStatus kind(WingsGroup *group, const WingsMeasure *column,   \
                            size_t row)                                     \
    {                                                                        \
        const T value = wings_load_##kind(column->data, row);                        \
        const unsigned ops = column->ops;                                    \
        const bool first = group->valid_count == 0;                           \
        if (ops & WINGS_SUM) {                                                 \
            const T sum = first ? 0 : group->sum.kind;                         \
            if (overflow_##kind(sum, value)) {                                \
                return WINGS_OVERFLOW;                                         \
            }                                                                 \
            group->sum.kind = sum + value;                                    \
        }                                                                     \
        if ((ops & WINGS_MIN) && (first || value < group->min.kind || missing)) {\
            group->min.kind = value;                                         \
        }                                                                    \
        if ((ops & WINGS_MAX) && (first || value > group->max.kind || missing)) {\
            group->max.kind = value;                                         \
        }                                                                    \
        return WINGS_OK;                                                      \
    }

ACCUMULATE(i64, int64_t, false)
ACCUMULATE(u64, uint64_t, false)
ACCUMULATE(f64, double, isnan(value))

WingsAccum wings_accumulator(const WingsMeasure *values)
{
    const unsigned flags = WINGS_SUM | WINGS_MIN | WINGS_MAX;
    if (!values || (values->ops & ~flags)) {
        return NULL;
    }
    switch (values->type) {
        case WINGS_I64: return i64;
        case WINGS_U64: return u64;
        case WINGS_F64: return f64;
        case WINGS_BYTES: break;
    }
    return NULL;
}

WingsStatus wings_reduce(WingsMeasure values, const WingsRows *rows, WingsGroup *out)
{
    const WingsAccum accumulate = wings_accumulator(&values);
    if (!accumulate) {
        return WINGS_INVALID;
    }
    const size_t n = wings_len(values.len, rows);
    WingsGroup group = {.row = n ? wings_row(rows, 0) : WINGS_MISSING};
    for (size_t i = 0; i < n; ++i) {
        const size_t row = wings_row(rows, i);
        const WingsStatus status = wings_accumulate(&group, &values, accumulate, row);
        if (status != WINGS_OK) {
            return status;
        }
    }
    *out = group;
    return WINGS_OK;
}
