#include "bind.h"
#include "keys.h"
#include "rows.h"

#include <string.h>

typedef struct {
    PyObject *owner;
    WingsColumn *cols;
    WingsKeys keys;
} PreparedKeys;

static const char capsule_name[] = "papilio.wings.keys";

static void free_keys(PreparedKeys *data)
{
    Py_XDECREF(data->owner);
    PyMem_Free(data->cols);
    PyMem_Free(data);
}

static void destroy_keys(PyObject *capsule)
{
    PreparedKeys *data = PyCapsule_GetPointer(capsule, capsule_name);
    if (data) {
        free_keys(data);
    }
}

static int read_bytes(PyObject *obj, const uint8_t **data, size_t *size)
{
    char *bytes;
    Py_ssize_t n;
    if (PyBytes_AsStringAndSize(obj, &bytes, &n) < 0) {
        return -1;
    }
    *data = (const uint8_t *)bytes;
    *size = (size_t)n;
    return 0;
}

static int bad_column(void)
{
    PyErr_SetString(PyExc_ValueError, "Invalid prepared Wings column");
    return -1;
}

static int read_offsets(PyObject *obj, size_t n, size_t bytes, const void **out)
{
    const uint8_t *raw;
    size_t len;
    if (read_bytes(obj, &raw, &len) < 0) {
        return -1;
    }
    if (n >= SIZE_MAX / sizeof(size_t) || len != (n + 1) * sizeof(size_t)) {
        return bad_column();
    }
    if (wings_load_size(raw, 0) != 0) {
        return bad_column();
    }
    size_t prev = 0;
    for (size_t i = 1; i <= n; ++i) {
        const size_t pos = wings_load_size(raw, i);
        if (pos < prev || pos > bytes) {
            return bad_column();
        }
        prev = pos;
    }
    if (prev != bytes) {
        return bad_column();
    }
    /* The kernels load offsets through memcpy, including unaligned bytes. */
    *out = raw;
    return 0;
}

static int read_column(PyObject *spec, size_t n, WingsColumn *out)
{
    int type;
    PyObject *values, *valid, *offsets;
    if (!PyArg_ParseTuple(spec, "iOOO", &type, &values, &valid, &offsets)) {
        return -1;
    }
    const uint8_t *data;
    size_t bytes;
    if ((unsigned)type > WINGS_BYTES) {
        return bad_column();
    }
    if (read_bytes(values, &data, &bytes) < 0) {
        return -1;
    }
    *out = (WingsColumn){.type = (WingsType)type, .data = data};
    if (valid != Py_None) {
        size_t len;
        if (read_bytes(valid, &out->valid, &len) < 0) {
            return -1;
        }
        if (len != wings_bitmap_size(n)) {
            return bad_column();
        }
    }
    if (out->type == WINGS_BYTES) {
        return read_offsets(offsets, n, bytes, &out->offsets);
    }
    if (offsets != Py_None || n > SIZE_MAX / sizeof(uint64_t) ||
        bytes != n * sizeof(uint64_t)) {
        return bad_column();
    }
    return 0;
}

PyObject *py_prepare_keys(PyObject *self, PyObject *args)
{
    (void)self;
    Py_ssize_t n;
    PyObject *spec;
    if (!PyArg_ParseTuple(args, "nO!", &n, &PyTuple_Type, &spec)) {
        return NULL;
    }
    const Py_ssize_t width = PyTuple_Size(spec);
    if (n < 0 || width < 1 || (size_t)width > SIZE_MAX / sizeof(WingsColumn)) {
        bad_column();
        return NULL;
    }
    PreparedKeys *data = PyMem_Calloc(1, sizeof(*data));
    if (!data) {
        return PyErr_NoMemory();
    }
    data->cols = PyMem_Malloc((size_t)width * sizeof(*data->cols));
    if (!data->cols) {
        free_keys(data);
        return PyErr_NoMemory();
    }
    for (Py_ssize_t i = 0; i < width; ++i) {
        PyObject *column = PyTuple_GetItem(spec, i);
        if (!column || read_column(column, (size_t)n, &data->cols[i]) < 0) {
            free_keys(data);
            return NULL;
        }
    }
    Py_INCREF(spec);
    data->owner = spec;
    data->keys = (WingsKeys){data->cols, (size_t)width, (size_t)n};
    PyObject *capsule = PyCapsule_New(data, capsule_name, destroy_keys);
    if (!capsule) {
        free_keys(data);
    }
    return capsule;
}

int py_key_view(PyObject *capsule, WingsKeys *keys)
{
    const PreparedKeys *data = PyCapsule_GetPointer(capsule, capsule_name);
    if (!data) {
        return -1;
    }
    *keys = data->keys;
    return 0;
}

typedef PyObject *(*KeysOp)(WingsKeys, const WingsRows *);

static PyObject *with_keys(PyObject *args, KeysOp op)
{
    PyObject *capsule, *selection;
    if (!PyArg_ParseTuple(args, "OO", &capsule, &selection)) {
        return NULL;
    }
    const PreparedKeys *data = PyCapsule_GetPointer(capsule, capsule_name);
    if (!data) {
        return NULL;
    }
    Py_buffer view = {0};
    WingsRows rows = {0};
    PyObject *result = NULL;
    if (py_open_indices(&view, selection, data->keys.len, &rows) == 0) {
        result = op(data->keys, view.obj ? &rows : NULL);
    }
    if (view.obj) {
        PyBuffer_Release(&view);
    }
    return result;
}

