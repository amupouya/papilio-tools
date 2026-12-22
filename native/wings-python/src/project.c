#include "keys.h"
#include "mem.h"
#include "rows.h"

#include <string.h>

static WingsStatus size_bytes(WingsColumn col, const WingsRows *rows, size_t len,
                              size_t *out)
{
    size_t bytes = 0;
    for (size_t i = 0; i < len; ++i) {
        const size_t row = wings_row(rows, i);
        if (wings_bit_valid(col.valid, row)) {
            const size_t width = wings_load_size(col.offsets, row + 1) - wings_load_size(col.offsets, row);
            if (width > SIZE_MAX - bytes) {
                return WINGS_OVERFLOW;
            }
            bytes += width;
        }
    }
    *out = bytes;
    return WINGS_OK;
}

static size_t fixed_width(WingsType type)
{
    switch (type) {
        case WINGS_I64: return sizeof(int64_t);
        case WINGS_U64: return sizeof(uint64_t);
        case WINGS_F64: return sizeof(double);
        case WINGS_BYTES: break;
    }
    return 0;
}

static void copy_column(WingsColumn col, const WingsRows *rows, WingsProjection *out, size_t width)
{
    const bool variable = !width;
    const uint8_t *src = col.data;
    uint8_t *dst = out->data;
    size_t position = 0;
    if (variable) {
        out->offsets[0] = 0;
    } else if (!rows && !col.valid && out->bytes) {
        memcpy(dst, src, out->bytes);
        return;
    }
    for (size_t i = 0; i < out->len; ++i) {
        const size_t row = wings_row(rows, i);
        const bool present = wings_bit_valid(col.valid, row);
        if (variable) {
            if (present) {
                const size_t bytes = wings_load_size(col.offsets, row + 1) - wings_load_size(col.offsets, row);
                if (bytes) {
                    memcpy(dst + position, src + wings_load_size(col.offsets, row), bytes);
                    position += bytes;
                }
            }
            out->offsets[i + 1] = position;
        } else if (present) {
            memcpy(dst + i * width, src + row * width, width);
        } else {
            memset(dst + i * width, 0, width);
        }
        if (present && out->valid) {
            out->valid[i / 8] |= (uint8_t)(1u << (i % 8));
        }
    }
}

WingsStatus wings_project(WingsColumn col, size_t count, const WingsRows *rows,
                          WingsProjection *out)
{
    if (!wings_keys_valid((WingsKeys){&col, 1, count})) {
        return WINGS_INVALID;
    }
    const size_t n = wings_len(count, rows);
    const size_t width = fixed_width(col.type);
    const bool variable = !width;
    WingsProjection projection = {.type = col.type, .len = n};
    if (variable) {
        if (n >= SIZE_MAX / sizeof(*projection.offsets)) {
            return WINGS_OVERFLOW;
        }
        const WingsStatus status = size_bytes(col, rows, n, &projection.bytes);
        if (status != WINGS_OK) {
            return status;
        }
        projection.offsets = malloc((n + 1) * sizeof(*projection.offsets));
    } else {
        if (n > SIZE_MAX / width) {
            return WINGS_OVERFLOW;
        }
        projection.bytes = n * width;
    }
    if (projection.bytes) {
        projection.data = malloc(projection.bytes);
    }
    if (col.valid && n) {
        projection.valid = calloc(wings_bitmap_size(n), 1);
    }
    if ((variable && !projection.offsets) || (projection.bytes && !projection.data) ||
        (col.valid && n && !projection.valid)) {
        wings_projection_free(&projection);
        return WINGS_NO_MEMORY;
    }
    copy_column(col, rows, &projection, width);
    *out = projection;
    return WINGS_OK;
}

void wings_projection_free(WingsProjection *projection)
{
    free(projection->data);
    free(projection->valid);
    free(projection->offsets);
    *projection = (WingsProjection){0};
}
