#include "native.h"

#include <cblas.h>
#include <float.h>
#include <limits.h>
#include <math.h>

_Static_assert(sizeof(double) == 8 && DBL_MANT_DIG == 53 && DBL_MAX_EXP == 1024,
               "Numeric requires IEEE float64 doubles");

static int eligible(const NumView *view, Py_ssize_t width, size_t alignment)
{
    return view->stride == width && (uintptr_t)view->data % alignment == 0;
}

static double dot(const NumView *left, const NumView *right, char format)
{
    if (left->length == 0) {
        return 0.0;
    }
    const int within_blas = left->length <= INT_MAX;
    if (format == 'f') {
        if (within_blas && eligible(left, sizeof(float), _Alignof(float)) &&
            eligible(right, sizeof(float), _Alignof(float))) {
            return scipy_cblas_sdot((blasint)left->length, (const float *)left->data, 1,
                             (const float *)right->data, 1);
        }

        float total = 0.0f;
        for (Py_ssize_t i = 0; i < left->length; ++i) {
            total += num_f32(left->data + i * left->stride) *
                     num_f32(right->data + i * right->stride);
        }
        return total;
    }

    if (within_blas && eligible(left, sizeof(double), _Alignof(double)) &&
        eligible(right, sizeof(double), _Alignof(double))) {
        return scipy_cblas_ddot((blasint)left->length, (const double *)left->data, 1,
                         (const double *)right->data, 1);
    }

    double total = 0.0;
    for (Py_ssize_t i = 0; i < left->length; ++i) {
        total += num_f64(left->data + i * left->stride) *
                 num_f64(right->data + i * right->stride);
    }
    return total;
}

PyObject *num_dot(PyObject *self, PyObject *args)
{
    (void)self;
    const char *format;
    PyObject *a, *b;
    NumView left = {0}, right = {0};

    if (!PyArg_ParseTuple(args, "sOO", &format, &a, &b)) {
        return NULL;
    }
    const char kind = format[0];
    if ((kind != 'f' && kind != 'd') || format[1] != '\0') {
        PyErr_SetString(PyExc_TypeError, "Numeric dot requires float32 or float64 vectors");
        return NULL;
    }
    const Py_ssize_t width = num_itemsize(kind);
    if (num_view_open(&left, a, kind, width) < 0) {
        return NULL;
    }
    if (num_view_open(&right, b, kind, width) < 0 || num_same_length(&left, &right) < 0) {
        num_view_close(&right);
        num_view_close(&left);
        return NULL;
    }

    double result;
    Py_BEGIN_ALLOW_THREADS
    result = dot(&left, &right, kind);
    Py_END_ALLOW_THREADS
    num_view_close(&right);
    num_view_close(&left);
    return PyFloat_FromDouble(result);
}

static double norm(const NumView *values, char format)
{
    const Py_ssize_t n = values->length;
    if (n == 0) {
        return 0.0;
    }
    if (n <= INT_MAX) {
        if (format == 'f' && eligible(values, sizeof(float), _Alignof(float))) {
            return scipy_cblas_snrm2((blasint)n, (const float *)values->data, 1);
        }
        if (format == 'd' && eligible(values, sizeof(double), _Alignof(double))) {
            return scipy_cblas_dnrm2((blasint)n, (const double *)values->data, 1);
        }
    }

    /* Scaled sum of squares avoids intermediate overflow and underflow. */
    double scale = 0.0, sum = 1.0;
    int infinite = 0;
    for (Py_ssize_t i = 0; i < n; ++i) {
        const char *entry = values->data + i * values->stride;
        const double x = fabs(format == 'f' ? num_f32(entry) : num_f64(entry));
        if (isnan(x)) {
            return NAN;
        }
        if (isinf(x)) {
            infinite = 1;
        } else if (x != 0.0) {
            if (x > scale) {
                const double ratio = scale / x;
                sum = 1.0 + sum * ratio * ratio;
                scale = x;
            } else {
                const double ratio = x / scale;
                sum += ratio * ratio;
            }
        }
    }
    return infinite ? INFINITY : scale * sqrt(sum);
}

PyObject *num_norm(PyObject *self, PyObject *args)
{
    (void)self;
    const char *format;
    PyObject *input;
    NumView values = {0};
    if (!PyArg_ParseTuple(args, "sO", &format, &input)) {
        return NULL;
    }
    const char kind = format[0];
    if ((kind != 'f' && kind != 'd') || format[1] != '\0') {
        PyErr_SetString(PyExc_TypeError, "Numeric norm requires a floating array");
        return NULL;
    }
    if (num_view_open(&values, input, kind, num_itemsize(kind)) < 0) {
        return NULL;
    }
    double result;
    Py_BEGIN_ALLOW_THREADS
    result = norm(&values, kind);
    Py_END_ALLOW_THREADS
    num_view_close(&values);
    return PyFloat_FromDouble(result);
}
