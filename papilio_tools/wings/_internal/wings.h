#ifndef PAPILIO_WINGS_H
#define PAPILIO_WINGS_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef enum {
    WINGS_OK,
    WINGS_INVALID,
    WINGS_NO_MEMORY,
    WINGS_OVERFLOW,
} WingsStatus;

typedef enum {
    WINGS_EQ, WINGS_NE, WINGS_LT, WINGS_LE, WINGS_GT, WINGS_GE,
} WingsCmp;

/* Native-endian, aligned and caller-owned. A NULL bitmap means all valid. */
typedef struct {
    const int64_t *data;
    const uint8_t *valid;
    size_t len;
} WingsI64;

/* A NULL WingsRows pointer means all rows. Explicit IDs are prevalidated
   against the input length and are visited in order, including duplicates. */
typedef struct {
    const size_t *ids;
    size_t len;
} WingsRows;

typedef enum {
    WINGS_I64, WINGS_U64, WINGS_F64, WINGS_BYTES,
} WingsType;

/* Non-null numeric payloads are aligned; bytes are in one buffer
   with len + 1 prevalidated offsets. All columns of a key share len. */
typedef struct {
    WingsType type;
    const void *data;
    const uint8_t *valid;
    const void *offsets;
} WingsColumn;

typedef struct {
    const WingsColumn *cols;
    size_t width, len;
} WingsKeys;

typedef struct {
    int64_t lo, hi;
} WingsRange;

typedef union {
    int64_t i64;
    uint64_t u64;
    double f64;
} WingsNumber;

enum {
    WINGS_SUM = 1u, WINGS_MIN = 2u, WINGS_MAX = 4u,
};

typedef struct {
    WingsType type;
    const void *data;
    const uint8_t *valid;
    size_t len;
    unsigned ops;
} WingsMeasure;

typedef struct {
    size_t row;
    WingsNumber sum, min, max;
    size_t count, valid_count;
} WingsGroup;

typedef struct {
    WingsGroup *data;
    size_t len;
} WingsGroups;

typedef struct {
    bool descending, nulls_first;
} WingsOrder;

typedef struct {
    size_t row;
    bool right;
} WingsRef;

typedef struct {
    WingsRef *data;
    size_t len;
} WingsRefs;

typedef enum {
    WINGS_DISTINCT, WINGS_UNION, WINGS_INTERSECT, WINGS_EXCEPT,
} WingsSet;

typedef struct WingsLookup WingsLookup;
typedef struct WingsJoin WingsJoin;

typedef enum {
    WINGS_INNER, WINGS_LEFT, WINGS_FULL,
} WingsJoinKind;

typedef struct {
    size_t left, right;
} WingsPair;

#define WINGS_MISSING SIZE_MAX

/* The caller provides one output slot per candidate. Nulls do not match any
   comparison here; an explicit null predicate belongs to a separate kernel. */
WingsStatus wings_where_i64(WingsI64 col, const WingsRows *rows, WingsCmp cmp, int64_t value,
                            size_t *out, size_t *len);

/* Same-type dtypes and lexicographic comparison for composite keys.
   Missing components are distinct from present values and sort last.
   NaNs compare equal to each other; signed zeros compare equal. */
WingsStatus wings_where_keys(WingsKeys keys, const WingsRows *rows, WingsCmp cmp,
                             WingsKeys needle, size_t row, size_t *out, size_t *len);

/* The caller provides one output slot per candidate. */
size_t wings_where_null(WingsColumn col, size_t count, const WingsRows *rows,
                        bool missing, size_t *out);

typedef struct {
    WingsType type;
    void *data;
    uint8_t *valid;
    size_t *offsets;
    size_t len, bytes;
} WingsProjection;

/* Copy only a requested column, in selected row order. The new column owns
   its buffers. Null payloads are zeroed or empty and retain a validity bit. */
WingsStatus wings_project(WingsColumn col, size_t count, const WingsRows *rows,
                          WingsProjection *out);
void wings_projection_free(WingsProjection *projection);

/* Stable indirect sort. With no rules each key sorts ascending, nulls last.
   Output storage has one slot per selected row and doesn't alias the input. */
WingsStatus wings_order(WingsKeys keys, const WingsRows *rows, const WingsOrder *rules,
                        size_t *out);

/* Aggregate in encounter order and retain a representative input row for
   each key. NULL values requests counts only. Range is optional metadata
   covering the selected keys of a single signed integer column.
   Integer sums are checked when requested. A float NaN propagates to
   the requested sum and extrema. Empty extrema have valid_count zero.
   On error, out is unchanged. */
WingsStatus wings_group(WingsKeys keys, const WingsMeasure *values, const WingsRows *rows,
                        const WingsRange *range, WingsGroups *out);
void wings_groups_free(WingsGroups *groups);

/* Scalar reduction uses the same typed accumulators as grouped reduction. */
WingsStatus wings_reduce(WingsMeasure values, const WingsRows *rows, WingsGroup *out);

/* Equality tests use the same normalized keys as grouping and joins. */
WingsStatus wings_contains(WingsKeys keys, const WingsRows *rows, WingsKeys needle,
                           size_t row, bool *out);
WingsStatus wings_sequence_equal(WingsKeys left, const WingsRows *left_rows,
                                 WingsKeys right, const WingsRows *right_rows, bool *out);

/* Materialize each distinct key once, returning references into the original
   sides rather than copying values. Except and intersect preserve left order;
   union adds unseen right keys in right order. */
WingsStatus wings_set(WingsSet op, WingsKeys left, const WingsRows *left_rows,
                     WingsKeys right, const WingsRows *right_rows, WingsRefs *out);
void wings_refs_free(WingsRefs *refs);

/* Group members share a contiguous row-ID allocation. Groups follow first
   encounter order; member order follows the selected rows. The lookup
   owns its member index, but borrows the keys and input selection while it lives. */
WingsStatus wings_lookup(WingsKeys keys, const WingsRows *rows, const WingsRange *range,
                         WingsLookup **out);
size_t wings_lookup_len(const WingsLookup *lookup);
WingsRows wings_lookup_rows(const WingsLookup *lookup, size_t group);
WingsStatus wings_lookup_match(const WingsLookup *lookup, WingsKeys probe, size_t row,
                               bool match_nulls, WingsRows *out);
void wings_lookup_free(WingsLookup *lookup);

/* The cursor borrows its left input and right lookup. Pairs are streamed
   so duplicate matches do not require a Cartesian-product allocation.
   Missing sides use WINGS_MISSING. Right outer joins can swap inputs.
   A full join emits unmatched right rows in right encounter order. */
WingsStatus wings_join(const WingsLookup *right, WingsKeys left, const WingsRows *rows,
                       WingsJoinKind kind, bool match_nulls, WingsJoin **out);
bool wings_join_next(WingsJoin *join, WingsPair *out);
void wings_join_free(WingsJoin *join);

#endif
