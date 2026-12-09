#ifndef PAPILIO_NUMERIC_H
#define PAPILIO_NUMERIC_H

#include <Python.h>
#include <stdint.h>
#include <string.h>

typedef struct {
    Py_buffer view;
    const char *data;
    Py_ssize_t length;
    Py_ssize_t stride;
} NumView;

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

int num_view_open(NumView *result, PyObject *input, char format, Py_ssize_t size);
int num_same_length(const NumView *left, const NumView *right);
void num_view_close(NumView *value);
Py_ssize_t num_itemsize(char format);
int num_unsigned(char format);
int num_operand_open(NumView *result, NumScalar *storage, PyObject *input,
                     char format, const NumView *left);
PyObject *num_output(Py_ssize_t length, Py_ssize_t itemsize);

#define SEQ_LOADER(name, type)                                      \
    static inline type name(const char *data)                       \
    {                                                               \
        type value;                                                 \
        memcpy(&value, data, sizeof(value));                        \
        return value;                                               \
    }

SEQ_LOADER(num_i8, int8_t)
SEQ_LOADER(num_i16, int16_t)
SEQ_LOADER(num_i32, int32_t)
SEQ_LOADER(num_i64, int64_t)
SEQ_LOADER(num_u8, uint8_t)
SEQ_LOADER(num_u16, uint16_t)
SEQ_LOADER(num_u32, uint32_t)
SEQ_LOADER(num_u64, uint64_t)
SEQ_LOADER(num_f32, float)
SEQ_LOADER(num_f64, double)
#undef SEQ_LOADER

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
