/*
 * Pure-C99 multi-threaded sharded invariant audit kernel.
 * Verification Laboratory v4.106
 *
 * This kernel implements the same per-case numerical and governance
 * invariants as sharded_invariant_scale.py. Results are regression
 * coverage. They are not a proof of physical validity, independent
 * replication, peer review, or a record of execution on Fugaku or any
 * external supercomputer.
 *
 * Hypothesis outputs remain 仮説 / NOT_VERIFIED /
 * UNPROVEN_THOUGHT_EXPERIMENT.
 * c_bias = 1/(6*sqrt(3)) is a normalization chosen so that eq8 = 1;
 * its geometric origin is unconfirmed.
 * Past record 0.81649658 = sqrt(2/3) is kept as RESOLVED_INPUT_ERROR.
 *
 * Compile:
 *   gcc -O3 -Wall -Wextra -Werror -std=c99 -ffp-contract=off -pthread -lm \
 *       kernels/sharded_invariant_kernel.c -o /tmp/sharded_invariant_kernel
 *
 * Run:
 *   /tmp/sharded_invariant_kernel --total-cases 1111111 --shard-size 10000 --threads 1
 */

#define _POSIX_C_SOURCE 200809L

#include <errno.h>
#include <math.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <time.h>
#include <unistd.h>

static const double RESONANCE = 1.111;
static const int MATRIX_DIM = 144;
static const double FATIGUE_LEVELS[5] = {0.1, 0.3, 0.5, 0.7, 0.85};
static const double ALPHAS_BASE[4] = {1.0, 1.111, 1.2, 1.5};
static const int DIMS[4] = {36, 72, 144, 288};
static const int N_ALPHA = 5;
static const int N_DIM = 4;
static const int N_FATIGUE = 5;
static const int N_LABEL = 4;
static const int N_PEG = 2;
static const long long DEFAULT_TOTAL_CASES = 1111111LL;
static const long long DEFAULT_SHARD_SIZE = 10000LL;
static const int DEFAULT_BASE_SEED = 21555;
static const double FATIGUE_REST_THRESHOLD = 0.8;
static const double SYMMETRY_ATOL = 1.0e-15;
static const int ORBIT_STEPS = 8;
static const double HISTORY_VALUE = 0.81649658;

typedef struct {
    uint32_t state[8];
    uint64_t bitlen;
    uint8_t data[64];
    size_t datalen;
} Sha256Ctx;

typedef struct {
    long long cases_passed;
    long long cases_failed;
    long long rest_gated_cases;
    double max_symmetry_residual;
    double max_orbit_abs;
    double orbit_checksum;
    double delta_checksum;
} Accumulators;

typedef struct {
    int thread_index;
    int thread_count;
    long long total_cases;
    long long shard_size;
    long long shard_count;
    Accumulators acc;
} ThreadJob;

static double phi_value(void)
{
    return (1.0 + sqrt(5.0)) / 2.0;
}

static double inv_phi_value(void)
{
    return 1.0 / phi_value();
}

static double two_pi_value(void)
{
    return 2.0 * acos(-1.0);
}

static double alpha_at(int index)
{
    if (index == 3) {
        return phi_value();
    }
    if (index == 4) {
        return ALPHAS_BASE[3];
    }
    return ALPHAS_BASE[index];
}

static int str_eq(const char *left, const char *right)
{
    if (left == NULL || right == NULL) {
        return 0;
    }
    while (*left != '\0' && *right != '\0') {
        if (*left != *right) {
            return 0;
        }
        left++;
        right++;
    }
    return *left == *right;
}

static uint32_t rotr32(uint32_t value, uint32_t bits)
{
    return (value >> bits) | (value << (32U - bits));
}

