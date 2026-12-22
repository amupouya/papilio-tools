#include "native.h"

#include <float.h>
#include <math.h>

typedef enum {
    SUM, PROD, MIN, MAX, MEAN, ARGMIN, ARGMAX, ANY, ALL, NNZ, VAR, STD, INVALID
} Op;

typedef struct {
    uint64_t bits;
    int64_t integer;
    double real;
    Py_ssize_t count;
    Py_ssize_t index;
    int boolean;
} Result;

static Op parse_op(const char *name)
{
    static const char *names[] = {
        "sum", "prod", "min", "max", "mean", "argmin", "argmax",
        "any", "all", "nnz", "var", "std",
    };
    for (int i = 0; i < INVALID; ++i) {
        if (strcmp(name, names[i]) == 0) {
            return (Op)i;
        }
    }
    return INVALID;
}

static int read_bool(const char *value) { return *value != 0; }

typedef struct {
    long double scale;
    long double mean;
    long double m2;
} Moments;

static inline void add_moment(Moments *moments, long double value, Py_ssize_t count)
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

#define VISIT(T, read, ...)                                                \
    for (Py_ssize_t i = 0; i < values->length; ++i) {                        \
        if (mask != NULL && !mask->data[i * mask->stride]) { continue; }    \
        const T x = read(values->data + i * values->stride);                \
        __VA_ARGS__                                                        \
    }

#define COMMON(T, read)                                                    \
    case ANY:                                                              \
        VISIT(T, read, if (x != 0) { result->boolean = 1; return; })       \
        return;                                                            \
    case ALL:                                                              \
        VISIT(T, read, if (x == 0) { return; })                            \
        result->boolean = 1;                                               \
        return;                                                            \
    case NNZ:                                                              \
        VISIT(T, read, result->count += x != 0;)                            \
        return;                                                            \
    case MEAN:                                                             \
        VISIT(T, read, result->real += (double)x; ++result->count;)         \
        result->real = result->count ? result->real / (double)result->count : NAN;\
        return;                                                            \
    case VAR:                                                              \
    case STD: {                                                            \
        Moments moments = {0};                                            \
        VISIT(T, read,                                                     \
            if (!isfinite((double)x)) { result->real = NAN; return; }      \
            add_moment(&moments, (long double)x, ++result->count);           \
        )                                                                  \
        if (result->count <= ddof) { result->real = NAN; return; }          \
        const long double variance =                                      \
            moments.m2 / (long double)(result->count - ddof);              \
        const long double metric = moments.scale *                         \
            (op == STD ? sqrtl(variance) : variance * moments.scale);       \
        result->real = metric > DBL_MAX ? INFINITY : (double)metric;        \
        return;                                                            \
    }

#define INT_REDUCE(name, T, read, selected)                                \
    static void name(Op op, const NumView *values, const NumView *mask,     \
                     Py_ssize_t ddof, Result *result)                       \
    {                                                                      \
        switch (op) {                                                      \
            case SUM:                                                      \
                VISIT(T, read, result->bits += (uint64_t)x;)               \
                return;                                                    \
            case PROD:                                                     \
                result->bits = 1;                                         \
                VISIT(T, read, result->bits *= (uint64_t)x;)               \
                return;                                                    \
            case MIN: case MAX: case ARGMIN: case ARGMAX: {                  \
                const int minimum = op == MIN || op == ARGMIN;            \
                VISIT(T, read,                                             \
                    if (result->index < 0 ||                              \
                        (minimum ? x < result->selected : x > result->selected)) {\
                        result->selected = x;                              \
                        result->index = i;                                 \
                    }                                                      \
                )                                                          \
                return;                                                    \
            }                                                              \
            COMMON(T, read);                                               \
            default: return;                                               \
        }                                                                  \
    }

