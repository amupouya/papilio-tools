#include "wings.h"

#undef NDEBUG
#include <assert.h>

static void filter_and_gather(void)
{
    const int64_t data[] = {-4, 0, 12, 12, 8, 0, 33, 5, INT64_MIN, INT64_MAX};
    const uint8_t input_valid[] = {0xfb, 0x03};
    const WingsI64 col = {data, input_valid, 10};
    const struct { WingsCmp cmp; size_t len; } cases[] = {
        {WINGS_EQ, 2}, {WINGS_NE, 7}, {WINGS_LT, 2}, {WINGS_LE, 4},
        {WINGS_GT, 5}, {WINGS_GE, 7},
    };
    size_t positions[10], len = 0;
    for (size_t i = 0; i < sizeof(cases) / sizeof(*cases); ++i) {
        assert(wings_where_i64(col, NULL, cases[i].cmp, 0, positions, &len) == WINGS_OK);
        assert(len == cases[i].len);
        for (size_t j = 1; j < len; ++j) {
            assert(positions[j - 1] < positions[j]);
        }
    }

    const size_t selection[] = {9, 2, 1, 9};
    const WingsRows rows = {selection, 4};
    assert(wings_where_i64(col, &rows, WINGS_GE, 0, positions, &len) == WINGS_OK);
    assert(len == 3 && positions[0] == 9 && positions[1] == 1 && positions[2] == 9);
    const WingsRows filtered = {positions, len};
    const WingsColumn column = {.type = WINGS_I64, .data = data, .valid = input_valid};
    WingsProjection out;
    assert(wings_project(column, 10, &filtered, &out) == WINGS_OK);
    const int64_t *values = out.data;
    assert(values[0] == INT64_MAX && values[1] == 0 && values[2] == INT64_MAX);
    assert(out.valid[0] == 0x07);
    wings_projection_free(&out);

    assert(wings_project(column, 10, &rows, &out) == WINGS_OK);
    values = out.data;
    assert(values[1] == 0 && out.valid[0] == 0x0d);
    wings_projection_free(&out);

    assert(wings_project(column, 10, NULL, &out) == WINGS_OK);
    values = out.data;
    assert(out.valid[0] == 0xfb && out.valid[1] == 0x03 && values[2] == 0 && values[8] == INT64_MIN);
    wings_projection_free(&out);

    const WingsColumn full = {.type = WINGS_I64, .data = data};
    assert(wings_project(full, 10, NULL, &out) == WINGS_OK);
    values = out.data;
    assert(values[2] == 12 && values[8] == INT64_MIN && values[9] == INT64_MAX);
    assert(!out.valid);
    wings_projection_free(&out);
    assert(wings_where_i64(col, NULL, (WingsCmp)42, 0, positions, &len) == WINGS_INVALID);
    assert(len == 3);

    const WingsI64 empty = {0};
    assert(wings_where_i64(empty, NULL, WINGS_GE, 0, NULL, &len) == WINGS_OK);
    assert(len == 0);
    assert(wings_project((WingsColumn){.type = WINGS_I64}, 0, NULL, &out) == WINGS_OK);
    assert(!out.data && !out.len);
    wings_projection_free(&out);
}

static WingsStatus group_i64(WingsI64 keys, const WingsI64 *values, const WingsRows *rows,
                            const WingsRange *range, WingsGroups *out)
{
    const WingsColumn col = {.type = WINGS_I64, .data = keys.data, .valid = keys.valid};
    const WingsMeasure measure = values ? (WingsMeasure){
        .type = WINGS_I64, .data = values->data, .valid = values->valid,
        .len = values->len, .ops = WINGS_SUM | WINGS_MIN | WINGS_MAX,
    } : (WingsMeasure){0};
    return wings_group((WingsKeys){&col, 1, keys.len},
                       values ? &measure : NULL, rows, range, out);
}

static void same_group(WingsGroup actual, WingsGroup expected)
{
    assert(actual.row == expected.row);
    assert(actual.count == expected.count);
    assert(actual.valid_count == expected.valid_count);
    assert(actual.sum.i64 == expected.sum.i64);
    if (expected.valid_count) {
        assert(actual.min.i64 == expected.min.i64 && actual.max.i64 == expected.max.i64);
    }
}

