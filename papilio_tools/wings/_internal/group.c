#include "keys.h"
#include "map.h"
#include "mem.h"
#include "rows.h"

#include "stats.h"

WingsStatus wings_group(WingsKeys keys, const WingsMeasure *values, const WingsRows *rows,
                        const WingsRange *range, WingsGroups *out)
{
    const WingsAccum accumulate = wings_accumulator(values);
    if (!wings_keys_valid(keys) || (values && (!accumulate || keys.len != values->len))) {
        return WINGS_INVALID;
    }
    const size_t n = wings_len(keys.len, rows);
    WingsMap map;
    WingsStatus status = wings_map_open(&map, keys, (WingsKeys){0}, range, n);
    WingsGroups result = {0};
    size_t capacity = 0;
    for (size_t i = 0; status == WINGS_OK && i < n; ++i) {
        const size_t row = wings_row(rows, i);
        const WingsRef ref = {.row = row};
        size_t id;
        status = wings_map_add(&map, ref, &id);
        if (status != WINGS_OK) {
            break;
        }
        if (id == result.len) {
            WingsGroup *data = wings_reserve(result.data, &capacity, map.len, sizeof(*data));
            if (!data) {
                status = WINGS_NO_MEMORY;
                break;
            }
            result.data = data;
            result.data[result.len++] = (WingsGroup){.row = row};
        }
        status = wings_accumulate(&result.data[id], values, accumulate, row);
    }
    wings_map_close(&map);
    if (status == WINGS_OK) {
        *out = result;
    } else {
        wings_groups_free(&result);
    }
    return status;
}

void wings_groups_free(WingsGroups *groups)
{
    free(groups->data);
    *groups = (WingsGroups){0};
}
