#include "bind.h"

#include <string.h>

void py_close_input(Input *in)
{
    if (in->indices.obj) {
        PyBuffer_Release(&in->indices);
    }
    if (in->values.obj) {
        PyBuffer_Release(&in->values);
    }
}

static bool view_ok(const Py_buffer *view, size_t width, size_t align)
{
    return view->ndim == 1 && view->itemsize == (Py_ssize_t)width && view->len >= 0 &&
           PyBuffer_IsContiguous(view, 'C') && !view->suboffsets &&
           (size_t)view->len % width == 0 && (uintptr_t)view->buf % align == 0;
}

int py_open_input(Input *in, PyObject *values, PyObject *indices)
{
    if (PyObject_GetBuffer(values, &in->values, PyBUF_STRIDES | PyBUF_FORMAT) < 0) {
        return -1;
    }
    const char *format = in->values.format;
    if (!view_ok(&in->values, sizeof(int64_t), _Alignof(int64_t)) ||
        !format || !format[0] || format[1] || !strchr("qlQL", format[0])) {
        PyErr_SetString(PyExc_BufferError, "Wings requires an aligned native 64-bit integer view");
        return -1;
    }
    const size_t count = (size_t)in->values.len / sizeof(int64_t);
    const WingsType type = strchr("QL", format[0]) ? WINGS_U64 : WINGS_I64;
    in->col = (WingsColumn){.type = type, .data = in->values.buf};
    in->keys = (WingsKeys){&in->col, 1, count};
    return py_open_indices(&in->indices, indices, count, &in->rows);
}

int py_open_indices(Py_buffer *view, PyObject *indices, size_t count, WingsRows *rows)
{
    if (indices == Py_None) {
        return 0;
    }
    if (PyObject_GetBuffer(indices, view, PyBUF_STRIDES | PyBUF_FORMAT) < 0) {
        return -1;
    }
    if (!view_ok(view, sizeof(size_t), _Alignof(size_t)) ||
        !view->format ||
        strcmp(view->format, sizeof(size_t) == 8 ? "Q" : "I")) {
        PyErr_SetString(PyExc_BufferError, "Invalid native row selection");
        return -1;
    }
    const size_t *ids = view->buf;
    const size_t n = (size_t)view->len / sizeof(*ids);
    for (size_t i = 0; i < n; ++i) {
        size_t row;
        memcpy(&row, (const char *)ids + i * sizeof(row), sizeof(row));
        if (row >= count) {
            PyErr_SetString(PyExc_IndexError, "Wings row index is outside the column");
            return -1;
        }
    }
    *rows = (WingsRows){ids, n};
    return 0;
}

const WingsRows *py_selection(const Input *in)
{
    return in->indices.obj ? &in->rows : NULL;
}

PyObject *py_fail(WingsStatus status)
{
    if (status == WINGS_NO_MEMORY) {
        return PyErr_NoMemory();
    }
    if (status == WINGS_OVERFLOW) {
        PyErr_SetString(PyExc_OverflowError, "Wings integer result exceeds its native range");
    } else {
        PyErr_SetString(PyExc_ValueError, "Invalid native query");
    }
    return NULL;
}

PyObject *py_index_bytes(const size_t *ids, size_t len)
{
    if (len > (size_t)PY_SSIZE_T_MAX / sizeof(*ids)) {
        return py_fail(WINGS_OVERFLOW);
    }
    return PyBytes_FromStringAndSize((const char *)ids, (Py_ssize_t)(len * sizeof(*ids)));
}
