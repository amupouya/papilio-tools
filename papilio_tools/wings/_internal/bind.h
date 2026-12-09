#ifndef PAPILIO_WINGS_BIND_H
#define PAPILIO_WINGS_BIND_H

#define PY_SSIZE_T_CLEAN
#include <Python.h>

#include "wings.h"

typedef struct {
    Py_buffer values, indices;
    WingsColumn col;
    WingsKeys keys;
    WingsRows rows;
} Input;

int py_open_input(Input *in, PyObject *values, PyObject *indices);
void py_close_input(Input *in);
int py_open_indices(Py_buffer *view, PyObject *indices, size_t count, WingsRows *rows);
const WingsRows *py_selection(const Input *in);
PyObject *py_fail(WingsStatus status);
PyObject *py_index_bytes(const size_t *ids, size_t len);
PyObject *py_group_rows(WingsKeys keys, const WingsRows *rows);
PyObject *py_distinct_rows(WingsKeys keys, const WingsRows *rows);
PyObject *py_order_rows(WingsKeys keys, const WingsRows *rows, const WingsOrder *rules);
PyObject *py_prepare_keys(PyObject *self, PyObject *args);
int py_key_view(PyObject *capsule, WingsKeys *keys);
PyObject *py_prepared_order(PyObject *self, PyObject *args);
PyObject *py_prepared_group(PyObject *self, PyObject *args);
PyObject *py_prepared_distinct(PyObject *self, PyObject *args);
PyObject *py_prepared_count(PyObject *self, PyObject *args);
PyObject *py_prepared_extreme(PyObject *self, PyObject *args);
PyObject *py_set_prepared(PyObject *self, PyObject *args);
PyObject *py_set(PyObject *self, PyObject *args);
PyObject *py_join_open(PyObject *self, PyObject *args);
PyObject *py_join_next(PyObject *self, PyObject *capsule);
PyObject *py_join_prepared(PyObject *self, PyObject *args);

#endif
