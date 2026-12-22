#include "native.h"

#include <math.h>

typedef enum {
    ADD, SUB, MUL, DIV, FLOOR_DIV, MOD, NEG, ABS,
    EQ, NE, LT, LE, GT, GE, AND, OR, XOR, NOT, POW,
    SQRT, EXP, LOG, LOG1P, LOG2, LOG10, SIN, COS, TAN, FLOOR, CEIL, TRUNC,
    ISNAN, ISINF, ISFINITE, INVALID
} Op;

static Op parse_op(const char *name)
{
    static const char *names[] = {
        "add", "sub", "mul", "div", "floordiv", "mod", "neg", "abs",
        "eq", "ne", "lt", "le", "gt", "ge", "and", "or", "xor", "not", "pow",
        "sqrt", "exp", "log", "log1p", "log2", "log10", "sin", "cos", "tan",
        "floor", "ceil", "trunc", "isnan", "isinf", "isfinite",
    };
    for (int i = 0; i < INVALID; ++i) {
        if (strcmp(name, names[i]) == 0) {
            return (Op)i;
        }
    }
    return INVALID;
}

#define STORE(type, expression)                                             \
    const type value = (type)(expression);                                  \
    memcpy(out + i * (Py_ssize_t)sizeof(value), &value, sizeof(value))

/* Each switch is outside the data loop. memcpy loads also support unaligned views. */
#define MAP(T, read, Result, expression)                                    \
    for (Py_ssize_t i = 0; i < left->length; ++i) {                          \
        const T x = read(left->data + i * left->stride);                    \
        const T y = read(right->data + i * right->stride);                   \
        STORE(Result, expression);                                         \
    }                                                                      \
    return 0

#define COMPARISONS(T, read)                                                \
    case EQ: MAP(T, read, char, x == y);                                   \
    case NE: MAP(T, read, char, x != y);                                   \
    case LT: MAP(T, read, char, x < y);                                    \
    case LE: MAP(T, read, char, x <= y);                                   \
    case GT: MAP(T, read, char, x > y);                                    \
    case GE: MAP(T, read, char, x >= y)

#define INT_DIVIDE(T, read, U)                                             \
    case DIV:                                                              \
        for (Py_ssize_t i = 0; i < left->length; ++i) {                     \
            const T x = read(left->data + i * left->stride);                \
            const T y = read(right->data + i * right->stride);              \
            if (y == 0) {                                                  \
                return -1;                                                 \
            }                                                              \
            STORE(double, (double)x / (double)y);                          \
        }                                                                  \
        return 0;                                                          \
    case FLOOR_DIV:                                                        \
    case MOD:                                                              \
        for (Py_ssize_t i = 0; i < left->length; ++i) {                     \
            const int64_t x = read(left->data + i * left->stride);          \
            const int64_t y = read(right->data + i * right->stride);        \
            if (y == 0) {                                                  \
                return -1;                                                 \
            }                                                              \
            /* Avoid signed overflow for INT64_MIN / -1. */                \
            const int64_t r = y == -1 ? 0 : x % y;                          \
            const uint64_t q = y == -1 ? 0 - (uint64_t)x : (uint64_t)(x / y);\
            const int adjust = r != 0 && ((r < 0) != (y < 0));             \
            STORE(U, op == MOD ? (uint64_t)(adjust ? r + y : r) : q - adjust);\
        }                                                                  \
        return 0

#define INT_BINARY(name, T, U, read)                                        \
    static int name(Op op, const NumView *left, const NumView *right, char *out)\
    {                                                                      \
        switch (op) {                                                      \
            case ADD: MAP(T, read, U, (uint64_t)x + (uint64_t)y);           \
            case SUB: MAP(T, read, U, (uint64_t)x - (uint64_t)y);           \
            case MUL: MAP(T, read, U, (uint64_t)x * (uint64_t)y);           \
            INT_DIVIDE(T, read, U);                                         \
            COMPARISONS(T, read);                                          \
            default: return -2;                                            \
        }                                                                  \
    }

