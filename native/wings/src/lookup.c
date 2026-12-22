#include "keys.h"
#include "lookup.h"
#include "mem.h"
#include "rows.h"

#include <string.h>

static WingsStatus intern(WingsLookup *lookup, const WingsRows *rows, size_t *ids)
{
    for (size_t i = 0; i < lookup->input.len; ++i) {
        const WingsRef ref = {.row = wings_row(rows, i)};
        const WingsStatus status = wings_map_add(&lookup->map, ref, &ids[i]);
        if (status != WINGS_OK) {
            return status;
        }
    }
    return WINGS_OK;
}

/* Count, prefix sum, then scatter. This preserves first encounter order
   without allocating one vector per group. */
static WingsStatus partition(WingsLookup *lookup, const WingsRows *rows, const size_t *ids)
{
    const size_t n = lookup->input.len, groups = lookup->map.len;
    if (!groups) {
        return WINGS_OK;
    }
    if (groups >= SIZE_MAX / sizeof(size_t)) {
        return WINGS_OVERFLOW;
    }
    size_t *offsets = calloc(groups + 1, sizeof(*offsets));
    size_t *members = malloc(n * sizeof(*members));
    size_t *next = malloc(groups * sizeof(*next));
    if (!offsets || !members || !next) {
        free(offsets);
        free(members);
        free(next);
        return WINGS_NO_MEMORY;
    }
    for (size_t i = 0; i < n; ++i) {
        ++offsets[ids[i] + 1];
    }
    for (size_t i = 1; i <= groups; ++i) {
        offsets[i] += offsets[i - 1];
    }
    memcpy(next, offsets, groups * sizeof(*next));
    for (size_t i = 0; i < n; ++i) {
        members[next[ids[i]]++] = wings_row(rows, i);
    }
    free(next);
    lookup->offsets = offsets;
    lookup->members = members;
    return WINGS_OK;
}

WingsStatus wings_lookup(WingsKeys keys, const WingsRows *rows, const WingsRange *range,
                         WingsLookup **out)
{
    if (!wings_keys_valid(keys)) {
        return WINGS_INVALID;
    }
    const size_t n = wings_len(keys.len, rows);
    if (n > SIZE_MAX / sizeof(size_t)) {
        return WINGS_OVERFLOW;
    }
    WingsLookup *lookup = calloc(1, sizeof(*lookup));
    if (!lookup) {
        return WINGS_NO_MEMORY;
    }
    lookup->input = (WingsRows){.ids = rows ? rows->ids : NULL, .len = n};
    WingsStatus status = wings_map_open(&lookup->map, keys, (WingsKeys){0}, range, n);
    size_t *ids = NULL;
    if (status == WINGS_OK && n) {
        ids = malloc(n * sizeof(*ids));
        status = ids ? intern(lookup, rows, ids) : WINGS_NO_MEMORY;
    }
    if (status == WINGS_OK) {
        status = partition(lookup, rows, ids);
    }
    free(ids);
    if (status == WINGS_OK) {
        *out = lookup;
    } else {
        wings_lookup_free(lookup);
    }
    return status;
}

size_t wings_lookup_len(const WingsLookup *lookup)
{
    return lookup->map.len;
}

WingsRows wings_lookup_rows(const WingsLookup *lookup, size_t group)
{
    if (group >= lookup->map.len) {
        return (WingsRows){0};
    }
    const size_t start = lookup->offsets[group];
    return (WingsRows){
        .ids = lookup->members + start,
        .len = lookup->offsets[group + 1] - start,
    };
}

size_t wings_lookup_group(const WingsLookup *lookup, WingsKeys probe, size_t row,
                          bool match_nulls)
{
    const size_t group = wings_map_find(&lookup->map, probe, row);
    if (group != WINGS_MISSING && !match_nulls && wings_key_missing(probe, row)) {
        return WINGS_MISSING;
    }
    return group;
}

WingsStatus wings_lookup_match(const WingsLookup *lookup, WingsKeys probe, size_t row,
                               bool match_nulls, WingsRows *out)
{
    if (row >= probe.len || !wings_keys_match(lookup->map.sides[0], probe)) {
        return WINGS_INVALID;
    }
    const size_t group = wings_lookup_group(lookup, probe, row, match_nulls);
    *out = wings_lookup_rows(lookup, group);
    return WINGS_OK;
}

void wings_lookup_free(WingsLookup *lookup)
{
    if (lookup) {
        wings_map_close(&lookup->map);
        free(lookup->offsets);
        free(lookup->members);
        free(lookup);
    }
}
