#include "load.h"

#ifdef NUM_USE_OPENBLAS
#include <cblas.h>
#endif
#include <float.h>
#include <limits.h>
#include <math.h>

_Static_assert(sizeof(double) == 8 && DBL_MANT_DIG == 53 && DBL_MAX_EXP == 1024,
               "Numeric requires IEEE float64 doubles");

#ifdef NUM_USE_OPENBLAS
static int eligible(const NumView *view, ptrdiff_t width, size_t alignment)
{
    return view->stride == width && (uintptr_t)view->data % alignment == 0;
}
#endif

double num_dot_values(const NumView *left, const NumView *right, char format)
{
    if (left->length == 0) {
        return 0.0;
    }
    if (format == 'f') {
#ifdef NUM_USE_OPENBLAS
        if (left->length <= INT_MAX && eligible(left, sizeof(float), _Alignof(float)) &&
            eligible(right, sizeof(float), _Alignof(float))) {
            return scipy_cblas_sdot((blasint)left->length, (const float *)left->data, 1,
                             (const float *)right->data, 1);
        }
#endif

        float total = 0.0f;
        for (ptrdiff_t i = 0; i < left->length; ++i) {
            total += num_f32(left->data + i * left->stride) *
                     num_f32(right->data + i * right->stride);
        }
        return total;
    }

#ifdef NUM_USE_OPENBLAS
    if (left->length <= INT_MAX && eligible(left, sizeof(double), _Alignof(double)) &&
        eligible(right, sizeof(double), _Alignof(double))) {
        return scipy_cblas_ddot((blasint)left->length, (const double *)left->data, 1,
                         (const double *)right->data, 1);
    }
#endif

    double total = 0.0;
    for (ptrdiff_t i = 0; i < left->length; ++i) {
        total += num_f64(left->data + i * left->stride) *
                 num_f64(right->data + i * right->stride);
    }
    return total;
}

double num_norm_values(const NumView *values, char format)
{
    const ptrdiff_t n = values->length;
    if (n == 0) {
        return 0.0;
    }
#ifdef NUM_USE_OPENBLAS
    if (n <= INT_MAX) {
        if (format == 'f' && eligible(values, sizeof(float), _Alignof(float))) {
            return scipy_cblas_snrm2((blasint)n, (const float *)values->data, 1);
        }
        if (format == 'd' && eligible(values, sizeof(double), _Alignof(double))) {
            return scipy_cblas_dnrm2((blasint)n, (const double *)values->data, 1);
        }
    }
#endif

    /* Scaled sum of squares avoids intermediate overflow and underflow. */
    double scale = 0.0, sum = 1.0;
    int infinite = 0;
    for (ptrdiff_t i = 0; i < n; ++i) {
        const char *entry = values->data + i * values->stride;
        const double x = fabs(format == 'f' ? num_f32(entry) : num_f64(entry));
        if (isnan(x)) {
            return NAN;
        }
        if (isinf(x)) {
            infinite = 1;
        } else if (x != 0.0) {
            if (x > scale) {
                const double ratio = scale / x;
                sum = 1.0 + sum * ratio * ratio;
                scale = x;
            } else {
                const double ratio = x / scale;
                sum += ratio * ratio;
            }
        }
    }
    return infinite ? INFINITY : scale * sqrt(sum);
}
