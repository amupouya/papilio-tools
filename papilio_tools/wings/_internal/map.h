#ifndef PAPILIO_WINGS_MAP_H
#define PAPILIO_WINGS_MAP_H

#include "wings.h"

typedef struct {
    WingsRef ref;
    uint64_t hash;
} WingsEntry;

/* Slots contain entry IDs + 1. Entries never move relative to one another. */
typedef struct {
    WingsKeys sides[2];
    WingsEntry *entries;
    size_t len, capacity;
    size_t *slots;
    size_t slot_len, null_slot;
    bool dense;
    int64_t lo;
} WingsMap;

WingsStatus wings_map_open(WingsMap *map, WingsKeys left, WingsKeys right,
                           const WingsRange *range, size_t row_count);
size_t wings_map_find(const WingsMap *map, WingsKeys keys, size_t row);
WingsStatus wings_map_add(WingsMap *map, WingsRef ref, size_t *id);
void wings_map_close(WingsMap *map);

#endif
