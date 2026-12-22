#include "native.h"

#include <math.h>
#include <stdlib.h>

/* Three-way quickselect avoids repeatedly partitioning equal keys. Limit
   partition depth and sort the remainder on small or adversarial inputs. */
#define ORDER_STATS(name, T)                                                \
    static int compare_##name(const void *left, const void *right)          \
    {                                                                       \
        const T x = *(const T *)left, y = *(const T *)right;                 \
        return (x > y) - (x < y);                                           \
    }                                                                       \
    static T select_##name(T *items, size_t count, size_t k)                 \
    {                                                                       \
        size_t lo = 0, hi = count, budget = 0;                               \
        for (size_t n = count; n > 1; n /= 2) { budget += 2; }                \
        while (hi - lo > 24 && budget != 0) {                               \
            --budget;                                                       \
            T a = items[lo], b = items[lo + (hi - lo) / 2], c = items[hi - 1];\
            if (a > b) { const T tmp = a; a = b; b = tmp; }                   \
            const T pivot = c < a ? a : c < b ? c : b;                        \
            size_t lt = lo, i = lo, gt = hi;                                 \
            while (i < gt) {                                                 \
                const T x = items[i];                                       \
                if (x < pivot) { items[i++] = items[lt]; items[lt++] = x; }  \
                else if (x > pivot) { items[i] = items[--gt]; items[gt] = x; }\
                else { ++i; }                                               \
            }                                                               \
            if (k < lt) { hi = lt; }                                         \
            else if (k >= gt) { lo = gt; }                                   \
            else { return pivot; }                                          \
        }                                                                   \
        qsort(items + lo, hi - lo, sizeof(T), compare_##name);                \
        return items[k];                                                     \
    }                                                                       \
    static double quantile_##name(T *items, size_t n, double q)             \
    {                                                                       \
        const long double rank = (long double)q * (n - 1);                   \
        const size_t k = (size_t)rank;                                       \
        const long double fraction = rank - k;                               \
        const T a = select_##name(items, n, k);                              \
        if (fraction == 0) { return (double)a; }                             \
        T b = items[k + 1];                                                  \
        for (size_t i = k + 2; i < n; ++i) {                                 \
            if (items[i] < b) { b = items[i]; }                              \
        }                                                                   \
        return a == b ? (double)a                                           \
                      : (double)((1 - fraction) * (long double)a + fraction * (long double)b);\
    }

ORDER_STATS(signed, int64_t)
ORDER_STATS(unsigned, uint64_t)
ORDER_STATS(real, double)

#define SELECT(T, read, family, has_nan)                                    \
    do {                                                                    \
        T *items = scratch;                                                 \
        for (Py_ssize_t i = 0; i < values->length; ++i) {                     \
            if (mask != NULL && !mask->data[i * mask->stride]) { continue; }\
            const T x = read(values->data + i * values->stride);             \
            if (has_nan) { *count = 1; return NAN; }                         \
            items[(*count)++] = x;                                           \
        }                                                                   \
        return *count ? quantile_##family(items, *count, q) : 0.0;           \
    } while (0)

static double select_quantile(char kind, const NumView *values, const NumView *mask,
                              double q, void *scratch, size_t *count)
{
    switch (kind) {
        case 'b': SELECT(int64_t, num_i8, signed, 0);
        case 'h': SELECT(int64_t, num_i16, signed, 0);
        case 'i': SELECT(int64_t, num_i32, signed, 0);
        case 'q': SELECT(int64_t, num_i64, signed, 0);
        case 'B': SELECT(uint64_t, num_u8, unsigned, 0);
        case 'H': SELECT(uint64_t, num_u16, unsigned, 0);
        case 'I': SELECT(uint64_t, num_u32, unsigned, 0);
        case 'Q': SELECT(uint64_t, num_u64, unsigned, 0);
        case 'f': SELECT(double, num_f32, real, isnan(x));
        case 'd': SELECT(double, num_f64, real, isnan(x));
        default: return NAN;
    }
}

PyObject *num_quantile(PyObject *self, PyObject *args)
{
    (void)self;
    const char *format;
    PyObject *input, *where;
    double q;
    NumView values = {0}, mask = {0};
    if (!PyArg_ParseTuple(args, "sOOd", &format, &input, &where, &q)) {
        return NULL;
    }
    const char kind = format[0];
    const Py_ssize_t width = num_itemsize(kind);
    if (width == 0 || kind == '?' || format[1] != '\0') {
        PyErr_SetString(PyExc_TypeError, "Numeric quantile requires a numeric array");
        return NULL;
    }
    if (!(q >= 0.0 && q <= 1.0)) {
        PyErr_SetString(PyExc_ValueError, "q must be between zero and one");
        return NULL;
    }
    if (num_view_open(&values, input, kind, width) < 0) {
        return NULL;
    }
    void *scratch = NULL;
    PyObject *result = NULL;
    const int masked = where != Py_None;
    if (masked && (num_view_open(&mask, where, '?', 1) < 0 ||
                   num_same_length(&values, &mask) < 0)) {
        goto close;
    }
    if (values.length == 0) {
        PyErr_SetString(PyExc_ValueError, "Numeric quantile needs a selected value");
        goto close;
    }
    if ((size_t)values.length > SIZE_MAX / sizeof(uint64_t) ||
        (scratch = PyMem_Malloc((size_t)values.length * sizeof(uint64_t))) == NULL) {
        PyErr_NoMemory();
        goto close;
    }
    size_t count = 0;
    double value;
    Py_BEGIN_ALLOW_THREADS
    value = select_quantile(kind, &values, masked ? &mask : NULL, q, scratch, &count);
    Py_END_ALLOW_THREADS
    if (count == 0) {
        PyErr_SetString(PyExc_ValueError, "Numeric quantile needs a selected value");
    } else {
        result = PyFloat_FromDouble(value);
    }

close:
    PyMem_Free(scratch);
    num_view_close(&mask);
    num_view_close(&values);
    return result;
}
