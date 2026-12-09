#ifndef PAPILIO_WINGS_LOOKUP_H
#define PAPILIO_WINGS_LOOKUP_H

#include "map.h"

struct WingsLookup {
    WingsMap map;
    WingsRows input;
    size_t *offsets;
    size_t *members;
};

size_t wings_lookup_group(const WingsLookup *lookup, WingsKeys probe, size_t row,
                          bool match_nulls);

#endif
