#include "native.h"

PyObject *num_quantile(PyObject *self, PyObject *args)
{
    (void)self;
    const char *format;
    PyObject *input, *where;
    double q;
    NumBuffer values = {0}, mask = {0};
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
    if (values.span.length == 0) {
        PyErr_SetString(PyExc_ValueError, "Numeric quantile needs a selected value");
        goto close;
    }
    if ((size_t)values.span.length > SIZE_MAX / sizeof(uint64_t) ||
        (scratch = PyMem_Malloc((size_t)values.span.length * sizeof(uint64_t))) == NULL) {
        PyErr_NoMemory();
        goto close;
    }
    size_t count = 0;
    double value;
    Py_BEGIN_ALLOW_THREADS
    value = num_select_quantile(kind, &values.span, masked ? &mask.span : NULL,
                                q, scratch, &count);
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
