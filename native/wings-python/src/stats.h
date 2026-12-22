#ifndef PAPILIO_WINGS_STATS_H
#define PAPILIO_WINGS_STATS_H

#include "rows.h"

typedef WingsStatus (*WingsAccum)(WingsGroup *, const WingsMeasure *, size_t);

WingsAccum wings_accumulator(const WingsMeasure *values);

static inline WingsStatus wings_accumulate(WingsGroup *group, const WingsMeasure *values,
                                           WingsAccum accumulate, size_t row)
{
    ++group->count;
    if (!values || !wings_bit_valid(values->valid, row)) {
        return WINGS_OK;
    }
    const WingsStatus status = values->ops ? accumulate(group, values, row) : WINGS_OK;
    if (status == WINGS_OK) {
        ++group->valid_count;
    }
    return status;
}

#endif
