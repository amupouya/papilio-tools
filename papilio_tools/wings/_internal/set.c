#include "keys.h"
#include "map.h"
#include "mem.h"
#include "rows.h"

static WingsStatus include(WingsMap *seen, bool right, const WingsRows *rows)
{
    const WingsKeys keys = seen->sides[right];
    const size_t n = wings_len(keys.len, rows);
    for (size_t i = 0; i < n; ++i) {
        const WingsRef ref = {.row = wings_row(rows, i), .right = right};
        size_t id;
        const WingsStatus status = wings_map_add(seen, ref, &id);
        if (status != WINGS_OK) {
            return status;
        }
    }
    return WINGS_OK;
}

static WingsStatus filter(WingsMap *seen, const WingsMap *index, const WingsRows *rows,
                          bool intersect)
{
    const WingsKeys keys = seen->sides[0];
    const size_t n = wings_len(keys.len, rows);
    for (size_t i = 0; i < n; ++i) {
        const size_t row = wings_row(rows, i);
        const bool present = wings_map_find(index, keys, row) != WINGS_MISSING;
        if (present == intersect) {
            const WingsRef ref = {.row = row};
            size_t id;
            const WingsStatus status = wings_map_add(seen, ref, &id);
            if (status != WINGS_OK) {
                return status;
            }
        }
    }
    return WINGS_OK;
}

WingsStatus wings_set(WingsSet op, WingsKeys left, const WingsRows *left_rows,
                     WingsKeys right, const WingsRows *right_rows, WingsRefs *out)
{
    if ((unsigned)op > WINGS_EXCEPT ||
        (op == WINGS_DISTINCT ? !wings_keys_valid(left) : !wings_keys_match(left, right))) {
        return WINGS_INVALID;
    }
    WingsMap seen = {.sides = {left, right}};
    WingsStatus status;
    if (op == WINGS_INTERSECT || op == WINGS_EXCEPT) {
        WingsMap index = {.sides = {right, {0}}};
        status = include(&index, false, right_rows);
        if (status == WINGS_OK) {
            status = filter(&seen, &index, left_rows, op == WINGS_INTERSECT);
        }
        wings_map_close(&index);
    } else {
        status = include(&seen, false, left_rows);
        if (status == WINGS_OK && op == WINGS_UNION) {
            status = include(&seen, true, right_rows);
        }
    }
    WingsRefs refs = {.len = seen.len};
    if (status == WINGS_OK && seen.len) {
        /* One ref is no larger than the corresponding checked entry allocation. */
        refs.data = malloc(refs.len * sizeof(*refs.data));
        if (refs.data) {
            for (size_t i = 0; i < refs.len; ++i) {
                refs.data[i] = seen.entries[i].ref;
            }
        } else {
            status = WINGS_NO_MEMORY;
        }
    }
    wings_map_close(&seen);
    if (status == WINGS_OK) {
        *out = refs;
    }
    return status;
}

void wings_refs_free(WingsRefs *refs)
{
    free(refs->data);
    *refs = (WingsRefs){0};
}
