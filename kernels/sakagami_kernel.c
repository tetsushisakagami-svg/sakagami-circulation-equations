/*
 * Pure-C99 reference kernel for Sakagami 1L special-bridge formulas.
 * Verification Laboratory v4.105
 *
 * Numerical evaluations only. Matching IEEE-754 binary64 results is a
 * local parity observation (観測 / LOCAL_BENCHMARK_ONLY). It is not a
 * proof of physical validity. Bridge formulas remain hypotheses (仮説)
 * with physical_validity NOT_VERIFIED.
 *
 * c_bias = 1/(6*sqrt(3)) is a normalization chosen so that eq8 = 1;
 * its geometric origin is unconfirmed.
 * Past record 0.81649658 = sqrt(2/3) is kept as RESOLVED_INPUT_ERROR.
 *
 * Compile:
 *   gcc -O3 -Wall -Wextra -Werror -std=c99 kernels/sakagami_kernel.c -lm
 *
 * Run:
 *   ./a.out --verify
 *   ./a.out --bench 200000
 */

#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <time.h>

static const double C_LIGHT = 299792458.0;
static const double HBAR = 1.054571817e-34;
static const double G_NEWTON = 6.67430e-11;
static const double K_COULOMB = 8.9875517923e9;
static const double T_REF = 1.0;
static const double LENGTH_REF = 1.0;
static const double R_REF = 1.0;
static const double PHYSICAL_FLOOR = 1.0e-9;
static const double DEFAULT_LAMBDA = 1.0e-3;
static const double DEFAULT_V = 0.6 * 299792458.0;
static const double DEFAULT_P = 0.5 * 299792458.0;
static const double DEFAULT_U = 0.4 * 299792458.0;
static const double DEFAULT_VADD = 0.5 * 299792458.0;
static const double DEFAULT_BETA = 0.3;
static const double DEFAULT_R_GR = 10000.0;
static const double DEFAULT_MASS = 5.972e24;
static const double DEFAULT_DQ = 10.0;
static const double DEFAULT_TEMP = 300.0;
static const double DEFAULT_DX = 1.0e-10;
static const double DEFAULT_CHARGE = 1.0e-9;
static const double DEFAULT_R_EM = 0.05;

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

static double c_bias_value(void)
{
    return 1.0 / (6.0 * sqrt(3.0));
}

static double kappa_value(void)
{
    return c_bias_value() * sqrt(3.0);
}

static double eps_guard(double lam)
{
    double kappa = kappa_value();
    return (lam * kappa) * (lam * kappa);
}

static double sr_lorentz_gamma_bridged(double v, double c, double lam)
{
    double beta = v / c;
    double radicand = 1.0 - beta * beta + eps_guard(lam);
    return 1.0 / sqrt(radicand);
}

static double sr_energy_momentum_bridged(double p, double m, double c, double lam)
{
    double rest = m * c * c;
    double spatial = p * c;
    double scale = hypot(spatial, rest);
    double correction;
    if (scale == 0.0) {
        scale = PHYSICAL_FLOOR;
    }
    correction = (lam * kappa_value() * scale) * (lam * kappa_value() * scale);
    return sqrt(spatial * spatial + rest * rest + correction);
}

static double sr_proper_time_bridged(double dt, double v, double c, double lam)
{
    return dt / sr_lorentz_gamma_bridged(v, c, lam);
}

static double sr_velocity_addition_bridged(double u, double v, double c, double lam)
{
    double beta_u;
    double beta_v;
    double scale;
    double rapidity;
    if (lam == 0.0) {
        double denom = 1.0 + (u / c) * (v / c);
        return c * ((u / c) + (v / c)) / denom;
    }
    beta_u = u / c;
    beta_v = v / c;
    scale = sqrt(1.0 + eps_guard(lam));
    rapidity = atanh(beta_u / scale) + atanh(beta_v / scale);
    return c * tanh(rapidity);
}

static double sr_doppler_bridged(double beta, double lam)
{
    double eps = eps_guard(lam);
    double numer = 1.0 - beta + eps;
    double denom = 1.0 + beta + eps;
    return sqrt(numer / denom);
}

