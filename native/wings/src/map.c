#include "keys.h"
#include "map.h"
#include "mem.h"
#include "rows.h"

static size_t hash_slot(const WingsMap *map, WingsKeys keys, size_t row, uint64_t hash)
{
    const size_t mask = map->slot_len - 1;
    size_t slot = (size_t)hash & mask;
    while (map->slots[slot]) {
        const WingsEntry *entry = &map->entries[map->slots[slot] - 1];
        const WingsRef ref = entry->ref;
        if (entry->hash == hash &&
            !wings_key_cmp(map->sides[ref.right], ref.row, keys, row, NULL)) {
            break;
        }
        slot = (slot + 1) & mask;
    }
    return slot;
}

static size_t dense_slot(const WingsMap *map, WingsKeys keys, size_t row)
{
    const WingsColumn col = keys.cols[0];
    const uint64_t offset = (uint64_t)wings_load_i64(col.data, row) - (uint64_t)map->lo;
    return offset < map->slot_len ? (size_t)offset : WINGS_MISSING;
}

static bool grow_hash(WingsMap *map)
{
    if (map->slot_len > SIZE_MAX / sizeof(*map->slots) / 2) {
        return false;
    }
    const size_t width = map->slot_len ? map->slot_len * 2 : 16;
    size_t *slots = calloc(width, sizeof(*slots));
    if (!slots) {
        return false;
    }
    const size_t mask = width - 1;
    for (size_t i = 0; i < map->len; ++i) {
        size_t pos = (size_t)map->entries[i].hash & mask;
        while (slots[pos]) {
            pos = (pos + 1) & mask;
        }
        slots[pos] = i + 1;
    }
    free(map->slots);
    map->slots = slots;
    map->slot_len = width;
    return true;
}

WingsStatus wings_map_open(WingsMap *map, WingsKeys left, WingsKeys right,
                           const WingsRange *range, size_t row_count)
{
    *map = (WingsMap){.sides = {left, right}};
    if (!range) {
        return WINGS_OK;
    }
    if (range->lo > range->hi || left.width != 1 || left.cols[0].type != WINGS_I64) {
        return WINGS_INVALID;
    }
    const uint64_t width = (uint64_t)range->hi - (uint64_t)range->lo;
    if (width < row_count && width < SIZE_MAX / sizeof(*map->slots)) {
        const size_t len = (size_t)width + 1;
        map->slots = calloc(len, sizeof(*map->slots));
        if (!map->slots) {
            return WINGS_NO_MEMORY;
        }
        map->slot_len = len;
        map->dense = true;
        map->lo = range->lo;
    }
    return WINGS_OK;
}

size_t wings_map_find(const WingsMap *map, WingsKeys keys, size_t row)
{
    size_t stored = 0;
    if (map->dense) {
        if (!wings_bit_valid(keys.cols[0].valid, row)) {
            stored = map->null_slot;
        } else {
            const size_t pos = dense_slot(map, keys, row);
            if (pos != WINGS_MISSING) {
                stored = map->slots[pos];
            }
        }
    } else if (map->slot_len) {
        const uint64_t hash = wings_key_hash(keys, row);
        stored = map->slots[hash_slot(map, keys, row, hash)];
    }
    return stored ? stored - 1 : WINGS_MISSING;
}

static WingsStatus add(WingsMap *map, WingsRef ref, uint64_t hash, size_t *slot, size_t *id)
{
    if (!*slot) {
        if (map->len == SIZE_MAX) {
            return WINGS_OVERFLOW;
        }
        WingsEntry *entries = wings_reserve(map->entries, &map->capacity,
                                          map->len + 1, sizeof(*entries));
        if (!entries) {
            return WINGS_NO_MEMORY;
        }
        map->entries = entries;
        entries[map->len] = (WingsEntry){.ref = ref, .hash = hash};
        *slot = ++map->len;
    }
    *id = *slot - 1;
    return WINGS_OK;
}

WingsStatus wings_map_add(WingsMap *map, WingsRef ref, size_t *id)
{
    const WingsKeys keys = map->sides[ref.right];
    if (map->dense) {
        if (!wings_bit_valid(keys.cols[0].valid, ref.row)) {
            return add(map, ref, 0, &map->null_slot, id);
        }
        const size_t pos = dense_slot(map, keys, ref.row);
        return pos == WINGS_MISSING ? WINGS_INVALID : add(map, ref, 0, &map->slots[pos], id);
    }
    if (!map->slots && !grow_hash(map)) {
        return WINGS_NO_MEMORY;
    }
    const uint64_t hash = wings_key_hash(keys, ref.row);
    size_t pos = hash_slot(map, keys, ref.row, hash);
    if (!map->slots[pos] && map->len >= map->slot_len / 4 * 3) {
        if (!grow_hash(map)) {
            return WINGS_NO_MEMORY;
        }
        pos = hash_slot(map, keys, ref.row, hash);
    }
    return add(map, ref, hash, &map->slots[pos], id);
}

void wings_map_close(WingsMap *map)
{
    free(map->slots);
    free(map->entries);
    *map = (WingsMap){0};
}
