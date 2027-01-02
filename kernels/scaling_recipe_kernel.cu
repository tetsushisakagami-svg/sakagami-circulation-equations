/*
 * CUDA scaling-recipe kernel source.
 * Verification Laboratory v4.106
 *
 * STATUS: NOT_EXECUTED / UNVERIFIED
 *
 * This file implements the same counter-based per-thread case evaluation as
 * scaling_recipe.gpu_cpu_emulation. It has not been executed on a GPU in this
 * laboratory. If nvcc is absent, the source is documentation plus a future
 * compile target. CPU emulation of the grid-stride loop is the tested path.
 *
 * Hypothesis outputs remain 仮説 / NOT_VERIFIED /
 * UNPROVEN_THOUGHT_EXPERIMENT.
 * Past record 0.81649658 = sqrt(2/3) is kept as RESOLVED_INPUT_ERROR.
 *
 * Compile only when a CUDA compiler exists:
 *   nvcc -O3 kernels/scaling_recipe_kernel.cu -o /tmp/scaling_recipe_kernel_cuda
 */

#include <math.h>
#include <stdint.h>

#ifndef SAKAGAMI_GPU_KERNEL_STATUS
#define SAKAGAMI_GPU_KERNEL_STATUS "NOT_EXECUTED"
#endif

static const double RESONANCE = 1.111;
static const double FATIGUE_LEVELS[5] = {0.1, 0.3, 0.5, 0.7, 0.85};
static const int DIMS[4] = {36, 72, 144, 288};
static const int DEFAULT_BASE_SEED = 21555;
static const double FATIGUE_REST_THRESHOLD = 0.8;
static const double SYMMETRY_ATOL = 1.0e-15;
static const int ORBIT_STEPS = 8;

__device__ static double phi_value(void)
{
    return (1.0 + sqrt(5.0)) / 2.0;
}

__device__ static double alpha_at(int index)
{
    if (index == 0) {
        return 1.0;
    }
    if (index == 1) {
        return 1.111;
    }
    if (index == 2) {
        return 1.2;
    }
    if (index == 3) {
        return phi_value();
    }
    return 1.5;
}

__device__ static double resonance_coordinate(int index, int dim, double alpha, long long case_id)
{
    double two_pi = 2.0 * acos(-1.0);
    double phase = two_pi * (double)index / (double)dim;
    long long jitter_key = case_id + (long long)DEFAULT_BASE_SEED + 17LL * (long long)index;
    double jitter = 1.0e-6 * (double)(jitter_key % 97LL);
    double inv_phi = 1.0 / phi_value();
    return sin(phase) + (alpha - 1.0) * cos(RESONANCE * phase) + inv_phi * sin(RESONANCE * phase) +
           jitter;
}

__device__ static int evaluate_case(long long case_id, double *residual_out, double *orbit_abs_out, int *rest_out)
{
    int alpha_index = (int)(case_id % 5LL);
    int dim_index = (int)((case_id / 5LL) % 4LL);
    int fatigue_index = (int)((case_id / 17LL) % 5LL);
    int peg_index = (int)((case_id / 31LL) % 2LL);
    double alpha = alpha_at(alpha_index);
    int dim = DIMS[dim_index];
    double fatigue = FATIGUE_LEVELS[fatigue_index];
    double delta = (peg_index == 0) ? (alpha / 10.0) : ((alpha - 1.0) / (double)(dim - 1));
    int i = (int)(case_id % (long long)dim);
    int j = (int)(((case_id / 7LL) + (long long)(dim / 3)) % (long long)dim);
    double ui = resonance_coordinate(i, dim, alpha, case_id);
    double uj = resonance_coordinate(j, dim, alpha, case_id);
    int gap = i - j;
    double decay;
    double sij;
    double sji;
    double residual;
    double omega = RESONANCE;
    double damping = 0.08 + 0.35 * fatigue;
    double rho = exp(-damping);
    double theta = omega * 0.05;
    double cos_t = cos(theta);
    double sin_t = sin(theta);
    double x = alpha - 1.0;
    double v = 0.05 * (double)((case_id % 11LL) - 5LL);
    double bound = 12.0 + 6.0 * fabs(alpha);
    double max_abs = fabs(x);
    double energy0 = 0.5 * (v * v + omega * omega * x * x);
    int step;

    if (gap < 0) {
        gap = -gap;
    }
    decay = pow(phi_value(), (double)(-gap));
    sij = (ui * uj) * RESONANCE + delta * decay;
    if (i == j) {
        sij += fabs(delta) + 1.0 + fabs(ui);
    }
    ui = resonance_coordinate(j, dim, alpha, case_id);
    uj = resonance_coordinate(i, dim, alpha, case_id);
    sji = (ui * uj) * RESONANCE + delta * decay;
    if (j == i) {
        sji += fabs(delta) + 1.0 + fabs(ui);
    }
    residual = fabs(sij - sji);
    *residual_out = residual;
    *rest_out = fatigue >= FATIGUE_REST_THRESHOLD ? 1 : 0;
    if (residual > SYMMETRY_ATOL) {
        *orbit_abs_out = INFINITY;
        return 0;
    }
    for (step = 0; step < ORBIT_STEPS; step++) {
        double x_next = rho * (x * cos_t + v * sin_t);
        double v_next = rho * (-x * sin_t + v * cos_t);
        x = x_next;
        v = v_next;
        if (fabs(x) > max_abs) {
            max_abs = fabs(x);
        }
        if (fabs(v) > max_abs) {
            max_abs = fabs(v);
        }
    }
    *orbit_abs_out = max_abs;
    if (!(max_abs <= bound)) {
        return 0;
    }
    {
        double energy1 = 0.5 * (v * v + omega * omega * x * x);
        if (energy1 > energy0 + 1.0e-12) {
            return 0;
        }
    }
    return 1;
}

__global__ void scaling_recipe_grid_stride(
    long long total_cases,
    unsigned long long *cases_passed,
    unsigned long long *rest_gated_cases
)
{
    long long case_id = (long long)blockIdx.x * (long long)blockDim.x + (long long)threadIdx.x;
    long long stride = (long long)gridDim.x * (long long)blockDim.x;
    for (; case_id < total_cases; case_id += stride) {
        double residual = 0.0;
        double orbit_abs = 0.0;
        int rest_active = 0;
        int ok = evaluate_case(case_id, &residual, &orbit_abs, &rest_active);
        if (ok) {
            atomicAdd(cases_passed, 1ULL);
            if (rest_active) {
                atomicAdd(rest_gated_cases, 1ULL);
            }
        }
    }
}

/* Host stub so the translation unit documents STATUS even without a launch. */
int sakagami_gpu_kernel_status_not_executed(void)
{
    return SAKAGAMI_GPU_KERNEL_STATUS[0] == 'N';
}
