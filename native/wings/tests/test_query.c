#include "wings.h"

#undef NDEBUG
#include <assert.h>
#include <math.h>
#include <string.h>

static void ids_are(WingsRows actual, const size_t *expected, size_t len)
{
    assert(actual.len == len);
    for (size_t i = 0; i < len; ++i) {
        assert(actual.ids[i] == expected[i]);
    }
}

static void nested_keys(void)
{
    const uint64_t numbers[] = {7, 7, 7, 0, 7, UINT64_MAX, 0, 7};
    const uint8_t present[] = {0xb7};
    const char letters[] = {'a', 'b', 'a', 'a', 'a', 'a', 'a', '\0', 'a'};
    const size_t offsets[] = {0, 1, 2, 3, 4, 4, 5, 6, 9};
    const WingsColumn cols[] = {
        {.type = WINGS_U64, .data = numbers, .valid = present},
        {.type = WINGS_BYTES, .data = letters, .offsets = offsets},
    };
    const WingsKeys keys = {cols, 2, 8};
    /* Byte comparisons use explicit lengths, including embedded NULs. */
    size_t sorted[8], filtered[8], len = 0;
    const WingsOrder order[] = {
        {.descending = true, .nulls_first = true},
        {.descending = false, .nulls_first = false},
    };
    const size_t sorted_expected[] = {3, 6, 5, 4, 0, 2, 7, 1};
    assert(wings_order(keys, NULL, order, sorted) == WINGS_OK);
    ids_are((WingsRows){sorted, 8}, sorted_expected, 8);

    const size_t reordered[] = {2, 1, 0, 2};
    const WingsRows subset = {reordered, 4};
    const size_t stable[] = {2, 0, 2, 1};
    assert(wings_order(keys, &subset, NULL, sorted) == WINGS_OK);
    ids_are((WingsRows){sorted, 4}, stable, 4);

    const size_t eq[] = {0, 2};
    assert(wings_where_keys(keys, NULL, WINGS_EQ, keys, 0, filtered, &len) == WINGS_OK);
    ids_are((WingsRows){filtered, len}, eq, 2);
    const size_t missing[] = {3, 6};
    len = wings_where_null(cols[0], keys.len, NULL, true, filtered);
    ids_are((WingsRows){filtered, len}, missing, 2);

    WingsGroups groups;
    assert(wings_group(keys, NULL, NULL, NULL, &groups) == WINGS_OK);
    assert(groups.len == 6);
    assert(groups.data[0].row == 0 && groups.data[0].count == 2);
    assert(groups.data[2].row == 3 && groups.data[2].count == 2);
    wings_groups_free(&groups);

    WingsLookup *lookup;
    assert(wings_lookup(keys, NULL, NULL, &lookup) == WINGS_OK);
    assert(wings_lookup_len(lookup) == 6);
    ids_are(wings_lookup_rows(lookup, 0), eq, 2);
    assert(wings_lookup_rows(lookup, 6).len == 0);
    WingsRows matches;
    assert(wings_lookup_match(lookup, keys, 3, true, &matches) == WINGS_OK);
    ids_are(matches, missing, 2);
    assert(wings_lookup_match(lookup, keys, 3, false, &matches) == WINGS_OK);
    assert(matches.len == 0);
    wings_lookup_free(lookup);
}

