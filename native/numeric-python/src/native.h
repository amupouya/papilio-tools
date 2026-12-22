#ifndef PAPILIO_NUMERIC_BINDING_H
#define PAPILIO_NUMERIC_BINDING_H

#include <Python.h>
#include "numeric.h"

typedef struct {
    Py_buffer view;
    NumView span;
} NumBuffer;

typedef union {
    char boolean;
    int8_t i8;
    int16_t i16;
    int32_t i32;
    int64_t i64;
    uint8_t u8;
    uint16_t u16;
    uint32_t u32;
    uint64_t u64;
    float f32;
    double f64;
} NumScalar;

int num_view_open(NumBuffer *result, PyObject *input, char format, Py_ssize_t size);
int num_same_length(const NumBuffer *left, const NumBuffer *right);
void num_view_close(NumBuffer *value);
Py_ssize_t num_itemsize(char format);
int num_unsigned(char format);
int num_operand_open(NumBuffer *result, NumScalar *storage, PyObject *input,
                     char format, const NumBuffer *left);
PyObject *num_output(Py_ssize_t length, Py_ssize_t itemsize);

static inline int64_t num_signed64(uint64_t value)
{
    return value <= INT64_MAX ? (int64_t)value : -1 - (int64_t)(UINT64_MAX - value);
}

PyObject *num_binary(PyObject *self, PyObject *args);
PyObject *num_unary(PyObject *self, PyObject *args);
PyObject *num_clip(PyObject *self, PyObject *args);
PyObject *num_reduce(PyObject *self, PyObject *args);
PyObject *num_scan(PyObject *self, PyObject *args);
PyObject *num_cast(PyObject *self, PyObject *args);
PyObject *num_dot(PyObject *self, PyObject *args);
PyObject *num_norm(PyObject *self, PyObject *args);
PyObject *num_quantile(PyObject *self, PyObject *args);

#endif
