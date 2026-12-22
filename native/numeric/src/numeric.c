#include "load.h"

#include <math.h>

NumOp num_parse_op(const char *name)
{
    static const char *names[] = {
        "add", "sub", "mul", "div", "floordiv", "mod", "neg", "abs",
        "eq", "ne", "lt", "le", "gt", "ge", "and", "or", "xor", "not", "pow",
        "sqrt", "exp", "log", "log1p", "log2", "log10", "sin", "cos", "tan",
        "floor", "ceil", "trunc", "isnan", "isinf", "isfinite",
    };
    for (int i = 0; i < NUM_INVALID; ++i) {
        if (strcmp(name, names[i]) == 0) {
            return (NumOp)i;
        }
    }
    return NUM_INVALID;
}

#define STORE(type, expression)                                                     \
    const type value = (type)(expression);                                          \
    memcpy(out + i * (ptrdiff_t)sizeof(value), &value, sizeof(value))

/* Each switch is outside the data loop. memcpy loads also support unaligned views. */
#define MAP(T, read, Result, expression)                                            \
    for (ptrdiff_t i = 0; i < left->length; ++i) {                                  \
        const T x = read(left->data + i * left->stride);                            \
        const T y = read(right->data + i * right->stride);                          \
        STORE(Result, expression);                                                  \
    }                                                                               \
    return 0

#define COMPARISONS(T, read)                                                        \
    case NUM_EQ: MAP(T, read, char, x == y);                                        \
    case NUM_NE: MAP(T, read, char, x != y);                                        \
    case NUM_LT: MAP(T, read, char, x < y);                                         \
    case NUM_LE: MAP(T, read, char, x <= y);                                        \
    case NUM_GT: MAP(T, read, char, x > y);                                         \
    case NUM_GE: MAP(T, read, char, x >= y)

#define INT_DIVIDE(T, read, U)                                                      \
    case NUM_DIV:                                                                   \
        for (ptrdiff_t i = 0; i < left->length; ++i) {                              \
            const T x = read(left->data + i * left->stride);                        \
            const T y = read(right->data + i * right->stride);                      \
            if (y == 0) {                                                           \
                return -1;                                                          \
            }                                                                       \
            STORE(double, (double)x / (double)y);                                   \
        }                                                                           \
        return 0;                                                                   \
    case NUM_FLOOR_DIV:                                                             \
    case NUM_MOD:                                                                   \
        for (ptrdiff_t i = 0; i < left->length; ++i) {                              \
            const int64_t x = read(left->data + i * left->stride);                  \
            const int64_t y = read(right->data + i * right->stride);                \
            if (y == 0) {                                                           \
                return -1;                                                          \
            }                                                                       \
            /* Avoid signed overflow for INT64_MIN / -1. */                         \
            const int64_t r = y == -1 ? 0 : x % y;                                  \
            const uint64_t q = y == -1 ? 0 - (uint64_t)x : (uint64_t)(x / y);       \
            const int adjust = r != 0 && ((r < 0) != (y < 0));                      \
            STORE(U, op == NUM_MOD ? (uint64_t)(adjust ? r + y : r) : q - adjust);  \
        }                                                                           \
        return 0

#define INT_BINARY(name, T, U, read)                                                \
    static int name(NumOp op, const NumView *left, const NumView *right, char *out) \
    {                                                                               \
        switch (op) {                                                               \
            case NUM_ADD: MAP(T, read, U, (uint64_t)x + (uint64_t)y);               \
            case NUM_SUB: MAP(T, read, U, (uint64_t)x - (uint64_t)y);               \
            case NUM_MUL: MAP(T, read, U, (uint64_t)x * (uint64_t)y);               \
            INT_DIVIDE(T, read, U);                                                 \
            COMPARISONS(T, read);                                                   \
            default: return -2;                                                     \
        }                                                                           \
    }

#define FLOAT_BINARY(name, T, read, power)                                          \
    static int name(NumOp op, const NumView *left, const NumView *right, char *out) \
    {                                                                               \
        switch (op) {                                                               \
            case NUM_ADD: MAP(T, read, T, x + y);                                   \
            case NUM_SUB: MAP(T, read, T, x - y);                                   \
            case NUM_MUL: MAP(T, read, T, x * y);                                   \
            case NUM_DIV: MAP(T, read, T, x / y);                                   \
            case NUM_POW: MAP(T, read, T, power(x, y));                             \
            COMPARISONS(T, read);                                                   \
            default: return -2;                                                     \
        }                                                                           \
    }