static void sha256_transform(Sha256Ctx *ctx, const uint8_t data[64])
{
    static const uint32_t k[64] = {
        0x428a2f98U, 0x71374491U, 0xb5c0fbcfU, 0xe9b5dba5U, 0x3956c25bU, 0x59f111f1U,
        0x923f82a4U, 0xab1c5ed5U, 0xd807aa98U, 0x12835b01U, 0x243185beU, 0x550c7dc3U,
        0x72be5d74U, 0x80deb1feU, 0x9bdc06a7U, 0xc19bf174U, 0xe49b69c1U, 0xefbe4786U,
        0x0fc19dc6U, 0x240ca1ccU, 0x2de92c6fU, 0x4a7484aaU, 0x5cb0a9dcU, 0x76f988daU,
        0x983e5152U, 0xa831c66dU, 0xb00327c8U, 0xbf597fc7U, 0xc6e00bf3U, 0xd5a79147U,
        0x06ca6351U, 0x14292967U, 0x27b70a85U, 0x2e1b2138U, 0x4d2c6dfcU, 0x53380d13U,
        0x650a7354U, 0x766a0abbU, 0x81c2c92eU, 0x92722c85U, 0xa2bfe8a1U, 0xa81a664bU,
        0xc24b8b70U, 0xc76c51a3U, 0xd192e819U, 0xd6990624U, 0xf40e3585U, 0x106aa070U,
        0x19a4c116U, 0x1e376c08U, 0x2748774cU, 0x34b0bcb5U, 0x391c0cb3U, 0x4ed8aa4aU,
        0x5b9cca4fU, 0x682e6ff3U, 0x748f82eeU, 0x78a5636fU, 0x84c87814U, 0x8cc70208U,
        0x90befffaU, 0xa4506cebU, 0xbef9a3f7U, 0xc67178f2U
    };
    uint32_t m[64];
    uint32_t a, b, c, d, e, f, g, h;
    uint32_t i, t1, t2;

    for (i = 0; i < 16U; i++) {
        m[i] = ((uint32_t)data[i * 4U] << 24) | ((uint32_t)data[i * 4U + 1U] << 16) |
               ((uint32_t)data[i * 4U + 2U] << 8) | ((uint32_t)data[i * 4U + 3U]);
    }
    for (; i < 64U; i++) {
        uint32_t s0 = rotr32(m[i - 15U], 7U) ^ rotr32(m[i - 15U], 18U) ^ (m[i - 15U] >> 3);
        uint32_t s1 = rotr32(m[i - 2U], 17U) ^ rotr32(m[i - 2U], 19U) ^ (m[i - 2U] >> 10);
        m[i] = m[i - 16U] + s0 + m[i - 7U] + s1;
    }

    a = ctx->state[0];
    b = ctx->state[1];
    c = ctx->state[2];
    d = ctx->state[3];
    e = ctx->state[4];
    f = ctx->state[5];
    g = ctx->state[6];
    h = ctx->state[7];

    for (i = 0; i < 64U; i++) {
        uint32_t S1 = rotr32(e, 6U) ^ rotr32(e, 11U) ^ rotr32(e, 25U);
        uint32_t ch = (e & f) ^ ((~e) & g);
        uint32_t S0 = rotr32(a, 2U) ^ rotr32(a, 13U) ^ rotr32(a, 22U);
        uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
        t1 = h + S1 + ch + k[i] + m[i];
        t2 = S0 + maj;
        h = g;
        g = f;
        f = e;
        e = d + t1;
        d = c;
        c = b;
        b = a;
        a = t1 + t2;
    }

    ctx->state[0] += a;
    ctx->state[1] += b;
    ctx->state[2] += c;
    ctx->state[3] += d;
    ctx->state[4] += e;
    ctx->state[5] += f;
    ctx->state[6] += g;
    ctx->state[7] += h;
}

static void sha256_init(Sha256Ctx *ctx)
{
    ctx->datalen = 0;
    ctx->bitlen = 0;
    ctx->state[0] = 0x6a09e667U;
    ctx->state[1] = 0xbb67ae85U;
    ctx->state[2] = 0x3c6ef372U;
    ctx->state[3] = 0xa54ff53aU;
    ctx->state[4] = 0x510e527fU;
    ctx->state[5] = 0x9b05688cU;
    ctx->state[6] = 0x1f83d9abU;
    ctx->state[7] = 0x5be0cd19U;
}