static void group_with_missing_values(void)
{
    const int64_t key_data[] = {3, 0, 1, 3, 2, 1, 3, 0};
    const uint8_t key_valid[] = {0x7d};
    const int64_t value_data[] = {12, 7, -4, 5, 8, 2, 100, 6};
    const uint8_t value_valid[] = {0xaf};
    const WingsI64 keys = {key_data, key_valid, 8};
    const WingsI64 values = {value_data, value_valid, 8};
    const WingsRange range = {0, 3};
    const WingsGroup expected[] = {
        {.row = 0, .sum = {.i64 = 17}, .min = {.i64 = 5}, .max = {.i64 = 12}, .count = 3, .valid_count = 2},
        {.row = 1, .sum = {.i64 = 13}, .min = {.i64 = 6}, .max = {.i64 = 7}, .count = 2, .valid_count = 2},
        {.row = 2, .sum = {.i64 = -2}, .min = {.i64 = -4}, .max = {.i64 = 2}, .count = 2, .valid_count = 2},
        {.row = 4, .count = 1},
    };
    WingsGroups dense = {0}, hash = {0};
    assert(group_i64(keys, &values, NULL, &range, &dense) == WINGS_OK);
    assert(group_i64(keys, &values, NULL, NULL, &hash) == WINGS_OK);
    assert(dense.len == 4 && hash.len == 4);
    for (size_t i = 0; i < dense.len; ++i) {
        same_group(dense.data[i], expected[i]);
        same_group(hash.data[i], expected[i]);
    }
    wings_groups_free(&dense);
    wings_groups_free(&hash);
    assert(!dense.data && !dense.len);

    const size_t selected[] = {7, 5, 3, 1, 3};
    const WingsRows rows = {selected, 5};
    assert(group_i64(keys, &values, &rows, &range, &dense) == WINGS_OK);
    assert(dense.len == 3 && dense.data[0].row == 7 && dense.data[0].sum.i64 == 13);
    assert(dense.data[1].row == 5 && dense.data[1].sum.i64 == 2);
    assert(dense.data[2].row == 3 && dense.data[2].count == 2 && dense.data[2].sum.i64 == 10);
    wings_groups_free(&dense);
}

static void grow_sparse_without_reordering(void)
{
    enum { DISTINCT = 257, ROWS = DISTINCT * 2 + 2 };
    int64_t data[ROWS];
    for (size_t i = 0; i < DISTINCT; ++i) {
        data[i] = INT64_MAX - (int64_t)i * INT64_C(1048576);
        data[ROWS - 1 - i] = data[i];
    }
    data[DISTINCT] = data[DISTINCT + 1] = INT64_MIN;
    const WingsI64 keys = {data, NULL, ROWS};
    const WingsRange huge = {INT64_MIN, INT64_MAX};
    WingsGroups groups = {0};
    assert(group_i64(keys, NULL, NULL, &huge, &groups) == WINGS_OK);
    assert(groups.len == DISTINCT + 1);
    for (size_t i = 0; i < groups.len; ++i) {
        assert(groups.data[i].row == i);
        assert(groups.data[i].count == 2 && groups.data[i].valid_count == 0);
    }
    wings_groups_free(&groups);
}

static void boundary_and_overflow(void)
{
    const int64_t keys_data[] = {INT64_MIN, INT64_MIN + 1, INT64_MIN};
    const WingsRange low = {INT64_MIN, INT64_MIN + 1};
    const WingsI64 keys = {keys_data, NULL, 3};
    WingsGroups groups = {0};
    assert(group_i64(keys, NULL, NULL, &low, &groups) == WINGS_OK);
    assert(groups.len == 2 && groups.data[0].row == 0 && groups.data[0].count == 2);
    wings_groups_free(&groups);

    const int64_t positive[] = {INT64_MAX, 0, 1};
    const int64_t negative[] = {INT64_MIN, 0, -1};
    const WingsI64 values_hi = {positive, NULL, 3};
    const WingsI64 values_lo = {negative, NULL, 3};
    const WingsI64 wrong = {positive, NULL, 2};
    const WingsRange inverted = {2, 1}, out_of_domain = {0, 1};
    groups.len = 100;
    assert(group_i64(keys, &values_hi, NULL, &low, &groups) == WINGS_OVERFLOW);
    assert(group_i64(keys, &values_lo, NULL, NULL, &groups) == WINGS_OVERFLOW);
    assert(group_i64(keys, &wrong, NULL, NULL, &groups) == WINGS_INVALID);
    assert(group_i64(keys, NULL, NULL, &inverted, &groups) == WINGS_INVALID);
    assert(group_i64(keys, NULL, NULL, &out_of_domain, &groups) == WINGS_INVALID);
    assert(groups.len == 100 && !groups.data);

    const WingsI64 empty = {0};
    assert(group_i64(empty, NULL, NULL, &low, &groups) == WINGS_OK);
    assert(groups.len == 0 && !groups.data);
    wings_groups_free(&groups);
}

int main(void)
{
    filter_and_gather();
    group_with_missing_values();
    grow_sparse_without_reordering();
    boundary_and_overflow();
    return 0;
}
