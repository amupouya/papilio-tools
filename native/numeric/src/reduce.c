#include "load.h"

#include <float.h>
#include <math.h>

NumReduction num_parse_reduction(const char *name)
{
    static const char *names[] = {
        "sum", "prod", "min", "max", "mean", "argmin", "argmax",
        "any", "all", "nnz", "var", "std",
    };
    for (int i = 0; i < NUM_REDUCE_INVALID; ++i) {
        if (strcmp(name, names[i]) == 0) {
            return (NumReduction)i;
        }
    }
    return NUM_REDUCE_INVALID;
}

static int read_bool(const char *value) { return *value != 0; }

typedef struct {
    long double scale;
    long double mean;
    long double m2;
} Moments;

static inline void add_moment(Moments *moments, long double value, ptrdiff_t count)
{
    const double magnitude = fabs((double)value);
    // Keep moments in power-of-two units so differences and squares stay
    // representable even when double and long double have the same range.
    if (magnitude > 0.0 && (moments->scale == 0.0L ||
                            0.5 * magnitude > moments->scale)) {
        int exponent;
        (void)frexp(magnitude, &exponent);
        const long double scale = ldexp(0.5, exponent);
        const long double ratio = moments->scale / scale;
        moments->mean *= ratio;
        moments->m2 *= ratio * ratio;
        moments->scale = scale;
    }

    const long double x = moments->scale != 0.0L ? value / moments->scale : 0.0L;
    const long double delta = x - moments->mean;
    const long double weight = 1.0L / (long double)count;
    moments->mean += delta * weight;
    moments->m2 += delta * delta * (1.0L - weight);
}

#define VISIT(T, read, ...)                                                         \
    for (ptrdiff_t i = 0; i < values->length; ++i) {                                \
        if (mask != NULL && !mask->data[i * mask->stride]) { continue; }            \
        const T x = read(values->data + i * values->stride);                        \
        __VA_ARGS__                                                                 \
    }

#define COMMON(T, read)                                                             \
    case NUM_REDUCE_ANY:                                                            \
        VISIT(T, read, if (x != 0) { result->boolean = 1; return; })                \
        return;                                                                     \
    case NUM_REDUCE_ALL:                                                            \
        VISIT(T, read, if (x == 0) { return; })                                     \
        result->boolean = 1;                                                        \
        return;                                                                     \
    case NUM_REDUCE_NNZ:                                                            \
        VISIT(T, read, result->count += x != 0;)                                    \
        return;                                                                     \
    case NUM_REDUCE_MEAN:                                                           \
        VISIT(T, read, result->real += (double)x; ++result->count;)                 \
        result->real = result->count ? result->real / (double)result->count : NAN;  \
        return;                                                                     \
    case NUM_REDUCE_VAR:                                                            \
    case NUM_REDUCE_STD: {                                                          \
        Moments moments = {0};                                                      \
        VISIT(T, read,                                                              \
            if (!isfinite((double)x)) { result->real = NAN; return; }               \
            add_moment(&moments, (long double)x, ++result->count);                  \
        )                                                                           \
        if (result->count <= ddof) { result->real = NAN; return; }                  \
        const long double variance =                                                \
            moments.m2 / (long double)(result->count - ddof);                       \
        const long double metric = moments.scale *                                  \
            (op == NUM_REDUCE_STD ? sqrtl(variance) : variance * moments.scale);    \
        result->real = metric > DBL_MAX ? INFINITY : (double)metric;                \
        return;                                                                     \
    }

#define INT_REDUCE(name, T, read, selected)                                         \
    static void name(NumReduction op, const NumView *values, const NumView *mask,   \
                     ptrdiff_t ddof, NumResult *result)                             \
    {                                                                               \
        switch (op) {                                                               \
            case NUM_REDUCE_SUM:                                                    \
                VISIT(T, read, result->bits += (uint64_t)x;)                        \
                return;                                                             \
            case NUM_REDUCE_PROD:                                                   \
                result->bits = 1;                                                   \
                VISIT(T, read, result->bits *= (uint64_t)x;)                        \
                return;                                                             \
            case NUM_REDUCE_MIN: case NUM_REDUCE_MAX: case NUM_REDUCE_ARGMIN: case NUM_REDUCE_ARGMAX: {\
                const int minimum = op == NUM_REDUCE_MIN || op == NUM_REDUCE_ARGMIN;\
                VISIT(T, read,                                                      \
                    if (result->index < 0 ||                                        \
                        (minimum ? x < result->selected : x > result->selected)) {  \
                        result->selected = x;                                       \
                        result->index = i;                                          \
                    }                                                               \
                )                                                                   \
                return;                                                             \
            }                                                                       \
            COMMON(T, read);                                                        \
            default: return;                                                        \
        }                                                                           \
    }