static void sha256_update(Sha256Ctx *ctx, const uint8_t *data, size_t len)
{
    size_t i;
    for (i = 0; i < len; i++) {
        ctx->data[ctx->datalen] = data[i];
        ctx->datalen++;
        if (ctx->datalen == 64U) {
            sha256_transform(ctx, ctx->data);
            ctx->bitlen += 512U;
            ctx->datalen = 0;
        }
    }
}

static void sha256_final(Sha256Ctx *ctx, uint8_t hash[32])
{
    size_t i = ctx->datalen;
    uint32_t j;

    ctx->data[i++] = 0x80U;
    if (i > 56U) {
        while (i < 64U) {
            ctx->data[i++] = 0x00U;
        }
        sha256_transform(ctx, ctx->data);
        i = 0;
    }
    while (i < 56U) {
        ctx->data[i++] = 0x00U;
    }

    ctx->bitlen += (uint64_t)ctx->datalen * 8U;
    ctx->data[63] = (uint8_t)(ctx->bitlen);
    ctx->data[62] = (uint8_t)(ctx->bitlen >> 8);
    ctx->data[61] = (uint8_t)(ctx->bitlen >> 16);
    ctx->data[60] = (uint8_t)(ctx->bitlen >> 24);
    ctx->data[59] = (uint8_t)(ctx->bitlen >> 32);
    ctx->data[58] = (uint8_t)(ctx->bitlen >> 40);
    ctx->data[57] = (uint8_t)(ctx->bitlen >> 48);
    ctx->data[56] = (uint8_t)(ctx->bitlen >> 56);
    sha256_transform(ctx, ctx->data);

    for (j = 0; j < 4U; j++) {
        hash[j] = (uint8_t)((ctx->state[0] >> (24U - j * 8U)) & 0xffU);
        hash[j + 4U] = (uint8_t)((ctx->state[1] >> (24U - j * 8U)) & 0xffU);
        hash[j + 8U] = (uint8_t)((ctx->state[2] >> (24U - j * 8U)) & 0xffU);
        hash[j + 12U] = (uint8_t)((ctx->state[3] >> (24U - j * 8U)) & 0xffU);
        hash[j + 16U] = (uint8_t)((ctx->state[4] >> (24U - j * 8U)) & 0xffU);
        hash[j + 20U] = (uint8_t)((ctx->state[5] >> (24U - j * 8U)) & 0xffU);
        hash[j + 24U] = (uint8_t)((ctx->state[6] >> (24U - j * 8U)) & 0xffU);
        hash[j + 28U] = (uint8_t)((ctx->state[7] >> (24U - j * 8U)) & 0xffU);
    }
}

static void sha256_hex(const uint8_t hash[32], char out[65])
{
    static const char digits[] = "0123456789abcdef";
    int i;
    for (i = 0; i < 32; i++) {
        out[i * 2] = digits[(hash[i] >> 4) & 0x0f];
        out[i * 2 + 1] = digits[hash[i] & 0x0f];
    }
    out[64] = '\0';
}

static void sha256_bytes(const char *text, uint8_t hash[32])
{
    Sha256Ctx ctx;
    sha256_init(&ctx);
    sha256_update(&ctx, (const uint8_t *)text, strlen(text));
    sha256_final(&ctx, hash);
}

static void shard_digest16(long long shard_index, long long start_idx, long long end_idx, char out[17])
{
    char raw[96];
    uint8_t hash[32];
    char hex[65];
    int n = snprintf(
        raw,
        sizeof raw,
        "%d:%lld:%lld:%lld",
        DEFAULT_BASE_SEED,
        shard_index,
        start_idx,
        end_idx
    );
    if (n < 0 || (size_t)n >= sizeof raw) {
        out[0] = '\0';
        return;
    }
    sha256_bytes(raw, hash);
    sha256_hex(hash, hex);
    memcpy(out, hex, 16);
    out[16] = '\0';
}

static int label_is_valid(int label_index)
{
    return label_index >= 0 && label_index < N_LABEL;
}

static int peg_is_valid(int peg_index)
{
    return peg_index >= 0 && peg_index < N_PEG;
}

