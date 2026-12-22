#include "native.h"

PyObject *num_cast(PyObject *self, PyObject *args)
{
    (void)self;
    const char *from, *to;
    PyObject *input;
    NumBuffer values = {0};
    if (!PyArg_ParseTuple(args, "ssO", &from, &to, &input)) {
        return NULL;
    }
    const Py_ssize_t from_width = num_itemsize(from[0]);
    const Py_ssize_t to_width = num_itemsize(to[0]);
    if (from_width == 0 || to_width == 0 || from[1] != '\0' || to[1] != '\0') {
        PyErr_SetString(PyExc_TypeError, "Unsupported Numeric cast");
        return NULL;
    }
    if (num_view_open(&values, input, from[0], from_width) < 0) {
        return NULL;
    }
    PyObject *result = num_output(values.span.length, to_width);
    if (result != NULL) {
        char *out = PyBytes_AsString(result);
        int error;
        Py_BEGIN_ALLOW_THREADS
        error = num_cast_values(&values.span, from[0], to[0], out);
        Py_END_ALLOW_THREADS
        if (error != 0) {
            Py_CLEAR(result);
            PyErr_SetString(PyExc_OverflowError, "Value is outside the target Numeric dtype");
        }
    }
    num_view_close(&values);
    return result;
}