static double gr_schwarzschild_redshift_bridged(double r, double mass, double c, double lam)
{
    double rs = 2.0 * G_NEWTON * mass / (c * c);
    double lapse_sq;
    if (lam == 0.0) {
        lapse_sq = 1.0 - rs / r;
        return 1.0 / sqrt(lapse_sq) - 1.0;
    }
    lapse_sq = 1.0 - rs / r + eps_guard(lam);
    return 1.0 / sqrt(lapse_sq) - 1.0;
}

static double thermo_clausius_entropy_bridged(double dQ, double temperature, double lam, double t_ref)
{
    double denom = temperature + lam * kappa_value() * t_ref;
    return dQ / denom;
}

static double quantum_min_momentum_bridged(double delta_x, double hbar, double lam, double length_ref)
{
    double denom = delta_x + lam * kappa_value() * length_ref;
    return (hbar / 2.0) / denom;
}

static double em_coulomb_field_bridged(double charge, double r, double k_e, double lam, double r_ref)
{
    double guard = lam * kappa_value() * r_ref;
    double denom = r * r + guard * guard;
    return k_e * charge / denom;
}

static double eval_bridge(int index, double lam)
{
    switch (index) {
    case 0:
        return sr_lorentz_gamma_bridged(DEFAULT_V, C_LIGHT, lam);
    case 1:
        return sr_energy_momentum_bridged(DEFAULT_P, 1.0, C_LIGHT, lam);
    case 2:
        return sr_proper_time_bridged(1.0, DEFAULT_V, C_LIGHT, lam);
    case 3:
        return sr_velocity_addition_bridged(DEFAULT_U, DEFAULT_VADD, C_LIGHT, lam);
    case 4:
        return sr_doppler_bridged(DEFAULT_BETA, lam);
    case 5:
        return gr_schwarzschild_redshift_bridged(DEFAULT_R_GR, DEFAULT_MASS, C_LIGHT, lam);
    case 6:
        return thermo_clausius_entropy_bridged(DEFAULT_DQ, DEFAULT_TEMP, lam, T_REF);
    case 7:
        return quantum_min_momentum_bridged(DEFAULT_DX, HBAR, lam, LENGTH_REF);
    case 8:
        return em_coulomb_field_bridged(DEFAULT_CHARGE, DEFAULT_R_EM, K_COULOMB, lam, R_REF);
    default:
        return c_bias_value();
    }
}

static const char *bridge_id(int index)
{
    switch (index) {
    case 0:
        return "sr_lorentz_gamma";
    case 1:
        return "sr_energy_momentum";
    case 2:
        return "sr_proper_time";
    case 3:
        return "sr_velocity_addition";
    case 4:
        return "sr_doppler";
    case 5:
        return "gr_schwarzschild_horizon";
    case 6:
        return "thermo_entropy_dissipation";
    case 7:
        return "quantum_heisenberg";
    case 8:
        return "em_maxwell_lorentz";
    default:
        return "c_bias";
    }
}

static void print_verify_json(double lam)
{
    int i;
    printf("{\n");
    printf("  \"kernel\": \"sakagami_kernel\",\n");
    printf("  \"language\": \"C99\",\n");
    printf("  \"laboratory_version\": \"4.105\",\n");
    printf("  \"epistemic_label\": \"仮説\",\n");
    printf("  \"observation_label\": \"観測\",\n");
    printf("  \"audit_scope\": \"NUMERICAL_PRECISION_AUDIT\",\n");
    printf("  \"benchmark_scope\": \"LOCAL_BENCHMARK_ONLY\",\n");
    printf("  \"physical_validity\": \"NOT_VERIFIED\",\n");
    printf("  \"physical_validity_established\": false,\n");
    printf("  \"independent_replication\": false,\n");
    printf("  \"peer_reviewed\": false,\n");
    printf("  \"c_bias_formula\": \"1/(6*sqrt(3))\",\n");
    printf("  \"c_bias_origin\": \"normalization so that eq8 = 1; geometric origin unconfirmed\",\n");
    printf("  \"history_value\": 0.81649658,\n");
    printf("  \"history_status\": \"RESOLVED_INPUT_ERROR\",\n");
    printf("  \"lambda_coupling\": %.17g,\n", lam);
    printf("  \"c_bias\": %.17g,\n", c_bias_value());
    printf("  \"kappa\": %.17g,\n", kappa_value());
    printf("  \"sqrt3\": %.17g,\n", sqrt(3.0));
    printf("  \"bridges\": {\n");
    for (i = 0; i < 9; i++) {
        printf("    \"%s\": %.17g%s\n", bridge_id(i), eval_bridge(i, lam), (i == 8) ? "" : ",");
    }
    printf("  },\n");
    printf("  \"note\": \"IEEE-754 binary64 evaluations of written formulas. Numerical parity is not a physical-validity claim.\"\n");
    printf("}\n");
}