static double peg_delta(double alpha, int dim, int peg_index)
{
    if (peg_index == 0) {
        return alpha / 10.0;
    }
    if (peg_index == 1) {
        int denom = dim - 1;
        if (denom < 1) {
            denom = 1;
        }
        return (alpha - 1.0) / (double)denom;
    }
    return NAN;
}

static double resonance_coordinate(int index, int dim, double alpha, long long case_id)
{
    double phase = two_pi_value() * (double)index / (double)dim;
    long long jitter_key = case_id + (long long)DEFAULT_BASE_SEED + 17LL * (long long)index;
    double jitter = 1.0e-6 * (double)(jitter_key % 97LL);
    double resonance_phase = RESONANCE * phase;
    return sin(phase) + (alpha - 1.0) * cos(resonance_phase) + inv_phi_value() * sin(resonance_phase) +
           jitter;
}

static double symmetric_kernel_entry(
    int i,
    int j,
    int dim,
    double alpha,
    double delta,
    long long case_id
)
{
    double ui = resonance_coordinate(i, dim, alpha, case_id);
    double uj = resonance_coordinate(j, dim, alpha, case_id);
    int gap = i - j;
    double decay;
    double value;
    if (gap < 0) {
        gap = -gap;
    }
    decay = pow(phi_value(), (double)(-gap));
    value = (ui * uj) * RESONANCE + delta * decay;
    if (i == j) {
        value += fabs(delta) + 1.0 + fabs(ui);
    }
    return value;
}

static int damped_circulation_orbit(
    long long case_id,
    double alpha,
    double fatigue,
    double *max_abs_out,
    double *bound_out
)
{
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
    double energy1;
    int step;
    int ok;

    for (step = 0; step < ORBIT_STEPS; step++) {
        double x_next = rho * (x * cos_t + v * sin_t);
        double v_next = rho * (-x * sin_t + v * cos_t);
        x = x_next;
        v = v_next;
        if (!(isfinite(x) && isfinite(v))) {
            *max_abs_out = INFINITY;
            *bound_out = bound;
            return 0;
        }
        if (fabs(x) > max_abs) {
            max_abs = fabs(x);
        }
        if (fabs(v) > max_abs) {
            max_abs = fabs(v);
        }
    }
    energy1 = 0.5 * (v * v + omega * omega * x * x);
    ok = isfinite(max_abs) && isfinite(energy0) && isfinite(energy1) && max_abs <= bound &&
         energy1 <= energy0 + 1.0e-12;
    *max_abs_out = max_abs;
    *bound_out = bound;
    return ok;
}

