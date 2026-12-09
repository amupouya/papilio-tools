#include "native.h"

static PyMethodDef methods[] = {
    {"binary", num_binary, METH_VARARGS, NULL},
    {"unary", num_unary, METH_VARARGS, NULL},
    {"clip", num_clip, METH_VARARGS, NULL},
    {"reduce", num_reduce, METH_VARARGS, NULL},
    {"scan", num_scan, METH_VARARGS, NULL},
    {"cast", num_cast, METH_VARARGS, NULL},
    {"dot", num_dot, METH_VARARGS, NULL},
    {"norm", num_norm, METH_VARARGS, NULL},
    {"quantile", num_quantile, METH_VARARGS, NULL},
    {NULL, NULL, 0, NULL},
};

static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT,
    "_core",
    NULL,
    0,
    methods,
    NULL,
    NULL,
    NULL,
    NULL,
};

PyMODINIT_FUNC PyInit__core(void)
{
    return PyModule_Create(&module);
}