#define FLOAT_BINARY(name, T, read, power)                                  \
    static int name(Op op, const NumView *left, const NumView *right, char *out)\
    {                                                                      \
        switch (op) {                                                      \
            case ADD: MAP(T, read, T, x + y);                              \
            case SUB: MAP(T, read, T, x - y);                              \
            case MUL: MAP(T, read, T, x * y);                              \
            case DIV: MAP(T, read, T, x / y);                              \
            case POW: MAP(T, read, T, power(x, y));                        \
            COMPARISONS(T, read);                                          \
            default: return -2;                                            \
        }                                                                  \
    }

INT_BINARY(binary_i32, int32_t, uint32_t, num_i32)
INT_BINARY(binary_i64, int64_t, uint64_t, num_i64)
FLOAT_BINARY(binary_f32, float, num_f32, powf)
FLOAT_BINARY(binary_f64, double, num_f64, pow)
INT_BINARY(binary_i8, int8_t, uint8_t, num_i8)
INT_BINARY(binary_i16, int16_t, uint16_t, num_i16)

#define UNSIGNED_BINARY(name, T, read)                                       \
    static int name(Op op, const NumView *left, const NumView *right, char *out)\
    {                                                                       \
        switch (op) {                                                       \
            case ADD: MAP(T, read, T, (uint64_t)x + (uint64_t)y);             \
            case SUB: MAP(T, read, T, (uint64_t)x - (uint64_t)y);             \
            case MUL: MAP(T, read, T, (uint64_t)x * (uint64_t)y);             \
            case DIV: case FLOOR_DIV: case MOD:                             \
                for (Py_ssize_t i = 0; i < left->length; ++i) {              \
                    const T x = read(left->data + i * left->stride);        \
                    const T y = read(right->data + i * right->stride);      \
                    if (y == 0) { return -1; }                              \
                    if (op == DIV) { STORE(double, (double)x / (double)y); }\
                    else { STORE(T, op == MOD ? x % y : x / y); }           \
                }                                                           \
                return 0;                                                   \
            COMPARISONS(T, read);                                            \
            default: return -2;                                             \
        }                                                                   \
    }

UNSIGNED_BINARY(binary_u8, uint8_t, num_u8)
UNSIGNED_BINARY(binary_u16, uint16_t, num_u16)
UNSIGNED_BINARY(binary_u32, uint32_t, num_u32)
UNSIGNED_BINARY(binary_u64, uint64_t, num_u64)

static int read_bool(const char *value) { return *value != 0; }

static int binary_bool(Op op, const NumView *left, const NumView *right, char *out)
{
    switch (op) {
        case EQ: MAP(int, read_bool, char, x == y);
        case NE: MAP(int, read_bool, char, x != y);
        case AND: MAP(int, read_bool, char, x & y);
        case OR: MAP(int, read_bool, char, x | y);
        case XOR: MAP(int, read_bool, char, x ^ y);
        default: return -2;
    }
}

typedef int (*Binary)(Op, const NumView *, const NumView *, char *);

static Binary binary_kernel(char format)
{
    switch (format) {
        case '?': return binary_bool;
        case 'b': return binary_i8;
        case 'h': return binary_i16;
        case 'i': return binary_i32;
        case 'q': return binary_i64;
        case 'B': return binary_u8;
        case 'H': return binary_u16;
        case 'I': return binary_u32;
        case 'Q': return binary_u64;
        case 'f': return binary_f32;
        case 'd': return binary_f64;
        default: return NULL;
    }
}