#define REAL_REDUCE(name, T, read)                                                  \
    static void name(NumReduction op, const NumView *values, const NumView *mask,   \
                     ptrdiff_t ddof, NumResult *result)                             \
    {                                                                               \
        switch (op) {                                                               \
            case NUM_REDUCE_SUM:                                                    \
                VISIT(T, read, result->real += (double)x;)                          \
                return;                                                             \
            case NUM_REDUCE_PROD:                                                   \
                result->real = 1.0;                                                 \
                VISIT(T, read, result->real *= (double)x;)                          \
                return;                                                             \
            case NUM_REDUCE_MIN: case NUM_REDUCE_MAX: case NUM_REDUCE_ARGMIN: case NUM_REDUCE_ARGMAX: {\
                const int minimum = op == NUM_REDUCE_MIN || op == NUM_REDUCE_ARGMIN;\
                const int position = op == NUM_REDUCE_ARGMIN || op == NUM_REDUCE_ARGMAX;\
                VISIT(T, read,                                                      \
                    if (isnan(x)) {                                                 \
                        result->real = x; result->index = i; return;                \
                    }                                                               \
                    if (result->index < 0 ||                                        \
                        (minimum ? x < result->real : x > result->real)) {          \
                        result->real = x; result->index = i;                        \
                    } else if (!position && x == 0 && result->real == 0 &&          \
                               (minimum ? signbit(x) : !signbit(x))) {              \
                        result->real = x;                                           \
                    }                                                               \
                )                                                                   \
                return;                                                             \
            }                                                                       \
            COMMON(T, read);                                                        \
            default: return;                                                        \
        }                                                                           \
    }

INT_REDUCE(reduce_bool, int, read_bool, integer)
INT_REDUCE(reduce_i8, int8_t, num_i8, integer)
INT_REDUCE(reduce_i16, int16_t, num_i16, integer)
INT_REDUCE(reduce_i32, int32_t, num_i32, integer)
INT_REDUCE(reduce_i64, int64_t, num_i64, integer)
INT_REDUCE(reduce_u8, uint8_t, num_u8, bits)
INT_REDUCE(reduce_u16, uint16_t, num_u16, bits)
INT_REDUCE(reduce_u32, uint32_t, num_u32, bits)
INT_REDUCE(reduce_u64, uint64_t, num_u64, bits)
REAL_REDUCE(reduce_f32, float, num_f32)
REAL_REDUCE(reduce_f64, double, num_f64)

typedef void (*NumReduce)(NumReduction, const NumView *, const NumView *, ptrdiff_t, NumResult *);

static NumReduce reduce_kernel(char format)
{
    switch (format) {
        case '?': return reduce_bool;
        case 'b': return reduce_i8;
        case 'h': return reduce_i16;
        case 'i': return reduce_i32;
        case 'q': return reduce_i64;
        case 'B': return reduce_u8;
        case 'H': return reduce_u16;
        case 'I': return reduce_u32;
        case 'Q': return reduce_u64;
        case 'f': return reduce_f32;
        case 'd': return reduce_f64;
        default: return NULL;
    }
}

static uint64_t sum_where_i32(const NumView *data, const NumView *mask)
{
    uint64_t total = 0;
    for (ptrdiff_t i = 0; i < data->length; ++i) {
        const int32_t value = num_i32(data->data + i * (ptrdiff_t)sizeof(int32_t));
        total += mask->data[i] ? (uint64_t)(int64_t)value : 0;
    }
    return total;
}

void num_reduce_values(NumReduction op, char kind, const NumView *values,
                       const NumView *mask, ptrdiff_t ddof, NumResult *result)
{
    *result = (NumResult){.index = -1};
    if (op == NUM_REDUCE_SUM && kind == 'i' && mask &&
        values->stride == (ptrdiff_t)sizeof(int32_t) && mask->stride == 1) {
        result->bits = sum_where_i32(values, mask);
    } else {
        NumReduce kernel = reduce_kernel(kind);
        kernel(op, values, mask, ddof, result);
    }
}
