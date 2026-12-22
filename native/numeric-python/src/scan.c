#include "native.h"

/* Wide arithmetic avoids signed overflow for integer prefixes. */
#define SCAN(Output, read, operation, initial)                             \
    Output acc = initial;                                                  \
    for (Py_ssize_t i = 0; i < values.length; ++i) {                        \
        acc operation (Output)read(values.data + i * values.stride);       \
        memcpy(out + i * (Py_ssize_t)sizeof(acc), &acc, sizeof(acc));        \
    }

#define SCAN_TYPE(Output, read)                                            \
    if (product) { SCAN(Output, read, *=, 1); }                            \
    else { SCAN(Output, read, +=, 0); }

PyObject *num_scan(PyObject *self, PyObject *args)
{
    (void)self;
    const char *format;
    int product;
    PyObject *input;
    NumView values = {0};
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
    PyObject *result = num_output(values.length, out_width);
    if (result != NULL) {
        char *out = PyBytes_AsString(result);
        Py_BEGIN_ALLOW_THREADS
        switch (kind) {
            case 'b': SCAN_TYPE(uint64_t, num_i8); break;
            case 'h': SCAN_TYPE(uint64_t, num_i16); break;
            case 'i': SCAN_TYPE(uint64_t, num_i32); break;
            case 'q': SCAN_TYPE(uint64_t, num_i64); break;
            case 'B': SCAN_TYPE(uint64_t, num_u8); break;
            case 'H': SCAN_TYPE(uint64_t, num_u16); break;
            case 'I': SCAN_TYPE(uint64_t, num_u32); break;
            case 'Q': SCAN_TYPE(uint64_t, num_u64); break;
            case 'f': SCAN_TYPE(double, num_f32); break;
            case 'd': SCAN_TYPE(double, num_f64); break;
        }
        Py_END_ALLOW_THREADS
    }
    num_view_close(&values);
    return result;
}