PyObject *py_prepared_group(PyObject *self, PyObject *args)
{
    (void)self;
    return with_keys(args, py_group_rows);
}

PyObject *py_prepared_distinct(PyObject *self, PyObject *args)
{
    (void)self;
    return with_keys(args, py_distinct_rows);
}

static PyObject *counts(WingsKeys keys, const WingsRows *rows)
{
    WingsGroups result;
    const WingsStatus status = wings_group(keys, NULL, rows, NULL, &result);
    if (status != WINGS_OK) {
        return py_fail(status);
    }
    PyObject *items = PyList_New((Py_ssize_t)result.len);
    for (size_t i = 0; items && i < result.len; ++i) {
        const WingsGroup group = result.data[i];
        PyObject *item = Py_BuildValue("(nn)", (Py_ssize_t)group.row, (Py_ssize_t)group.count);
        if (!item || PyList_SetItem(items, (Py_ssize_t)i, item) < 0) {
            Py_CLEAR(items);
        }
    }
    wings_groups_free(&result);
    return items;
}

PyObject *py_prepared_count(PyObject *self, PyObject *args)
{
    (void)self;
    return with_keys(args, counts);
}

static const PreparedKeys *read_rule(PyObject *rules, Py_ssize_t i, int *descending)
{
    PyObject *rule = PyTuple_GetItem(rules, i), *capsule;
    if (!rule || !PyArg_ParseTuple(rule, "Op", &capsule, descending)) {
        return NULL;
    }
    return PyCapsule_GetPointer(capsule, capsule_name);
}

PyObject *py_prepared_order(PyObject *self, PyObject *args)
{
    (void)self;
    PyObject *rules, *selection;
    if (!PyArg_ParseTuple(args, "O!O", &PyTuple_Type, &rules, &selection)) {
        return NULL;
    }
    const Py_ssize_t n = PyTuple_Size(rules);
    if (n <= 0) {
        return py_fail(WINGS_INVALID);
    }
    size_t width = 0, len = 0;
    for (Py_ssize_t i = 0; i < n; ++i) {
        int descending;
        const PreparedKeys *data = read_rule(rules, i, &descending);
        if (!data) {
            return NULL;
        }
        if ((i && len != data->keys.len) || data->keys.width > SIZE_MAX - width) {
            return py_fail(WINGS_INVALID);
        }
        len = data->keys.len;
        width += data->keys.width;
    }
    if (width > SIZE_MAX / sizeof(WingsColumn) || width > SIZE_MAX / sizeof(WingsOrder)) {
        return py_fail(WINGS_OVERFLOW);
    }
    WingsColumn *cols = PyMem_Malloc(width * sizeof(*cols));
    WingsOrder *order = PyMem_Malloc(width * sizeof(*order));
    Py_buffer view = {0};
    PyObject *result = NULL;
    if (!cols || !order) {
        PyErr_NoMemory();
        goto close;
    }
    size_t pos = 0;
    for (Py_ssize_t i = 0; i < n; ++i) {
        int descending;
        const PreparedKeys *data = read_rule(rules, i, &descending);
        if (!data) {
            goto close;
        }
        for (size_t j = 0; j < data->keys.width; ++j) {
            cols[pos] = data->cols[j];
            order[pos++] = (WingsOrder){.descending = descending != 0};
        }
    }
    WingsRows rows = {0};
    if (py_open_indices(&view, selection, len, &rows) == 0) {
        const WingsKeys keys = {cols, width, len};
        result = py_order_rows(keys, view.obj ? &rows : NULL, order);
    }

close:
    if (view.obj) {
        PyBuffer_Release(&view);
    }
    PyMem_Free(order);
    PyMem_Free(cols);
    return result;
}

PyObject *py_prepared_extreme(PyObject *self, PyObject *args)
{
    (void)self;
    PyObject *capsule, *selection;
    int maximum;
    if (!PyArg_ParseTuple(args, "OOp", &capsule, &selection, &maximum)) {
        return NULL;
    }
    WingsKeys keys;
    if (py_key_view(capsule, &keys) < 0) {
        return NULL;
    }
    Py_buffer view = {0};
    WingsRows rows = {0};
    PyObject *result = NULL;
    if (py_open_indices(&view, selection, keys.len, &rows) == 0) {
        const WingsRows *selected = view.obj ? &rows : NULL;
        const size_t n = wings_len(keys.len, selected);
        if (!n) {
            Py_INCREF(Py_None);
            result = Py_None;
        } else {
            size_t best = wings_row(selected, 0);
            for (size_t i = 1; i < n; ++i) {
                const size_t row = wings_row(selected, i);
                const int cmp = wings_key_cmp(keys, row, keys, best, NULL);
                if (maximum ? cmp > 0 : cmp < 0) {
                    best = row;
                }
            }
            result = PyLong_FromSize_t(best);
        }
    }
    if (view.obj) {
        PyBuffer_Release(&view);
    }
    return result;
}
