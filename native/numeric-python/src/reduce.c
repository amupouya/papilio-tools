#include "native.h"

static PyObject *make_result(NumReduction op, char kind, const NumResult *result)
{
    if (op == NUM_REDUCE_ANY || op == NUM_REDUCE_ALL) {
        return PyBool_FromLong(result->boolean);
    }
    if (op == NUM_REDUCE_NNZ) {
        return PyLong_FromSsize_t(result->count);
    }
    if (op >= NUM_REDUCE_MIN && op <= NUM_REDUCE_ARGMAX && op != NUM_REDUCE_MEAN &&
        result->index < 0) {
        PyErr_SetString(PyExc_ValueError, "Numeric needs a selected value for this reduction");
        return NULL;
    }
    if (op == NUM_REDUCE_ARGMIN || op == NUM_REDUCE_ARGMAX) {
        return PyLong_FromSsize_t(result->index);
    }
    if (kind == 'f' || kind == 'd' || op == NUM_REDUCE_MEAN ||
        op == NUM_REDUCE_VAR || op == NUM_REDUCE_STD) {
        return PyFloat_FromDouble(result->real);
    }
    if (num_unsigned(kind)) {
        return PyLong_FromUnsignedLongLong(result->bits);
    }
    return PyLong_FromLongLong(op == NUM_REDUCE_MIN || op == NUM_REDUCE_MAX
                              ? result->integer : num_signed64(result->bits));
}

PyObject *num_reduce(PyObject *self, PyObject *args)
{
    (void)self;
    const char *operation, *format;
    PyObject *input, *where;
    Py_ssize_t ddof;
    NumBuffer values = {0}, mask = {0};
    if (!PyArg_ParseTuple(args, "ssOOn", &operation, &format, &input, &where, &ddof)) {
        return NULL;
    }
    const char kind = format[0];
    const NumReduction op = num_parse_reduction(operation);
    if (op == NUM_REDUCE_INVALID || num_itemsize(kind) == 0 || format[1] != '\0' ||
        (kind == '?' && op != NUM_REDUCE_SUM && op != NUM_REDUCE_ANY &&
         op != NUM_REDUCE_ALL && op != NUM_REDUCE_NNZ)) {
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

    NumResult result;
    Py_BEGIN_ALLOW_THREADS
    num_reduce_values(op, kind, &values.span, masked ? &mask.span : NULL, ddof, &result);
    Py_END_ALLOW_THREADS
    num_view_close(&mask);
    num_view_close(&values);
    return make_result(op, kind, &result);
}
