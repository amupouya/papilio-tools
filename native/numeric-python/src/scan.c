#include "native.h"

PyObject *num_scan(PyObject *self, PyObject *args)
{
    (void)self;
    const char *format;
    int product;
    PyObject *input;
    NumBuffer values = {0};
    if (!PyArg_ParseTuple(args, "sOp", &format, &input, &product)) {
        return NULL;
    }
    const char kind = format[0];
    const Py_ssize_t width = num_itemsize(kind);
    if (width == 0 || kind == '?' || format[1] != '\0') {
        PyErr_SetString(PyExc_TypeError, "Numeric prefix operations require numeric arrays");
        return NULL;
    }
    if (num_view_open(&values, input, kind, width) < 0) {
        return NULL;
    }
    const Py_ssize_t out_width = kind == 'f' || kind == 'd' ? sizeof(double) : sizeof(uint64_t);
    PyObject *result = num_output(values.span.length, out_width);
    if (result != NULL) {
        char *out = PyBytes_AsString(result);
        Py_BEGIN_ALLOW_THREADS
        num_scan_values(values.span, kind, product, out);
        Py_END_ALLOW_THREADS
    }
    num_view_close(&values);
    return result;
}
