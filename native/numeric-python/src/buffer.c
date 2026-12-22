#include "native.h"

#include <float.h>
#include <math.h>

_Static_assert(sizeof(float) == 4 && FLT_MANT_DIG == 24 && FLT_MAX_EXP == 128,
               "Numeric requires IEEE float32");

Py_ssize_t num_itemsize(char format)
{
    switch (format) {
        case '?': return 1;
        case 'b': return sizeof(int8_t);
        case 'h': return sizeof(int16_t);
        case 'i': return sizeof(int32_t);
        case 'q': return sizeof(int64_t);
        case 'B': return sizeof(uint8_t);
        case 'H': return sizeof(uint16_t);
        case 'I': return sizeof(uint32_t);
        case 'Q': return sizeof(uint64_t);
        case 'f': return sizeof(float);
        case 'd': return sizeof(double);
        default: return 0;
    }
}

int num_unsigned(char format)
{
    return format == 'B' || format == 'H' || format == 'I' || format == 'Q';
}

static int matches(const char *actual, char format)
{
    return actual != NULL && actual[0] != '\0' && actual[1] == '\0' &&
           (actual[0] == format ||
            (actual[0] == 'l' && (format == 'i' || format == 'q')) ||
            (actual[0] == 'L' && (format == 'I' || format == 'Q')));
}

int num_view_open(NumBuffer *result, PyObject *input, char format, Py_ssize_t size)
{
    Py_buffer *view = &result->view;
    if (PyObject_GetBuffer(input, view, PyBUF_FORMAT | PyBUF_STRIDES) < 0) {
        return -1;
    }
    if (view->ndim != 1) {
        PyErr_SetString(PyExc_ValueError, "Numeric requires a one-dimensional buffer");
    } else if (size == 0 || !matches(view->format, format) || view->itemsize != size ||
               view->suboffsets != NULL) {
        PyErr_SetString(PyExc_TypeError, "Unexpected native Numeric buffer format");
    } else {
        result->span.data = view->buf;
        result->span.length = view->shape[0];
        result->span.stride = view->strides[0];
        return 0;
    }
    PyBuffer_Release(view);
    return -1;
}

int num_same_length(const NumBuffer *left, const NumBuffer *right)
{
    if (left->span.length == right->span.length) {
        return 0;
    }
    PyErr_SetString(PyExc_ValueError, "Numeric operands must have the same length");
    return -1;
}

void num_view_close(NumBuffer *value)
{
    if (value->view.obj != NULL) {
        PyBuffer_Release(&value->view);
    }
}

#define STORE_SCALAR(member, type, valid, name)                             \
    if (!(valid)) {                                                        \
        PyErr_SetString(PyExc_OverflowError, "Scalar is outside the " name " range");\
        return -1;                                                         \
    }                                                                      \
    scalar->member = (type)value;                                         \
    return 0

static int read_integer(NumScalar *scalar, PyObject *input, char format)
{
    if (num_unsigned(format)) {
        const unsigned long long value = PyLong_AsUnsignedLongLong(input);
        if (PyErr_Occurred()) {
            return -1;
        }
        switch (format) {
            case 'B': STORE_SCALAR(u8, uint8_t, value <= UINT8_MAX, "uint8");
            case 'H': STORE_SCALAR(u16, uint16_t, value <= UINT16_MAX, "uint16");
            case 'I': STORE_SCALAR(u32, uint32_t, value <= UINT32_MAX, "uint32");
            case 'Q': STORE_SCALAR(u64, uint64_t, 1, "uint64");
        }
    } else {
        const long long value = PyLong_AsLongLong(input);
        if (PyErr_Occurred()) {
            return -1;
        }
        switch (format) {
            case 'b': STORE_SCALAR(i8, int8_t, value >= INT8_MIN && value <= INT8_MAX, "int8");
            case 'h': STORE_SCALAR(i16, int16_t,
                                   value >= INT16_MIN && value <= INT16_MAX, "int16");
            case 'i': STORE_SCALAR(i32, int32_t,
                                   value >= INT32_MIN && value <= INT32_MAX, "int32");
            case 'q': STORE_SCALAR(i64, int64_t, 1, "int64");
        }
    }
    PyErr_SetString(PyExc_TypeError, "Scalar does not match the Numeric dtype");
    return -1;
}

static int read_scalar(NumScalar *scalar, PyObject *input, char format)
{
    if (format == '?' && PyBool_Check(input)) {
        scalar->boolean = input == Py_True;
        return 0;
    }
    if (format != '?' && format != 'f' && format != 'd' &&
        PyLong_Check(input) && !PyBool_Check(input)) {
        return read_integer(scalar, input, format);
    }
    if ((format == 'f' || format == 'd') &&
        (PyFloat_Check(input) || (PyLong_Check(input) && !PyBool_Check(input)))) {
        const double value = PyFloat_AsDouble(input);
        if (PyErr_Occurred()) {
            return -1;
        }
        if (format == 'f') {
            if (isfinite(value) && fabs(value) > FLT_MAX) {
                PyErr_SetString(PyExc_OverflowError, "Scalar is outside the float32 range");
                return -1;
            }
            scalar->f32 = (float)value;
        } else {
            scalar->f64 = value;
        }
        return 0;
    }
    PyErr_SetString(PyExc_TypeError, "Scalar does not match the Numeric dtype");
    return -1;
}

int num_operand_open(NumBuffer *result, NumScalar *storage, PyObject *input,
                     char format, const NumBuffer *left)
{
    if (PyObject_CheckBuffer(input)) {
        if (num_view_open(result, input, format, num_itemsize(format)) < 0) {
            return -1;
        }
        return num_same_length(left, result);
    }
    if (read_scalar(storage, input, format) < 0) {
        return -1;
    }
    result->span.data = (const char *)storage;
    result->span.length = left->span.length;
    result->span.stride = 0;
    return 0;
}

PyObject *num_output(Py_ssize_t length, Py_ssize_t itemsize)
{
    if (length > PY_SSIZE_T_MAX / itemsize) {
        return PyErr_NoMemory();
    }
    return PyBytes_FromStringAndSize(NULL, length * itemsize);
}