PyObject *num_binary(PyObject *self, PyObject *args)
{
    (void)self;
    const char *operation, *format;
    PyObject *a, *b;
    NumView left = {0}, right = {0};
    NumScalar scalar;
    PyObject *result = NULL;
    if (!PyArg_ParseTuple(args, "ssOO", &operation, &format, &a, &b)) {
        return NULL;
    }
    const Op op = parse_op(operation);
    const char kind = format[0];
    Binary kernel = binary_kernel(kind);
    if (kernel == NULL || format[1] != '\0' || op == INVALID) {
        PyErr_SetString(PyExc_TypeError, "Unsupported Numeric binary operation");
        return NULL;
    }
    const Py_ssize_t width = num_itemsize(kind);
    const int comparison = op >= EQ && op <= GE;
    const int int_div = op == DIV && kind != 'f' && kind != 'd';
    const Py_ssize_t size = comparison ? 1 : int_div ? (Py_ssize_t)sizeof(double) : width;

    if (num_view_open(&left, a, kind, width) == 0 &&
        num_operand_open(&right, &scalar, b, kind, &left) == 0) {
        result = num_output(left.length, size);
        if (result != NULL) {
            char *out = PyBytes_AsString(result);
            int error;
            Py_BEGIN_ALLOW_THREADS
            error = kernel(op, &left, &right, out);
            Py_END_ALLOW_THREADS
            if (error != 0) {
                Py_CLEAR(result);
                if (error == -1) {
                    PyErr_SetString(PyExc_ZeroDivisionError, "Numeric integer division by zero");
                } else {
                    PyErr_SetString(PyExc_TypeError, "Operation is not supported for this dtype");
                }
            }
        }
    }
    num_view_close(&right);
    num_view_close(&left);
    return result;
}

#define UNARY(T, read, Result, expression)                                 \
    for (Py_ssize_t i = 0; i < data.length; ++i) {                           \
        const T x = read(data.data + i * data.stride);                      \
        STORE(Result, expression);                                         \
    }