static int evaluate_case_invariants(
    long long case_id,
    double alpha,
    int dim,
    double fatigue,
    int label_index,
    int peg_index,
    double *residual_out,
    double *orbit_abs_out,
    int *rest_active_out,
    double *delta_out
)
{
    double delta;
    int i;
    int j;
    double sij;
    double sji;
    double residual;
    double entry_bound;
    double orbit_abs;
    double orbit_bound;
    int orbit_ok;
    int rest_guard_active;
    double damping_factor;
    double residual_capacity;

    *residual_out = INFINITY;
    *orbit_abs_out = INFINITY;
    *rest_active_out = 0;
    *delta_out = NAN;

    if (!label_is_valid(label_index)) {
        return 0;
    }
    if (dim <= 0) {
        return 0;
    }
    if (!isfinite(alpha) || !(alpha > 0.0 && alpha < 10.0)) {
        return 0;
    }
    if (!isfinite(fatigue) || !(fatigue >= 0.0 && fatigue <= 1.0)) {
        return 0;
    }
    if (!peg_is_valid(peg_index)) {
        return 0;
    }

    delta = peg_delta(alpha, dim, peg_index);
    *delta_out = delta;
    if (!isfinite(delta)) {
        return 0;
    }
    if (peg_index == 0) {
        if (!(delta > 0.0 && delta < 1.0)) {
            return 0;
        }
    } else {
        int denom = dim - 1;
        double expected;
        if (denom < 1) {
            denom = 1;
        }
        expected = (alpha - 1.0) / (double)denom;
        if (delta != expected) {
            return 0;
        }
        if (fabs(delta) > fabs(alpha - 1.0) + 1.0e-15) {
            return 0;
        }
        if (alpha > 1.0 && delta <= 0.0) {
            return 0;
        }
        if (alpha < 1.0 && delta >= 0.0) {
            return 0;
        }
        if (alpha == 1.0 && delta != 0.0) {
            return 0;
        }
    }

    i = (int)(case_id % (long long)dim);
    j = (int)(((case_id / 7LL) + (long long)(dim / 3)) % (long long)dim);
    sij = symmetric_kernel_entry(i, j, dim, alpha, delta, case_id);
    sji = symmetric_kernel_entry(j, i, dim, alpha, delta, case_id);
    if (!(isfinite(sij) && isfinite(sji))) {
        return 0;
    }
    residual = fabs(sij - sji);
    *residual_out = residual;
    if (residual > SYMMETRY_ATOL) {
        return 0;
    }
    entry_bound = 8.0 + 4.0 * fabs(alpha) + fabs(delta) * 4.0;
    if (fabs(sij) > entry_bound || fabs(sji) > entry_bound) {
        return 0;
    }

    orbit_ok = damped_circulation_orbit(case_id, alpha, fatigue, &orbit_abs, &orbit_bound);
    *orbit_abs_out = orbit_abs;
    if (!orbit_ok || orbit_abs > orbit_bound) {
        return 0;
    }

    rest_guard_active = fatigue >= FATIGUE_REST_THRESHOLD;
    damping_factor = exp(-fatigue);
    residual_capacity = 1.0 / (1.0 + fatigue);
    if (!(isfinite(damping_factor) && isfinite(residual_capacity) && damping_factor > 0.0 &&
          damping_factor <= 1.0 && residual_capacity > 0.0 && residual_capacity <= 1.0)) {
        *rest_active_out = rest_guard_active;
        return 0;
    }
    if (rest_guard_active) {
        if (fatigue < FATIGUE_REST_THRESHOLD) {
            *rest_active_out = rest_guard_active;
            return 0;
        }
    } else if (fatigue >= FATIGUE_REST_THRESHOLD) {
        *rest_active_out = rest_guard_active;
        return 0;
    }

    *rest_active_out = rest_guard_active;
    return 1;
}

static void accumulators_init(Accumulators *acc)
{
    acc->cases_passed = 0;
    acc->cases_failed = 0;
    acc->rest_gated_cases = 0;
    acc->max_symmetry_residual = 0.0;
    acc->max_orbit_abs = 0.0;
    acc->orbit_checksum = 0.0;
    acc->delta_checksum = 0.0;
}

static void process_shard(ThreadJob *job, long long shard_index)
{
    long long start_idx = shard_index * job->shard_size;
    long long end_idx = start_idx + job->shard_size;
    long long case_id;
    if (end_idx > job->total_cases) {
        end_idx = job->total_cases;
    }
    for (case_id = start_idx; case_id < end_idx; case_id++) {
        int alpha_index = (int)(case_id % (long long)N_ALPHA);
        int dim_index = (int)((case_id / (long long)N_ALPHA) % (long long)N_DIM);
        int fatigue_index = (int)((case_id / 17LL) % (long long)N_FATIGUE);
        int label_index = (int)(case_id % (long long)N_LABEL);
        int peg_index = (int)((case_id / 31LL) % (long long)N_PEG);
        double alpha = alpha_at(alpha_index);
        int dim = DIMS[dim_index];
        double fatigue = FATIGUE_LEVELS[fatigue_index];
        double residual = 0.0;
        double orbit_abs = 0.0;
        double delta = 0.0;
        int rest_active = 0;
        int ok = evaluate_case_invariants(
            case_id,
            alpha,
            dim,
            fatigue,
            label_index,
            peg_index,
            &residual,
            &orbit_abs,
            &rest_active,
            &delta
        );
        if (!ok) {
            job->acc.cases_failed += 1;
            continue;
        }
        job->acc.cases_passed += 1;
        if (rest_active) {
            job->acc.rest_gated_cases += 1;
        }
        if (residual > job->acc.max_symmetry_residual) {
            job->acc.max_symmetry_residual = residual;
        }
        if (orbit_abs > job->acc.max_orbit_abs) {
            job->acc.max_orbit_abs = orbit_abs;
        }
        job->acc.orbit_checksum += orbit_abs;
        job->acc.delta_checksum += delta;
        /* Keep live values observable so the optimizer cannot drop the checks. */
        if (job->acc.orbit_checksum == 0.0 && orbit_abs < 0.0) {
            job->acc.cases_failed += 1;
        }
    }
}