INT_BINARY(binary_i32, int32_t, uint32_t, num_i32)
INT_BINARY(binary_i64, int64_t, uint64_t, num_i64)
FLOAT_BINARY(binary_f32, float, num_f32, powf)
FLOAT_BINARY(binary_f64, double, num_f64, pow)
INT_BINARY(binary_i8, int8_t, uint8_t, num_i8)
INT_BINARY(binary_i16, int16_t, uint16_t, num_i16)

#define UNSIGNED_BINARY(name, T, read)                                              \
    static int name(NumOp op, const NumView *left, const NumView *right, char *out) \
    {                                                                               \
        switch (op) {                                                               \
            case NUM_ADD: MAP(T, read, T, (uint64_t)x + (uint64_t)y);               \
            case NUM_SUB: MAP(T, read, T, (uint64_t)x - (uint64_t)y);               \
            case NUM_MUL: MAP(T, read, T, (uint64_t)x * (uint64_t)y);               \
            case NUM_DIV: case NUM_FLOOR_DIV: case NUM_MOD:                         \
                for (ptrdiff_t i = 0; i < left->length; ++i) {                      \
                    const T x = read(left->data + i * left->stride);                \
                    const T y = read(right->data + i * right->stride);              \
                    if (y == 0) { return -1; }                                      \
                    if (op == NUM_DIV) { STORE(double, (double)x / (double)y); }    \
                    else { STORE(T, op == NUM_MOD ? x % y : x / y); }               \
                }                                                                   \
                return 0;                                                           \
            COMPARISONS(T, read);                                                   \
            default: return -2;                                                     \
        }                                                                           \
    }

UNSIGNED_BINARY(binary_u8, uint8_t, num_u8)
UNSIGNED_BINARY(binary_u16, uint16_t, num_u16)
UNSIGNED_BINARY(binary_u32, uint32_t, num_u32)
UNSIGNED_BINARY(binary_u64, uint64_t, num_u64)

static int read_bool(const char *value) { return *value != 0; }

static int binary_bool(NumOp op, const NumView *left, const NumView *right, char *out)
{
    switch (op) {
        case NUM_EQ: MAP(int, read_bool, char, x == y);
        case NUM_NE: MAP(int, read_bool, char, x != y);
        case NUM_AND: MAP(int, read_bool, char, x & y);
        case NUM_OR: MAP(int, read_bool, char, x | y);
        case NUM_XOR: MAP(int, read_bool, char, x ^ y);
        default: return -2;
    }
}

NumBinary num_binary_kernel(char format)
{
    switch (format) {
        case '?': return binary_bool;
        case 'b': return binary_i8;
        case 'h': return binary_i16;
        case 'i': return binary_i32;
        case 'q': return binary_i64;
        case 'B': return binary_u8;
        case 'H': return binary_u16;
        case 'I': return binary_u32;
        case 'Q': return binary_u64;
        case 'f': return binary_f32;
        case 'd': return binary_f64;
        default: return NULL;
    }
}

#define UNARY(T, read, Result, expression)                                          \
    for (ptrdiff_t i = 0; i < data.length; ++i) {                                   \
        const T x = read(data.data + i * data.stride);                              \
        STORE(Result, expression);                                                  \
    }

