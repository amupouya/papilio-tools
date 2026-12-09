#ifndef PAPILIO_WINGS_MEM_H
#define PAPILIO_WINGS_MEM_H

#include <stdint.h>
#include <stdlib.h>

static inline void *wings_reserve(void *data, size_t *capacity, size_t need, size_t width)
{
    if (need <= *capacity) {
        return data;
    }
    const size_t limit = SIZE_MAX / width;
    if (need > limit) {
        return NULL;
    }
    size_t size = *capacity ? *capacity : 8;
    if (size > limit) {
        size = limit;
    }
    while (size < need) {
        size = size > limit / 2 ? limit : size * 2;
    }
    void *result = realloc(data, size * width);
    if (result) {
        *capacity = size;
    }
    return result;
}

#endif