static int parse_positive_long(const char *text, long *out)
{
    char *end = NULL;
    long value;
    if (text == NULL || out == NULL) {
        return 0;
    }
    value = strtol(text, &end, 10);
    if (end == text || *end != '\0' || value <= 0) {
        return 0;
    }
    *out = value;
    return 1;
}

static void print_bench_json(long n)
{
    long i;
    int k;
    double checksum = 0.0;
    double lam = DEFAULT_LAMBDA;
    clock_t start;
    clock_t finish;
    double wall;
    double evals;
    double throughput;

    start = clock();
    for (i = 0; i < n; i++) {
        checksum += c_bias_value();
        for (k = 0; k < 9; k++) {
            checksum += eval_bridge(k, lam);
        }
    }
    finish = clock();
    wall = (double)(finish - start) / (double)CLOCKS_PER_SEC;
    if (wall <= 0.0) {
        wall = 1.0 / (double)CLOCKS_PER_SEC;
    }
    evals = (double)n * 10.0;
    throughput = evals / wall;

    printf("{\n");
    printf("  \"kernel\": \"sakagami_kernel\",\n");
    printf("  \"language\": \"C99\",\n");
    printf("  \"laboratory_version\": \"4.105\",\n");
    printf("  \"benchmark_scope\": \"LOCAL_BENCHMARK_ONLY\",\n");
    printf("  \"physical_validity\": \"NOT_VERIFIED\",\n");
    printf("  \"n\": %ld,\n", n);
    printf("  \"evals\": %.0f,\n", evals);
    printf("  \"wall_time_sec\": %.9g,\n", wall);
    printf("  \"evals_per_sec\": %.9g,\n", throughput);
    printf("  \"checksum\": %.17g,\n", checksum);
    printf("  \"clocks_per_sec\": %ld\n", (long)CLOCKS_PER_SEC);
    printf("}\n");
}

static int parse_nonnegative_double(const char *text, double *out)
{
    char *end = NULL;
    double value;
    if (text == NULL || out == NULL) {
        return 0;
    }
    value = strtod(text, &end);
    if (end == text || *end != '\0' || !isfinite(value) || value < 0.0) {
        return 0;
    }
    *out = value;
    return 1;
}

static void print_usage(const char *argv0)
{
    fprintf(stderr, "Usage: %s --verify [--lambda <value>] | --bench <N>\n", argv0);
}

int main(int argc, char **argv)
{
    long n = 0;
    double lam = DEFAULT_LAMBDA;
    if (argc < 2) {
        print_usage(argv[0]);
        return 1;
    }
    if (str_eq(argv[1], "--verify")) {
        if (argc == 2) {
            print_verify_json(lam);
            return 0;
        }
        if (argc == 4 && str_eq(argv[2], "--lambda") && parse_nonnegative_double(argv[3], &lam)) {
            print_verify_json(lam);
            return 0;
        }
        print_usage(argv[0]);
        return 1;
    }
    if (str_eq(argv[1], "--bench")) {
        if (argc < 3 || !parse_positive_long(argv[2], &n)) {
            print_usage(argv[0]);
            return 1;
        }
        print_bench_json(n);
        return 0;
    }
    print_usage(argv[0]);
    return 1;
}
