#include "native.h"

PyObject *num_dot(PyObject *self, PyObject *args)
{
    (void)self;
    const char *format;
    PyObject *a, *b;
    NumBuffer left = {0}, right = {0};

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
    result = num_dot_values(&left.span, &right.span, kind);
    Py_END_ALLOW_THREADS
    num_view_close(&right);
    num_view_close(&left);
    return PyFloat_FromDouble(result);
}

PyObject *num_norm(PyObject *self, PyObject *args)
{
    (void)self;
    const char *format;
    PyObject *input;
    NumBuffer values = {0};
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
    result = num_norm_values(&values.span, kind);
    Py_END_ALLOW_THREADS
    num_view_close(&values);
    return PyFloat_FromDouble(result);
}