static void sets_keep_first(void)
{
    const double ldata[] = {-0.0, NAN, 0.0, 2.0, -NAN, 1.0, 999.0, 1.0};
    const uint8_t present[] = {0xbf};
    const double rdata[] = {NAN, 0.0, 4.0, 4.0, 999.0};
    const uint8_t right_present[] = {0x0f};
    const WingsColumn lcol = {.type = WINGS_F64, .data = ldata, .valid = present};
    const WingsColumn rcol = {.type = WINGS_F64, .data = rdata, .valid = right_present};
    const WingsKeys left = {&lcol, 1, 8}, right = {&rcol, 1, 5};
    const WingsRef distinct[] = {{0,false}, {1,false}, {3,false}, {5,false}, {6,false}};
    const WingsRef union_refs[] = {{0,false}, {1,false}, {3,false}, {5,false}, {6,false}, {2,true}};
    const WingsRef intersection[] = {{0,false}, {1,false}, {6,false}};
    const WingsRef except[] = {{3,false}, {5,false}};
    const struct { WingsSet op; const WingsRef *expected; size_t len; } cases[] = {
        {WINGS_DISTINCT, distinct, 5}, {WINGS_UNION, union_refs, 6},
        {WINGS_INTERSECT, intersection, 3}, {WINGS_EXCEPT, except, 2},
    };
    for (size_t i = 0; i < sizeof(cases) / sizeof(*cases); ++i) {
        WingsRefs refs;
        assert(wings_set(cases[i].op, left, NULL, right, NULL, &refs) == WINGS_OK);
        assert(refs.len == cases[i].len);
        for (size_t j = 0; j < refs.len; ++j) {
            assert(refs.data[j].row == cases[i].expected[j].row);
            assert(refs.data[j].right == cases[i].expected[j].right);
        }
        wings_refs_free(&refs);
        assert(!refs.data && refs.len == 0);
    }

    size_t sorted[8];
    const size_t expected_order[] = {1, 4, 0, 2, 5, 7, 3, 6};
    assert(wings_order(left, NULL, NULL, sorted) == WINGS_OK);
    ids_are((WingsRows){sorted, 8}, expected_order, 8);
}

static void pairs_are(WingsJoin *join, const WingsPair *expected, size_t len)
{
    for (size_t i = 0; i < len; ++i) {
        WingsPair actual;
        assert(wings_join_next(join, &actual));
        assert(actual.left == expected[i].left && actual.right == expected[i].right);
    }
    WingsPair extra;
    assert(!wings_join_next(join, &extra));
    assert(!wings_join_next(join, &extra));
    wings_join_free(join);
}

static void joins_stream_duplicates(void)
{
    const int64_t left_data[] = {7, 7, 5, 0};
    const uint8_t left_valid[] = {0x07};
    const int64_t right_data[] = {7, 8, 7, 0, 9};
    const uint8_t right_valid[] = {0x17};
    const WingsColumn left_col = {.type = WINGS_I64, .data = left_data, .valid = left_valid};
    const WingsColumn right_col = {.type = WINGS_I64, .data = right_data, .valid = right_valid};
    const WingsKeys left = {&left_col, 1, 4}, right = {&right_col, 1, 5};
    const WingsRange range = {7, 9};
    const size_t lorder[] = {1, 2, 0, 3};
    const size_t rorder[] = {4, 2, 0, 1, 3};
    const WingsRows left_rows = {lorder, 4}, right_rows = {rorder, 5};
    WingsLookup *lookup;
    assert(wings_lookup(right, &right_rows, &range, &lookup) == WINGS_OK);
    WingsRows matches;
    assert(wings_lookup_match(lookup, left, 1, false, &matches) == WINGS_OK);
    const size_t inner_ids[] = {2, 0};
    ids_are(matches, inner_ids, 2);
    assert(wings_lookup_match(lookup, left, 2, false, &matches) == WINGS_OK);
    assert(!matches.len);

    WingsJoin *join;
    const WingsPair inner[] = {{1,2}, {1,0}, {0,2}, {0,0}};
    assert(wings_join(lookup, left, &left_rows, WINGS_INNER, false, &join) == WINGS_OK);
    pairs_are(join, inner, 4);

    const WingsPair full[] = {
        {1,2}, {1,0}, {2,WINGS_MISSING}, {0,2}, {0,0}, {3,WINGS_MISSING},
        {WINGS_MISSING,4}, {WINGS_MISSING,1}, {WINGS_MISSING,3},
    };
    assert(wings_join(lookup, left, &left_rows, WINGS_FULL, false, &join) == WINGS_OK);
    pairs_are(join, full, 9);

    const WingsPair left_matched[] = {{1,2}, {1,0}, {2,WINGS_MISSING}, {0,2}, {0,0}, {3,3}};
    assert(wings_join(lookup, left, &left_rows, WINGS_LEFT, true, &join) == WINGS_OK);
    pairs_are(join, left_matched, 6);
    wings_lookup_free(lookup);

    const WingsKeys empty = {&right_col, 1, 0};
    assert(wings_lookup(empty, NULL, NULL, &lookup) == WINGS_OK);
    assert(wings_join(lookup, left, NULL, WINGS_INNER, false, &join) == WINGS_OK);
    pairs_are(join, NULL, 0);
    wings_lookup_free(lookup);
}