#define REAL_REDUCE(name, T, read)                                          \
    static void name(Op op, const NumView *values, const NumView *mask,      \
                     Py_ssize_t ddof, Result *result)                       \
    {                                                                      \
        switch (op) {                                                      \
            case SUM:                                                      \
                VISIT(T, read, result->real += (double)x;)                 \
                return;                                                    \
            case PROD:                                                     \
                result->real = 1.0;                                       \
                VISIT(T, read, result->real *= (double)x;)                 \
                return;                                                    \
            case MIN: case MAX: case ARGMIN: case ARGMAX: {                  \
                const int minimum = op == MIN || op == ARGMIN;            \
                const int position = op == ARGMIN || op == ARGMAX;         \
                VISIT(T, read,                                             \
                    if (isnan(x)) {                                       \
                        result->real = x; result->index = i; return;      \
                    }                                                      \
                    if (result->index < 0 ||                              \
                        (minimum ? x < result->real : x > result->real)) {  \
                        result->real = x; result->index = i;               \
                    } else if (!position && x == 0 && result->real == 0 &&  \
                               (minimum ? signbit(x) : !signbit(x))) {     \
                        result->real = x;                                 \
                    }                                                      \
                )                                                          \
                return;                                                    \
            }                                                              \
            COMMON(T, read);                                               \
            default: return;                                               \
        }                                                                  \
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

typedef void (*Reduce)(Op, const NumView *, const NumView *, Py_ssize_t, Result *);

static Reduce reduce_kernel(char format)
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
    for (Py_ssize_t i = 0; i < data->length; ++i) {
        const int32_t value = num_i32(data->data + i * (Py_ssize_t)sizeof(int32_t));
        total += mask->data[i] ? (uint64_t)(int64_t)value : 0;
    }
    return total;
}

static PyObject *make_result(Op op, char kind, const Result *result)
{
    if (op == ANY || op == ALL) {
        return PyBool_FromLong(result->boolean);
    }
    if (op == NNZ) {
        return PyLong_FromSsize_t(result->count);
    }
    if (op >= MIN && op <= ARGMAX && op != MEAN && result->index < 0) {
        PyErr_SetString(PyExc_ValueError, "Numeric needs a selected value for this reduction");
        return NULL;
    }
    if (op == ARGMIN || op == ARGMAX) {
        return PyLong_FromSsize_t(result->index);
    }
    if (kind == 'f' || kind == 'd' || op == MEAN || op == VAR || op == STD) {
        return PyFloat_FromDouble(result->real);
    }
    if (num_unsigned(kind)) {
        return PyLong_FromUnsignedLongLong(result->bits);
    }
    return PyLong_FromLongLong(op == MIN || op == MAX
                              ? result->integer : num_signed64(result->bits));
}

PyObject *num_reduce(PyObject *self, PyObject *args)
{
    (void)self;
    const char *operation, *format;
    PyObject *input, *where;
    Py_ssize_t ddof;
    NumView values = {0}, mask = {0};
    if (!PyArg_ParseTuple(args, "ssOOn", &operation, &format, &input, &where, &ddof)) {
        return NULL;
    }
    const char kind = format[0];
    const Op op = parse_op(operation);
    Reduce kernel = reduce_kernel(kind);
    if (op == INVALID || kernel == NULL || format[1] != '\0' ||
        (kind == '?' && op != SUM && op != ANY && op != ALL && op != NNZ)) {
        PyErr_SetString(PyExc_TypeError, "Unsupported Numeric reduction");
        return NULL;
    }
    if (ddof < 0) {
        PyErr_SetString(PyExc_ValueError, "Numeric requires a nonnegative ddof");
        return NULL;
    }
    if (num_view_open(&values, input, kind, num_itemsize(kind)) < 0) {
        return NULL;
    }
    const int masked = where != Py_None;
    if (masked && (num_view_open(&mask, where, '?', 1) < 0 ||
                   num_same_length(&values, &mask) < 0)) {
        num_view_close(&mask);
        num_view_close(&values);
        return NULL;
    }

    Result result = {.index = -1};
    Py_BEGIN_ALLOW_THREADS
    if (op == SUM && kind == 'i' && masked && values.stride == (Py_ssize_t)sizeof(int32_t) &&
        mask.stride == 1) {
        result.bits = sum_where_i32(&values, &mask);
    } else {
        kernel(op, &values, masked ? &mask : NULL, ddof, &result);
    }
    Py_END_ALLOW_THREADS
    num_view_close(&mask);
    num_view_close(&values);
    return make_result(op, kind, &result);
}