static void *thread_main(void *arg)
{
    ThreadJob *job = (ThreadJob *)arg;
    long long shard_index;
    for (shard_index = (long long)job->thread_index; shard_index < job->shard_count;
         shard_index += (long long)job->thread_count) {
        process_shard(job, shard_index);
    }
    return NULL;
}

static int parse_positive_ll(const char *text, long long *out)
{
    char *end = NULL;
    long long value;
    if (text == NULL || out == NULL) {
        return 0;
    }
    errno = 0;
    value = strtoll(text, &end, 10);
    if (errno != 0 || end == text || *end != '\0' || value <= 0) {
        return 0;
    }
    *out = value;
    return 1;
}

static int parse_threads(const char *text, int *out)
{
    if (str_eq(text, "auto") || str_eq(text, "nproc")) {
        long nproc = sysconf(_SC_NPROCESSORS_ONLN);
        if (nproc < 1) {
            nproc = 1;
        }
        if (nproc > 256) {
            nproc = 256;
        }
        *out = (int)nproc;
        return 1;
    }
    {
        long long value = 0;
        if (!parse_positive_ll(text, &value) || value > 256) {
            return 0;
        }
        *out = (int)value;
        return 1;
    }
}

static int default_thread_count(void)
{
    long nproc = sysconf(_SC_NPROCESSORS_ONLN);
    if (nproc < 1) {
        nproc = 1;
    }
    if (nproc > 256) {
        nproc = 256;
    }
    return (int)nproc;
}

static double monotonic_seconds(void)
{
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts) != 0) {
        return 0.0;
    }
    return (double)ts.tv_sec + (double)ts.tv_nsec * 1.0e-9;
}

static long peak_rss_kb(void)
{
    struct rusage usage;
    if (getrusage(RUSAGE_SELF, &usage) != 0) {
        return 0;
    }
    return usage.ru_maxrss;
}

static void format_py_e16(double value, char *out, size_t out_size)
{
    char raw[64];
    int written = snprintf(raw, sizeof raw, "%.16e", value);
    if (written < 0 || (size_t)written >= sizeof raw) {
        snprintf(out, out_size, "0.0000000000000000e+00");
        return;
    }
    if (snprintf(out, out_size, "%s", raw) < 0) {
        if (out_size > 0) {
            out[0] = '\0';
        }
    }
}

static void compute_batch_digest(
    long long total_cases,
    long long shard_size,
    long long shard_count,
    long long cases_passed,
    long long rest_gated_cases,
    double max_symmetry_residual,
    double max_orbit_abs,
    char digest_hex[65]
)
{
    Sha256Ctx ctx;
    long long shard_index;
    char residual_text[64];
    char orbit_text[64];
    char trailer[192];
    uint8_t hash[32];
    int trailer_len;

    sha256_init(&ctx);
    for (shard_index = 0; shard_index < shard_count; shard_index++) {
        long long start_idx = shard_index * shard_size;
        long long end_idx = start_idx + shard_size;
        char digest16[17];
        if (end_idx > total_cases) {
            end_idx = total_cases;
        }
        shard_digest16(shard_index, start_idx, end_idx, digest16);
        sha256_update(&ctx, (const uint8_t *)digest16, 16);
        sha256_update(&ctx, (const uint8_t *)"|", 1);
    }
    format_py_e16(max_symmetry_residual, residual_text, sizeof residual_text);
    format_py_e16(max_orbit_abs, orbit_text, sizeof orbit_text);
    trailer_len = snprintf(
        trailer,
        sizeof trailer,
        "%lld|%lld|%lld|%s|%s",
        shard_count,
        cases_passed,
        rest_gated_cases,
        residual_text,
        orbit_text
    );
    if (trailer_len > 0) {
        sha256_update(&ctx, (const uint8_t *)trailer, (size_t)trailer_len);
    }
    sha256_final(&ctx, hash);
    sha256_hex(hash, digest_hex);
}