static void cheap_probes_and_projection(void)
{
    const char data[] = {'X', 'z', 'z', 'A', '\0', 'b'};
    const size_t offsets[] = {0, 1, 3, 5, 6, 6};
    const uint8_t valid[] = {0x1d};
    const WingsColumn col = {.type = WINGS_BYTES, .data = data, .valid = valid, .offsets = offsets};
    const WingsKeys keys = {&col, 1, 5};
    const size_t selection[] = {2, 1, 4, 2};
    const WingsRows rows = {selection, 4};
    WingsProjection projection;
    assert(wings_project(col, keys.len, &rows, &projection) == WINGS_OK);
    assert(projection.type == WINGS_BYTES && projection.len == 4 && projection.bytes == 4);
    assert(projection.offsets[0] == 0 && projection.offsets[1] == 2);
    assert(projection.offsets[2] == 2 && projection.offsets[3] == 2);
    assert(projection.offsets[4] == 4 && projection.valid[0] == 0x0d);
    assert(!memcmp(projection.data, "A\0A", 4));

    const WingsColumn result_col = {
        .type = projection.type, .data = projection.data,
        .valid = projection.valid, .offsets = projection.offsets,
    };
    const WingsKeys result = {&result_col, 1, projection.len};
    bool yes = false;
    assert(wings_sequence_equal(keys, &rows, result, NULL, &yes) == WINGS_OK && yes);
    assert(wings_sequence_equal(keys, NULL, result, NULL, &yes) == WINGS_OK && !yes);
    assert(wings_contains(result, NULL, keys, 2, &yes) == WINGS_OK && yes);
    assert(wings_contains(result, NULL, keys, 0, &yes) == WINGS_OK && !yes);
    assert(wings_contains(result, NULL, keys, 5, &yes) == WINGS_INVALID);
    wings_projection_free(&projection);
}

static void requested_reductions_only(void)
{
    const uint64_t unsigned_data[] = {UINT64_MAX, 1, 4};
    WingsMeasure values = {.type = WINGS_U64, .data = unsigned_data, .len = 3,
                           .ops = WINGS_SUM};
    WingsGroup result = {.row = 99};
    assert(wings_reduce(values, NULL, &result) == WINGS_OVERFLOW && result.row == 99);
    values.ops = WINGS_MIN | WINGS_MAX;
    assert(wings_reduce(values, NULL, &result) == WINGS_OK);
    assert(result.min.u64 == 1 && result.max.u64 == UINT64_MAX && result.valid_count == 3);

    const double floats[] = {2.5, NAN, -1.5};
    const uint8_t valid[] = {0x05};
    const int64_t keys_data[] = {2, 3, 2};
    const WingsColumn col = {.type = WINGS_I64, .data = keys_data};
    const WingsKeys keys = {&col, 1, 3};

    values = (WingsMeasure){.type = WINGS_F64, .data = floats, .valid = valid,
                            .len = 3, .ops = WINGS_SUM | WINGS_MIN | WINGS_MAX};
    WingsGroups groups;
    assert(wings_group(keys, &values, NULL, NULL, &groups) == WINGS_OK);
    assert(groups.len == 2 && groups.data[1].valid_count == 0);
    assert(groups.data[0].sum.f64 == 1.0 && groups.data[0].min.f64 == -1.5);
    assert(groups.data[0].max.f64 == 2.5);
    wings_groups_free(&groups);

    values.valid = NULL;
    assert(wings_reduce(values, NULL, &result) == WINGS_OK);
    assert(isnan(result.sum.f64) && isnan(result.min.f64) && isnan(result.max.f64));
}

int main(void)
{
    nested_keys();
    sets_keep_first();
    joins_stream_duplicates();
    cheap_probes_and_projection();
    requested_reductions_only();
    return 0;
}
