#include "load.h"

/* Wide arithmetic avoids signed overflow for integer prefixes. */
#define SCAN(Output, read, operation, initial)                                      \
    Output acc = initial;                                                           \
    for (ptrdiff_t i = 0; i < values.length; ++i) {                                 \
        acc operation (Output)read(values.data + i * values.stride);                \
        memcpy(out + i * (ptrdiff_t)sizeof(acc), &acc, sizeof(acc));                \
    }

#define SCAN_TYPE(Output, read)                                                     \
    if (product) { SCAN(Output, read, *=, 1); }                                     \
    else { SCAN(Output, read, +=, 0); }

void num_scan_values(NumView values, char kind, int product, char *out)
{
    switch (kind) {
        case 'b': SCAN_TYPE(uint64_t, num_i8); break;
        case 'h': SCAN_TYPE(uint64_t, num_i16); break;
        case 'i': SCAN_TYPE(uint64_t, num_i32); break;
        case 'q': SCAN_TYPE(uint64_t, num_i64); break;
        case 'B': SCAN_TYPE(uint64_t, num_u8); break;
        case 'H': SCAN_TYPE(uint64_t, num_u16); break;
        case 'I': SCAN_TYPE(uint64_t, num_u32); break;
        case 'Q': SCAN_TYPE(uint64_t, num_u64); break;
        case 'f': SCAN_TYPE(double, num_f32); break;
        case 'd': SCAN_TYPE(double, num_f64); break;
    }
}
