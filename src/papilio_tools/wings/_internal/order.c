#include "keys.h"
#include "mem.h"
#include "rows.h"

#include <string.h>

static void merge(WingsKeys keys, const WingsOrder *rules, const size_t *in,
                  size_t *out, size_t lo, size_t mid, size_t hi)
{
    size_t i = lo, j = mid, pos = lo;
    while (i < mid && j < hi) {
        if (wings_key_cmp(keys, in[i], keys, in[j], rules) <= 0) {
            out[pos++] = in[i++];
        } else {
            out[pos++] = in[j++];
        }
    }
    if (i < mid) {
        memcpy(out + pos, in + i, (mid - i) * sizeof(*out));
    }
    if (j < hi) {
        memcpy(out + pos, in + j, (hi - j) * sizeof(*out));
    }
}

WingsStatus wings_order(WingsKeys keys, const WingsRows *rows, const WingsOrder *rules,
                        size_t *out)
{
    if (!wings_keys_valid(keys)) {
        return WINGS_INVALID;
    }
    const size_t n = wings_len(keys.len, rows);
    if (n > SIZE_MAX / sizeof(*out)) {
        return WINGS_OVERFLOW;
    }
    size_t *scratch = n > 1 ? malloc(n * sizeof(*scratch)) : NULL;
    if (n > 1 && !scratch) {
        return WINGS_NO_MEMORY;
    }
    for (size_t i = 0; i < n; ++i) {
        out[i] = wings_row(rows, i);
    }
    size_t *src = out, *dst = scratch;
    for (size_t width = 1; width < n; width = width > n / 2 ? n : width * 2) {
        size_t lo = 0;
        while (lo < n) {
            const size_t mid = n - lo < width ? n : lo + width;
            const size_t hi = n - mid < width ? n : mid + width;
            merge(keys, rules, src, dst, lo, mid, hi);
            lo = hi;
        }
        size_t *tmp = src;
        src = dst;
        dst = tmp;
    }
    if (src != out) {
        memcpy(out, src, n * sizeof(*out));
    }
    free(scratch);
    return WINGS_OK;
}
