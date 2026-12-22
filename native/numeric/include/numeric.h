#ifndef PAPILIO_NUMERIC_H
#define PAPILIO_NUMERIC_H

#include <stddef.h>
#include <stdint.h>

/* Inputs are borrowed for one call. Strides are signed byte offsets and
   may be zero for scalar operands. The caller validates formats, lengths,
   and storage and supplies non-overlapping contiguous output buffers. */
typedef struct {
    const char *data;
    ptrdiff_t length;
    ptrdiff_t stride;
} NumView;

int num_cast_values(const NumView *view, char from, char to, char *out);
void num_scan_values(NumView values, char kind, int product, char *out);
/* Provide one aligned 64-bit scratch slot per input. A zero count
   signals an empty selection. The caller checks that q is in [0, 1]. */
double num_select_quantile(char kind, const NumView *values, const NumView *mask,
                           double q, void *scratch, size_t *count);
double num_dot_values(const NumView *left, const NumView *right, char format);
double num_norm_values(const NumView *values, char format);

typedef enum {
    NUM_REDUCE_SUM, NUM_REDUCE_PROD, NUM_REDUCE_MIN, NUM_REDUCE_MAX, NUM_REDUCE_MEAN,
    NUM_REDUCE_ARGMIN, NUM_REDUCE_ARGMAX, NUM_REDUCE_ANY, NUM_REDUCE_ALL,
    NUM_REDUCE_NNZ, NUM_REDUCE_VAR, NUM_REDUCE_STD, NUM_REDUCE_INVALID
} NumReduction;

typedef struct {
    uint64_t bits;
    int64_t integer;
    double real;
    ptrdiff_t count;
    ptrdiff_t index;
    int boolean;
} NumResult;

NumReduction num_parse_reduction(const char *name);
void num_reduce_values(NumReduction op, char kind, const NumView *values,
                       const NumView *mask, ptrdiff_t ddof, NumResult *result);

typedef enum {
    NUM_ADD, NUM_SUB, NUM_MUL, NUM_DIV, NUM_FLOOR_DIV, NUM_MOD, NUM_NEG, NUM_ABS,
    NUM_EQ, NUM_NE, NUM_LT, NUM_LE, NUM_GT, NUM_GE, NUM_AND, NUM_OR, NUM_XOR, NUM_NOT,
    NUM_POW, NUM_SQRT, NUM_EXP, NUM_LOG, NUM_LOG1P, NUM_LOG2, NUM_LOG10, NUM_SIN,
    NUM_COS, NUM_TAN, NUM_FLOOR, NUM_CEIL, NUM_TRUNC, NUM_ISNAN, NUM_ISINF,
    NUM_ISFINITE, NUM_INVALID
} NumOp;

NumOp num_parse_op(const char *name);
typedef int (*NumBinary)(NumOp, const NumView *, const NumView *, char *);
NumBinary num_binary_kernel(char format);
void num_unary_values(NumOp op, char kind, NumView data, char *out);
int num_clip_values(char kind, NumView data, NumView lower, NumView upper, char *out);

#endif