#define REAL_UNARY(name, T, read, suffix)                                           \
    static void name(NumOp op, NumView data, char *out)                             \
    {                                                                               \
        switch (op) {                                                               \
            case NUM_NEG: UNARY(T, read, T, -x); break;                             \
            case NUM_ABS: UNARY(T, read, T, fabs##suffix(x)); break;                \
            case NUM_SQRT: UNARY(T, read, T, sqrt##suffix(x)); break;               \
            case NUM_EXP: UNARY(T, read, T, exp##suffix(x)); break;                 \
            case NUM_LOG: UNARY(T, read, T, log##suffix(x)); break;                 \
            case NUM_LOG1P: UNARY(T, read, T, log1p##suffix(x)); break;             \
            case NUM_LOG2: UNARY(T, read, T, log2##suffix(x)); break;               \
            case NUM_LOG10: UNARY(T, read, T, log10##suffix(x)); break;             \
            case NUM_SIN: UNARY(T, read, T, sin##suffix(x)); break;                 \
            case NUM_COS: UNARY(T, read, T, cos##suffix(x)); break;                 \
            case NUM_TAN: UNARY(T, read, T, tan##suffix(x)); break;                 \
            case NUM_FLOOR: UNARY(T, read, T, floor##suffix(x)); break;             \
            case NUM_CEIL: UNARY(T, read, T, ceil##suffix(x)); break;               \
            case NUM_TRUNC: UNARY(T, read, T, trunc##suffix(x)); break;             \
            case NUM_ISNAN: UNARY(T, read, char, isnan(x) != 0); break;             \
            case NUM_ISINF: UNARY(T, read, char, isinf(x) != 0); break;             \
            case NUM_ISFINITE: UNARY(T, read, char, isfinite(x) != 0); break;       \
            default: break;                                                         \
        }                                                                           \
    }

REAL_UNARY(unary_f32, float, num_f32, f)
REAL_UNARY(unary_f64, double, num_f64, )

void num_unary_values(NumOp op, char kind, NumView data, char *out)
{
    switch (kind) {
        case '?': UNARY(int, read_bool, char, !x); break;
        case 'b': UNARY(int8_t, num_i8, uint8_t,
                        (op == NUM_NEG || x < 0) ? 0 - (uint64_t)x : (uint64_t)x); break;
        case 'h': UNARY(int16_t, num_i16, uint16_t,
                        (op == NUM_NEG || x < 0) ? 0 - (uint64_t)x : (uint64_t)x); break;
        case 'i': UNARY(int32_t, num_i32, uint32_t,
                        (op == NUM_NEG || x < 0) ? 0 - (uint64_t)x : (uint64_t)x); break;
        case 'q': UNARY(int64_t, num_i64, uint64_t,
                        (op == NUM_NEG || x < 0) ? 0 - (uint64_t)x : (uint64_t)x); break;
        case 'B': UNARY(uint8_t, num_u8, uint8_t, op == NUM_NEG ? 0 - (uint64_t)x : x); break;
        case 'H': UNARY(uint16_t, num_u16, uint16_t, op == NUM_NEG ? 0 - (uint64_t)x : x); break;
        case 'I': UNARY(uint32_t, num_u32, uint32_t, op == NUM_NEG ? 0 - (uint64_t)x : x); break;
        case 'Q': UNARY(uint64_t, num_u64, uint64_t, op == NUM_NEG ? 0 - x : x); break;
        case 'f': unary_f32(op, data, out); break;
        case 'd': unary_f64(op, data, out); break;
    }
}

#define CLIP(T, read, invalid, nan_value)                                           \
    const T low = read(lower.data);                                                 \
    const T high = read(upper.data);                                                \
    if (low > high) { return -1; }                                                  \
    UNARY(T, read, T, (invalid) ? (nan_value) : x < low ? low : x > high ? high : x)

int num_clip_values(char kind, NumView data, NumView lower, NumView upper, char *out)
{
    switch (kind) {
        case 'b': { CLIP(int8_t, num_i8, 0, 0); break; }
        case 'h': { CLIP(int16_t, num_i16, 0, 0); break; }
        case 'i': { CLIP(int32_t, num_i32, 0, 0); break; }
        case 'q': { CLIP(int64_t, num_i64, 0, 0); break; }
        case 'B': { CLIP(uint8_t, num_u8, 0, 0); break; }
        case 'H': { CLIP(uint16_t, num_u16, 0, 0); break; }
        case 'I': { CLIP(uint32_t, num_u32, 0, 0); break; }
        case 'Q': { CLIP(uint64_t, num_u64, 0, 0); break; }
        case 'f': { CLIP(float, num_f32, isnan(low) || isnan(high), NAN); break; }
        case 'd': { CLIP(double, num_f64, isnan(low) || isnan(high), NAN); break; }
    }
    return 0;
}
