#include "native.h"

PyObject *num_binary(PyObject *self, PyObject *args)
{
    (void)self;
    const char *operation, *format;
    PyObject *a, *b;
    NumBuffer left = {0}, right = {0};
    NumScalar scalar;
    PyObject *result = NULL;
    if (!PyArg_ParseTuple(args, "ssOO", &operation, &format, &a, &b)) {
        return NULL;
    }
    const NumOp op = num_parse_op(operation);
    const char kind = format[0];
    NumBinary kernel = num_binary_kernel(kind);
    if (kernel == NULL || format[1] != '\0' || op == NUM_INVALID) {
        PyErr_SetString(PyExc_TypeError, "Unsupported Numeric binary operation");
        return NULL;
    }
    const Py_ssize_t width = num_itemsize(kind);
    const int comparison = op >= NUM_EQ && op <= NUM_GE;
    const int int_div = op == NUM_DIV && kind != 'f' && kind != 'd';
    const Py_ssize_t size = comparison ? 1 : int_div ? (Py_ssize_t)sizeof(double) : width;

    if (num_view_open(&left, a, kind, width) == 0 &&
        num_operand_open(&right, &scalar, b, kind, &left) == 0) {
        result = num_output(left.span.length, size);
        if (result != NULL) {
            char *out = PyBytes_AsString(result);
            int error;
            Py_BEGIN_ALLOW_THREADS
            error = kernel(op, &left.span, &right.span, out);
            Py_END_ALLOW_THREADS
            if (error != 0) {
                Py_CLEAR(result);
                if (error == -1) {
                    PyErr_SetString(PyExc_ZeroDivisionError, "Numeric integer division by zero");
                } else {
                    PyErr_SetString(PyExc_TypeError, "Operation is not supported for this dtype");
                }
            }
        }
    }
    num_view_close(&right);
    num_view_close(&left);
    return result;
}

PyObject *num_unary(PyObject *self, PyObject *args)
{
    (void)self;
    const char *operation, *format;
    PyObject *input;
    NumBuffer data = {0};
    if (!PyArg_ParseTuple(args, "ssO", &operation, &format, &input)) {
        return NULL;
    }
    const char kind = format[0];
    const Py_ssize_t width = num_itemsize(kind);
    const NumOp op = num_parse_op(operation);
    const int real = kind == 'f' || kind == 'd';
    const int math = op >= NUM_SQRT && op <= NUM_ISFINITE;
    if (width == 0 || format[1] != '\0' ||
        (kind == '?' ? op != NUM_NOT : op != NUM_ABS && op != NUM_NEG && !(real && math))) {
        PyErr_SetString(PyExc_TypeError, "Unsupported Numeric unary operation");
        return NULL;
    }
    if (num_view_open(&data, input, kind, width) < 0) {
        return NULL;
    }
    const int predicate = op >= NUM_ISNAN && op <= NUM_ISFINITE;
    PyObject *result = num_output(data.span.length, predicate ? 1 : width);
    if (result != NULL) {
        char *out = PyBytes_AsString(result);
        Py_BEGIN_ALLOW_THREADS
        num_unary_values(op, kind, data.span, out);
        Py_END_ALLOW_THREADS
    }
    num_view_close(&data);
    return result;
}

PyObject *num_clip(PyObject *self, PyObject *args)
{
    (void)self;
    const char *format;
    PyObject *input, *lo, *hi;
    NumBuffer data = {0}, lower = {0}, upper = {0};
    NumScalar lo_value, hi_value;
    PyObject *result = NULL;
    if (!PyArg_ParseTuple(args, "sOOO", &format, &input, &lo, &hi)) {
        return NULL;
    }
    const char kind = format[0];
    const Py_ssize_t width = num_itemsize(kind);
    if (width == 0 || kind == '?' || format[1] != '\0' ||
        PyObject_CheckBuffer(lo) || PyObject_CheckBuffer(hi)) {
        PyErr_SetString(PyExc_TypeError, "Numeric clip requires numeric scalar bounds");
        return NULL;
    }
    if (num_view_open(&data, input, kind, width) == 0 &&
        num_operand_open(&lower, &lo_value, lo, kind, &data) == 0 &&
        num_operand_open(&upper, &hi_value, hi, kind, &data) == 0) {
        result = num_output(data.span.length, width);
        if (result != NULL) {
            char *out = PyBytes_AsString(result);
            int error;
            Py_BEGIN_ALLOW_THREADS
            error = num_clip_values(kind, data.span, lower.span, upper.span, out);
            Py_END_ALLOW_THREADS
            if (error != 0) {
                PyErr_SetString(PyExc_ValueError, "Numeric clip lower bound exceeds upper bound");
                Py_CLEAR(result);
            }
        }
    }
    num_view_close(&data);
    return result;
}
