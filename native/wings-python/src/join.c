#include "keys.h"
#include "lookup.h"
#include "mem.h"
#include "rows.h"

struct WingsJoin {
    const WingsLookup *right;
    WingsKeys left;
    WingsRows input, matches;
    uint8_t *matched;
    size_t left_pos, right_pos, match_pos, left_row;
    WingsJoinKind kind;
    bool match_nulls;
};

WingsStatus wings_join(const WingsLookup *right, WingsKeys left, const WingsRows *rows,
                       WingsJoinKind kind, bool match_nulls, WingsJoin **out)
{
    if ((unsigned)kind > WINGS_FULL || !wings_keys_match(left, right->map.sides[0])) {
        return WINGS_INVALID;
    }
    WingsJoin *join = calloc(1, sizeof(*join));
    if (!join) {
        return WINGS_NO_MEMORY;
    }
    const size_t groups = wings_lookup_len(right);
    if (kind == WINGS_FULL && groups) {
        join->matched = calloc(wings_bitmap_size(groups), 1);
        if (!join->matched) {
            wings_join_free(join);
            return WINGS_NO_MEMORY;
        }
    }
    join->right = right;
    join->left = left;
    join->input = (WingsRows){.ids = rows ? rows->ids : NULL, .len = wings_len(left.len, rows)};
    join->kind = kind;
    join->match_nulls = match_nulls;
    *out = join;
    return WINGS_OK;
}

static size_t input_row(WingsRows rows, size_t i)
{
    return wings_row(&rows, i);
}

static bool next_tail(WingsJoin *join, WingsPair *out)
{
    if (join->kind != WINGS_FULL) {
        return false;
    }
    const WingsLookup *right = join->right;
    while (join->right_pos < right->input.len) {
        const size_t row = input_row(right->input, join->right_pos++);
        const size_t group = wings_map_find(&right->map, right->map.sides[0], row);
        if (!wings_bit_valid(join->matched, group)) {
            *out = (WingsPair){WINGS_MISSING, row};
            return true;
        }
    }
    return false;
}

bool wings_join_next(WingsJoin *join, WingsPair *out)
{
    if (join->match_pos < join->matches.len) {
        *out = (WingsPair){join->left_row, join->matches.ids[join->match_pos++]};
        return true;
    }
    while (join->left_pos < join->input.len) {
        const size_t row = input_row(join->input, join->left_pos++);
        const size_t id = wings_lookup_group(join->right, join->left, row, join->match_nulls);
        if (id != WINGS_MISSING) {
            if (join->matched) {
                join->matched[id / 8] |= (uint8_t)(1u << (id % 8));
            }
            join->matches = wings_lookup_rows(join->right, id);
            join->match_pos = 1;
            join->left_row = row;
            *out = (WingsPair){row, join->matches.ids[0]};
            return true;
        }
        if (join->kind != WINGS_INNER) {
            *out = (WingsPair){row, WINGS_MISSING};
            return true;
        }
    }
    return next_tail(join, out);
}

void wings_join_free(WingsJoin *join)
{
    if (join) {
        free(join->matched);
        free(join);
    }
}
