#include "bind.h"

#include <string.h>

typedef struct {
    Input left, right;
    PyObject *left_owner, *right_owner;
    WingsLookup *lookup;
    WingsJoin *join;
} Join;

static const char join_capsule[] = "papilio.wings.join";

static PyObject *set_result(const Input *left, const Input *right, WingsSet op)
{
    WingsRefs refs;
    const WingsStatus status = wings_set(op, left->keys, py_selection(left),
                                         right->keys, py_selection(right), &refs);
    if (status != WINGS_OK) {
        return py_fail(status);
    }
    PyObject *out = NULL;
    PyObject *ids = py_index_bytes(NULL, refs.len);
    PyObject *side = ids ? PyBytes_FromStringAndSize(NULL, (Py_ssize_t)refs.len) : NULL;
    if (side) {
        char *data = PyBytes_AsString(ids);
        char *sides = PyBytes_AsString(side);
        for (size_t i = 0; i < refs.len; ++i) {
            memcpy(data + i * sizeof(size_t), &refs.data[i].row, sizeof(size_t));
            sides[i] = (char)refs.data[i].right;
        }
        out = PyTuple_Pack(2, ids, side);
    }
    Py_XDECREF(ids);
    Py_XDECREF(side);
    wings_refs_free(&refs);
    return out;
}

PyObject *py_set(PyObject *self, PyObject *args)
{
    (void)self;
    PyObject *lvalues, *lrows, *rvalues, *rrows;
    int op;
    if (!PyArg_ParseTuple(args, "OOOOi", &lvalues, &lrows, &rvalues, &rrows, &op)) {
        return NULL;
    }
    Input left = {0}, right = {0};
    PyObject *out = NULL;
    if (py_open_input(&left, lvalues, lrows) == 0 &&
        py_open_input(&right, rvalues, rrows) == 0) {
        out = set_result(&left, &right, (WingsSet)op);
    }
    py_close_input(&right);
    py_close_input(&left);
    return out;
}

PyObject *py_set_prepared(PyObject *self, PyObject *args)
{
    (void)self;
    PyObject *lkeys, *lrows, *rkeys, *rrows;
    int op;
    if (!PyArg_ParseTuple(args, "OOOOi", &lkeys, &lrows, &rkeys, &rrows, &op)) {
        return NULL;
    }
    Input left = {0}, right = {0};
    PyObject *out = NULL;
    if (py_key_view(lkeys, &left.keys) == 0 &&
        py_key_view(rkeys, &right.keys) == 0 &&
        py_open_indices(&left.indices, lrows, left.keys.len, &left.rows) == 0 &&
        py_open_indices(&right.indices, rrows, right.keys.len, &right.rows) == 0) {
        out = set_result(&left, &right, (WingsSet)op);
    }
    py_close_input(&right);
    py_close_input(&left);
    return out;
}

static void close_join(Join *state)
{
    wings_join_free(state->join);
    wings_lookup_free(state->lookup);
    py_close_input(&state->right);
    py_close_input(&state->left);
    Py_XDECREF(state->right_owner);
    Py_XDECREF(state->left_owner);
    *state = (Join){0};
}

static void destroy_join(PyObject *capsule)
{
    Join *state = PyCapsule_GetPointer(capsule, join_capsule);
    if (state) {
        close_join(state);
        PyMem_Free(state);
    }
}

static PyObject *open_cursor(Join *state, WingsJoinKind kind, bool match_nulls)
{
    WingsStatus status = wings_lookup(state->right.keys, py_selection(&state->right),
                                      NULL, &state->lookup);
    if (status == WINGS_OK) {
        status = wings_join(state->lookup, state->left.keys, py_selection(&state->left),
                            kind, match_nulls, &state->join);
    }
    return status == WINGS_OK
         ? PyCapsule_New(state, join_capsule, destroy_join) : py_fail(status);
}

PyObject *py_join_open(PyObject *self, PyObject *args)
{
    (void)self;
    PyObject *lvalues, *lrows, *rvalues, *rrows;
    int op;
    if (!PyArg_ParseTuple(args, "OOOOi", &lvalues, &lrows, &rvalues, &rrows, &op)) {
        return NULL;
    }
    Join *state = PyMem_Calloc(1, sizeof(*state));
    if (!state) {
        return PyErr_NoMemory();
    }
    PyObject *result = NULL;
    if (py_open_input(&state->left, lvalues, lrows) == 0 &&
        py_open_input(&state->right, rvalues, rrows) == 0) {
        result = open_cursor(state, (WingsJoinKind)op, false);
    }
    if (!result) {
        close_join(state);
        PyMem_Free(state);
    }
    return result;
}

PyObject *py_join_prepared(PyObject *self, PyObject *args)
{
    (void)self;
    PyObject *left, *lrows, *right, *rrows;
    int op, match_nulls;
    if (!PyArg_ParseTuple(args, "OOOOip", &left, &lrows, &right, &rrows, &op, &match_nulls)) {
        return NULL;
    }
    Join *state = PyMem_Calloc(1, sizeof(*state));
    if (!state) {
        return PyErr_NoMemory();
    }
    PyObject *result = NULL;
    if (py_key_view(left, &state->left.keys) == 0 &&
        py_key_view(right, &state->right.keys) == 0 &&
        py_open_indices(&state->left.indices, lrows, state->left.keys.len, &state->left.rows) == 0 &&
        py_open_indices(&state->right.indices, rrows, state->right.keys.len, &state->right.rows) == 0) {
        Py_INCREF(left);
        state->left_owner = left;
        Py_INCREF(right);
        state->right_owner = right;
        result = open_cursor(state, (WingsJoinKind)op, match_nulls != 0);
    }
    if (!result) {
        close_join(state);
        PyMem_Free(state);
    }
    return result;
}

PyObject *py_join_next(PyObject *self, PyObject *capsule)
{
    (void)self;
    Join *state = PyCapsule_GetPointer(capsule, join_capsule);
    if (!state) {
        return NULL;
    }
    WingsPair pair;
    if (!state->join || !wings_join_next(state->join, &pair)) {
        close_join(state);
        Py_RETURN_NONE;
    }
    const Py_ssize_t left = pair.left == WINGS_MISSING ? -1 : (Py_ssize_t)pair.left;
    const Py_ssize_t right = pair.right == WINGS_MISSING ? -1 : (Py_ssize_t)pair.right;
    return Py_BuildValue("(nn)", left, right);
}
