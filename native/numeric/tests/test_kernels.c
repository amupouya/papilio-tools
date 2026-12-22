#include "numeric.h"

int main(void)
{
    const int32_t items[] = {1, 2, 4};
    const NumView reversed = {(const char *)&items[2], 3, -(ptrdiff_t)sizeof(int32_t)};
    const char selected[] = {1, 0, 1};
    const NumView mask = {selected, 3, 1};
    NumResult result;
    num_reduce_values(NUM_REDUCE_SUM, 'i', &reversed, &mask, 0, &result);
    if (result.bits != 5) {
        return 1;
    }

    const int32_t operand = 3;
    const NumView scalar = {(const char *)&operand, 3, 0};
    int32_t out[3];
    NumBinary multiply = num_binary_kernel('i');
    if (!multiply || multiply(NUM_MUL, &reversed, &scalar, (char *)out) != 0 ||
        out[0] != 12 || out[1] != 6 || out[2] != 3) {
        return 2;
    }

    const double vector[] = {3.0, 4.0};
    const NumView values = {(const char *)vector, 2, sizeof(double)};
    if (num_norm_values(&values, 'd') != 5.0 ||
        num_dot_values(&values, &values, 'd') != 25.0) {
        return 3;
    }
    return 0;
}