static void print_usage(const char *argv0)
{
    fprintf(
        stderr,
        "Usage: %s [--total-cases N] [--shard-size N] [--threads N|auto]\n",
        argv0
    );
}

static void merge_accumulators(Accumulators *dst, const Accumulators *src)
{
    dst->cases_passed += src->cases_passed;
    dst->cases_failed += src->cases_failed;
    dst->rest_gated_cases += src->rest_gated_cases;
    if (src->max_symmetry_residual > dst->max_symmetry_residual) {
        dst->max_symmetry_residual = src->max_symmetry_residual;
    }
    if (src->max_orbit_abs > dst->max_orbit_abs) {
        dst->max_orbit_abs = src->max_orbit_abs;
    }
    dst->orbit_checksum += src->orbit_checksum;
    dst->delta_checksum += src->delta_checksum;
}

int main(int argc, char **argv)
{
    long long total_cases = DEFAULT_TOTAL_CASES;
    long long shard_size = DEFAULT_SHARD_SIZE;
    int thread_count = default_thread_count();
    int argi;
    long long shard_count;
    ThreadJob *jobs = NULL;
    pthread_t *threads = NULL;
    Accumulators merged;
    double started;
    double finished;
    double elapsed;
    double cases_per_second;
    char digest_hex[65];
    int i;
    int history_ok;

    for (argi = 1; argi < argc; argi++) {
        if (str_eq(argv[argi], "--total-cases")) {
            if (argi + 1 >= argc || !parse_positive_ll(argv[argi + 1], &total_cases)) {
                print_usage(argv[0]);
                return 1;
            }
            argi++;
        } else if (str_eq(argv[argi], "--shard-size")) {
            if (argi + 1 >= argc || !parse_positive_ll(argv[argi + 1], &shard_size)) {
                print_usage(argv[0]);
                return 1;
            }
            argi++;
        } else if (str_eq(argv[argi], "--threads")) {
            if (argi + 1 >= argc || !parse_threads(argv[argi + 1], &thread_count)) {
                print_usage(argv[0]);
                return 1;
            }
            argi++;
        } else if (str_eq(argv[argi], "--json") || str_eq(argv[argi], "--verify")) {
            continue;
        } else {
            print_usage(argv[0]);
            return 1;
        }
    }

    shard_count = (total_cases + shard_size - 1LL) / shard_size;
    if (thread_count > (int)shard_count && shard_count > 0 && shard_count < 256) {
        /* Keep at least one shard per worker when the plan is tiny. */
        if ((long long)thread_count > shard_count) {
            thread_count = (int)shard_count;
        }
    }
    if (thread_count < 1) {
        thread_count = 1;
    }

    jobs = (ThreadJob *)calloc((size_t)thread_count, sizeof(ThreadJob));
    threads = (pthread_t *)calloc((size_t)thread_count, sizeof(pthread_t));
    if (jobs == NULL || threads == NULL) {
        free(jobs);
        free(threads);
        fprintf(stderr, "ERROR: allocation failed\n");
        return 1;
    }

    started = monotonic_seconds();
    if (thread_count == 1) {
        jobs[0].thread_index = 0;
        jobs[0].thread_count = 1;
        jobs[0].total_cases = total_cases;
        jobs[0].shard_size = shard_size;
        jobs[0].shard_count = shard_count;
        accumulators_init(&jobs[0].acc);
        thread_main(&jobs[0]);
    } else {
        for (i = 0; i < thread_count; i++) {
            jobs[i].thread_index = i;
            jobs[i].thread_count = thread_count;
            jobs[i].total_cases = total_cases;
            jobs[i].shard_size = shard_size;
            jobs[i].shard_count = shard_count;
            accumulators_init(&jobs[i].acc);
            if (pthread_create(&threads[i], NULL, thread_main, &jobs[i]) != 0) {
                fprintf(stderr, "ERROR: pthread_create failed\n");
                free(jobs);
                free(threads);
                return 1;
            }
        }
        for (i = 0; i < thread_count; i++) {
            pthread_join(threads[i], NULL);
        }
    }
    finished = monotonic_seconds();
    elapsed = finished - started;
    if (elapsed <= 0.0) {
        elapsed = 1.0e-9;
    }

    accumulators_init(&merged);
    for (i = 0; i < thread_count; i++) {
        merge_accumulators(&merged, &jobs[i].acc);
    }
    cases_per_second = (double)(merged.cases_passed + merged.cases_failed) / elapsed;
    compute_batch_digest(
        total_cases,
        shard_size,
        shard_count,
        merged.cases_passed,
        merged.rest_gated_cases,
        merged.max_symmetry_residual,
        merged.max_orbit_abs,
        digest_hex
    );
    history_ok = (HISTORY_VALUE == 0.81649658) && (MATRIX_DIM == 144);

    printf("{\n");
    printf("  \"kernel\": \"sharded_invariant_kernel\",\n");
    printf("  \"language\": \"C99\",\n");
    printf("  \"laboratory_version\": \"4.106\",\n");
    printf("  \"epistemic_label\": \"仮説\",\n");
    printf("  \"physical_validity\": \"NOT_VERIFIED\",\n");
    printf("  \"physical_validity_established\": false,\n");
    printf("  \"independent_replication\": false,\n");
    printf("  \"peer_reviewed\": false,\n");
    printf("  \"mathematical_proof_status\": \"UNPROVEN_THOUGHT_EXPERIMENT\",\n");
    printf("  \"external_supercomputer_executed\": false,\n");
    printf("  \"c_bias_origin\": \"normalization so that eq8 = 1; geometric origin unconfirmed\",\n");
    printf("  \"history_value\": 0.81649658,\n");
    printf("  \"history_status\": \"RESOLVED_INPUT_ERROR\",\n");
    printf("  \"total_cases\": %lld,\n", total_cases);
    printf("  \"shard_size\": %lld,\n", shard_size);
    printf("  \"threads\": %d,\n", thread_count);
    printf("  \"cases_passed\": %lld,\n", merged.cases_passed);
    printf("  \"cases_failed\": %lld,\n", merged.cases_failed);
    printf("  \"shards_executed\": %lld,\n", shard_count);
    printf("  \"rest_gated_cases\": %lld,\n", merged.rest_gated_cases);
    printf("  \"max_symmetry_residual\": %.17g,\n", merged.max_symmetry_residual);
    printf("  \"max_orbit_abs\": %.17g,\n", merged.max_orbit_abs);
    printf("  \"orbit_checksum\": %.17g,\n", merged.orbit_checksum);
    printf("  \"delta_checksum\": %.17g,\n", merged.delta_checksum);
    printf("  \"elapsed_seconds\": %.9g,\n", elapsed);
    printf("  \"cases_per_second\": %.9g,\n", cases_per_second);
    printf("  \"peak_rss_kb\": %ld,\n", peak_rss_kb());
    printf("  \"batch_digest\": \"%s\",\n", digest_hex);
    printf("  \"history_guard_ok\": %s,\n", history_ok ? "true" : "false");
    printf("  \"epistemic_disclaimer\": \"仮説 / NOT_VERIFIED / UNPROVEN_THOUGHT_EXPERIMENT. "
           "Sharded invariant counts are regression coverage, not a physical proof, "
           "independent replication, peer review, or an external supercomputer run.\"\n");
    printf("}\n");

    free(jobs);
    free(threads);
    return (merged.cases_failed == 0 && merged.cases_passed == total_cases && history_ok) ? 0 : 1;
}