#define REAL_UNARY(name, T, read, suffix)                                   \
    static void name(Op op, NumView data, char *out)                        \
    {                                                                      \
        switch (op) {                                                      \
            case NEG: UNARY(T, read, T, -x); break;                         \
            case ABS: UNARY(T, read, T, fabs##suffix(x)); break;             \
            case SQRT: UNARY(T, read, T, sqrt##suffix(x)); break;           \
            case EXP: UNARY(T, read, T, exp##suffix(x)); break;             \
            case LOG: UNARY(T, read, T, log##suffix(x)); break;             \
            case LOG1P: UNARY(T, read, T, log1p##suffix(x)); break;         \
            case LOG2: UNARY(T, read, T, log2##suffix(x)); break;           \
            case LOG10: UNARY(T, read, T, log10##suffix(x)); break;         \
            case SIN: UNARY(T, read, T, sin##suffix(x)); break;             \
            case COS: UNARY(T, read, T, cos##suffix(x)); break;             \
            case TAN: UNARY(T, read, T, tan##suffix(x)); break;             \
            case FLOOR: UNARY(T, read, T, floor##suffix(x)); break;        \
            case CEIL: UNARY(T, read, T, ceil##suffix(x)); break;          \
            case TRUNC: UNARY(T, read, T, trunc##suffix(x)); break;        \
            case ISNAN: UNARY(T, read, char, isnan(x) != 0); break;        \
            case ISINF: UNARY(T, read, char, isinf(x) != 0); break;        \
            case ISFINITE: UNARY(T, read, char, isfinite(x) != 0); break;  \
            default: break;                                                \
        }                                                                  \
    }

REAL_UNARY(unary_f32, float, num_f32, f)
REAL_UNARY(unary_f64, double, num_f64, )

PyObject *num_unary(PyObject *self, PyObject *args)
{
    (void)self;
    const char *operation, *format;
    PyObject *input;
    NumView data = {0};
    if (!PyArg_ParseTuple(args, "ssO", &operation, &format, &input)) {
        return NULL;
    }
    const char kind = format[0];
    const Py_ssize_t width = num_itemsize(kind);
    const Op op = parse_op(operation);
    const int real = kind == 'f' || kind == 'd';
    const int math = op >= SQRT && op <= ISFINITE;
    if (width == 0 || format[1] != '\0' ||
        (kind == '?' ? op != NOT : op != ABS && op != NEG && !(real && math))) {
        PyErr_SetString(PyExc_TypeError, "Unsupported Numeric unary operation");
        return NULL;
    }
    if (num_view_open(&data, input, kind, width) < 0) {
        return NULL;
    }
    PyObject *result = num_output(data.length, op >= ISNAN && op <= ISFINITE ? 1 : width);
    if (result != NULL) {
        char *out = PyBytes_AsString(result);
        Py_BEGIN_ALLOW_THREADS
        switch (kind) {
            case '?': UNARY(int, read_bool, char, !x); break;
            case 'b': UNARY(int8_t, num_i8, uint8_t,
                            (op == NEG || x < 0) ? 0 - (uint64_t)x : (uint64_t)x); break;
            case 'h': UNARY(int16_t, num_i16, uint16_t,
                            (op == NEG || x < 0) ? 0 - (uint64_t)x : (uint64_t)x); break;
            case 'i': UNARY(int32_t, num_i32, uint32_t,
                            (op == NEG || x < 0) ? 0 - (uint64_t)x : (uint64_t)x); break;
            case 'q': UNARY(int64_t, num_i64, uint64_t,
                            (op == NEG || x < 0) ? 0 - (uint64_t)x : (uint64_t)x); break;
            case 'B': UNARY(uint8_t, num_u8, uint8_t, op == NEG ? 0 - (uint64_t)x : x); break;
            case 'H': UNARY(uint16_t, num_u16, uint16_t, op == NEG ? 0 - (uint64_t)x : x); break;
            case 'I': UNARY(uint32_t, num_u32, uint32_t, op == NEG ? 0 - (uint64_t)x : x); break;
            case 'Q': UNARY(uint64_t, num_u64, uint64_t, op == NEG ? 0 - x : x); break;
            case 'f': unary_f32(op, data, out); break;
            case 'd': unary_f64(op, data, out); break;
        }
        Py_END_ALLOW_THREADS
    }
    num_view_close(&data);
    return result;
}

#define CLIP(T, read, invalid, nan_value)                                  \
    const T low = read(lower.data);                                        \
    const T high = read(upper.data);                                       \
    if (low > high) {                                                      \
        PyErr_SetString(PyExc_ValueError, "Numeric clip lower bound exceeds upper bound");\
        Py_CLEAR(result);                                                  \
    } else {                                                               \
        Py_BEGIN_ALLOW_THREADS                                            \
        UNARY(T, read, T, (invalid) ? (nan_value) : x < low ? low : x > high ? high : x);\
        Py_END_ALLOW_THREADS                                              \
    }

PyObject *num_clip(PyObject *self, PyObject *args)
{
    (void)self;
    const char *format;
    PyObject *input, *lo, *hi;
    NumView data = {0}, lower = {0}, upper = {0};
    NumScalar lo_value, hi_value;
    PyObject *result = NULL;
    if (!PyArg_ParseTuple(args, "sOOO", &format, &input, &lo, &hi)) {
        return NULL;
    }
    const char kind = format[0];
    const Py_ssize_t width = num_itemsize(kind);
    if (width == 0 || kind == '?' || format[1] != '\0' ||
        PyObject_CheckBuffer(lo) || PyObject_CheckBuffer(hi)) {
        PyErr_SetString(PyExc_TypeError, "Numeric clip requires numeric scalar bounds");
        return NULL;
    }
    if (num_view_open(&data, input, kind, width) == 0 &&
        num_operand_open(&lower, &lo_value, lo, kind, &data) == 0 &&
        num_operand_open(&upper, &hi_value, hi, kind, &data) == 0) {
        result = num_output(data.length, width);
        if (result != NULL) {
            char *out = PyBytes_AsString(result);
            switch (kind) {
                case 'b': { CLIP(int8_t, num_i8, 0, 0); break; }
                case 'h': { CLIP(int16_t, num_i16, 0, 0); break; }
                case 'i': { CLIP(int32_t, num_i32, 0, 0); break; }
                case 'q': { CLIP(int64_t, num_i64, 0, 0); break; }
                case 'B': { CLIP(uint8_t, num_u8, 0, 0); break; }
                case 'H': { CLIP(uint16_t, num_u16, 0, 0); break; }
                case 'I': { CLIP(uint32_t, num_u32, 0, 0); break; }
                case 'Q': { CLIP(uint64_t, num_u64, 0, 0); break; }
                case 'f': { CLIP(float, num_f32, isnan(low) || isnan(high), NAN); break; }
                case 'd': { CLIP(double, num_f64, isnan(low) || isnan(high), NAN); break; }
            }
        }
    }
    num_view_close(&data);
    return result;
}
