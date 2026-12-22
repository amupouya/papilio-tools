#include "bind.h"

#include <string.h>

PyObject *py_order_rows(WingsKeys keys, const WingsRows *selection, const WingsOrder *rules)
{
    const size_t n = selection ? selection->len : keys.len;
    if (n > (size_t)PY_SSIZE_T_MAX / sizeof(size_t)) {
        return py_fail(WINGS_OVERFLOW);
    }
    size_t *rows = n ? PyMem_Malloc(n * sizeof(*rows)) : NULL;
    if (n && !rows) {
        return PyErr_NoMemory();
    }
    const WingsStatus status = wings_order(keys, selection, rules, rows);
    PyObject *result = status == WINGS_OK ? py_index_bytes(rows, n) : py_fail(status);
    PyMem_Free(rows);
    return result;
}

static PyObject *order(PyObject *self, PyObject *args)
{
    (void)self;
    PyObject *values, *indices;
    int reverse;
    if (!PyArg_ParseTuple(args, "OOp", &values, &indices, &reverse)) {
        return NULL;
    }
    Input in = {0};
    PyObject *result = NULL;
    if (py_open_input(&in, values, indices) == 0) {
        const WingsOrder rule = {.descending = reverse != 0};
        result = py_order_rows(in.keys, py_selection(&in), &rule);
    }
    py_close_input(&in);
    return result;
}

PyObject *py_distinct_rows(WingsKeys keys, const WingsRows *rows)
{
    WingsRefs refs;
    const WingsStatus status = wings_set(WINGS_DISTINCT, keys, rows,
                                         (WingsKeys){0}, NULL, &refs);
    if (status != WINGS_OK) {
        return py_fail(status);
    }
    PyObject *result = py_index_bytes(NULL, refs.len);
    if (result) {
        char *data = PyBytes_AsString(result);
        for (size_t i = 0; i < refs.len; ++i) {
            memcpy(data + i * sizeof(size_t), &refs.data[i].row, sizeof(size_t));
        }
    }
    wings_refs_free(&refs);
    return result;
}

static PyObject *distinct(PyObject *self, PyObject *args)
{
    (void)self;
    PyObject *values, *indices;
    if (!PyArg_ParseTuple(args, "OO", &values, &indices)) {
        return NULL;
    }
    Input in = {0};
    PyObject *result = py_open_input(&in, values, indices) == 0 ? py_distinct_rows(in.keys, py_selection(&in)) : NULL;
    py_close_input(&in);
    return result;
}

PyObject *py_group_rows(WingsKeys keys, const WingsRows *rows)
{
    WingsLookup *lookup;
    const WingsStatus status = wings_lookup(keys, rows, NULL, &lookup);
    if (status != WINGS_OK) {
        return py_fail(status);
    }
    const size_t n = wings_lookup_len(lookup);
    PyObject *result = PyList_New((Py_ssize_t)n);
    for (size_t i = 0; result && i < n; ++i) {
        const WingsRows members = wings_lookup_rows(lookup, i);
        PyObject *item = py_index_bytes(members.ids, members.len);
        if (!item || PyList_SetItem(result, (Py_ssize_t)i, item) < 0) {
            Py_CLEAR(result);
        }
    }
    wings_lookup_free(lookup);
    return result;
}

static PyObject *groups(PyObject *self, PyObject *args)
{
    (void)self;
    PyObject *values, *indices;
    if (!PyArg_ParseTuple(args, "OO", &values, &indices)) {
        return NULL;
    }
    Input in = {0};
    PyObject *result = py_open_input(&in, values, indices) == 0 ? py_group_rows(in.keys, py_selection(&in)) : NULL;
    py_close_input(&in);
    return result;
}

static PyObject *sum_i64(PyObject *self, PyObject *args)
{
    (void)self;
    PyObject *values, *indices;
    if (!PyArg_ParseTuple(args, "OO", &values, &indices)) {
        return NULL;
    }
    Input in = {0};
    PyObject *result = NULL;
    if (py_open_input(&in, values, indices) == 0) {
        const WingsMeasure measure = {
            .type = in.col.type, .data = in.col.data, .len = in.keys.len, .ops = WINGS_SUM,
        };
        WingsGroup group;
        const WingsStatus status = wings_reduce(measure, py_selection(&in), &group);
        if (status != WINGS_OK) {
            result = py_fail(status);
        } else if (in.col.type == WINGS_I64) {
            result = PyLong_FromLongLong(group.sum.i64);
        } else {
            result = PyLong_FromUnsignedLongLong(group.sum.u64);
        }
    }
    py_close_input(&in);
    return result;
}

static PyObject *accepts(PyObject *self, PyObject *input)
{
    (void)self;
    Input in = {0};
    const int status = py_open_input(&in, input, Py_None);
    py_close_input(&in);
    if (status == 0) {
        Py_RETURN_TRUE;
    }
    if (PyErr_ExceptionMatches(PyExc_BufferError)) {
        PyErr_Clear();
        Py_RETURN_FALSE;
    }
    return NULL;
}

static PyMethodDef methods[] = {
    {"accepts", accepts, METH_O, NULL},
    {"order", order, METH_VARARGS, NULL},
    {"sum", sum_i64, METH_VARARGS, NULL},
    {"distinct", distinct, METH_VARARGS, NULL},
    {"groups", groups, METH_VARARGS, NULL},
    {"prepare_keys", py_prepare_keys, METH_VARARGS, NULL},
    {"prepared_order", py_prepared_order, METH_VARARGS, NULL},
    {"prepared_group", py_prepared_group, METH_VARARGS, NULL},
    {"prepared_distinct", py_prepared_distinct, METH_VARARGS, NULL},
    {"prepared_count", py_prepared_count, METH_VARARGS, NULL},
    {"prepared_extreme", py_prepared_extreme, METH_VARARGS, NULL},
    {"set_prepared", py_set_prepared, METH_VARARGS, NULL},
    {"set", py_set, METH_VARARGS, NULL},
    {"join_open", py_join_open, METH_VARARGS, NULL},
    {"join_prepared", py_join_prepared, METH_VARARGS, NULL},
    {"join_next", py_join_next, METH_O, NULL},
    {NULL, NULL, 0, NULL},
};

static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT,
    .m_name = "_papilio_wings_native",
    .m_size = -1,
    .m_methods = methods,
};

PyMODINIT_FUNC PyInit__papilio_wings_native(void)
{
    return PyModule_Create(&module);
}
