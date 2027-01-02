/*
 * uatimer_fixed_ref.c - bit-exact C twin of the fixed-point RTL core
 * (rtl/uatimer_core.v) and comparison against the double-precision C core.
 *
 * Modes
 *   uatimer_fixed_ref --twin <stimulus> <output>
 *       Apply the command stream (R reset, M <mode> set-mode, E <now_ms>
 *       event) and print the architectural outputs after every M/E command in
 *       the exact format the Verilog testbench (rtl/tb_uatimer_core.v) prints,
 *       so the two output files can be compared bit for bit.
 *   uatimer_fixed_ref --eval <trace> <config>
 *       Run the unmodified double-precision core and the fixed-point twin on
 *       the same trace/config and report threshold agreement and Eq. (12)
 *       energy difference as JSON.
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#include "uatimer.h"
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MAX_EVENTS (1 << 20)

typedef struct {
    uint32_t lambda_q;
    uint32_t t_hat0_ms, t_be_ms, t_max_ms;
    uint32_t t_min[4];
    uint32_t rho_q[4];
    uint32_t amort_k, tol_q;
    uint32_t inhibit_latency;
} fx_cfg_t;

typedef struct {
    uint32_t hat_q;      /* Q20.12 ms */
    uint32_t t_last;
    uint32_t t_ref;
    uint8_t  n_stable;
    uint8_t  mode;
    uint32_t t_eff_ms;
    uint32_t deadline_ms;
    uint8_t  armed;
} fx_t;

static fx_cfg_t fx_default(void)
{
    fx_cfg_t c;
    c.lambda_q = 32768; c.t_hat0_ms = 1000; c.t_be_ms = 226; c.t_max_ms = 30000;
    c.t_min[0] = 50; c.t_min[1] = 50; c.t_min[2] = 100; c.t_min[3] = 226;
    c.rho_q[0] = 45875; c.rho_q[1] = 65536; c.rho_q[2] = 85197; c.rho_q[3] = 0;
    c.amort_k = 3; c.tol_q = 6554; c.inhibit_latency = 1;
    return c;
}

static void fx_reset(fx_t *t, const fx_cfg_t *c)
{
    t->hat_q = c->t_hat0_ms << 12;
    t->t_last = 0;
    t->t_ref = 0;
    t->n_stable = 0;
    t->mode = 1;
    t->t_eff_ms = 0;
    t->deadline_ms = 0;
    t->armed = 0;
}

static uint32_t fx_hard_floor(const fx_cfg_t *c, uint8_t m)
{
    uint32_t f = c->t_min[m];
    return f > c->t_be_ms ? f : c->t_be_ms;
}

static void fx_threshold(fx_t *t, const fx_cfg_t *c)
{
    uint32_t floor = fx_hard_floor(c, t->mode);
    if (t->mode == 3 && c->amort_k != 0 && t->n_stable >= c->amort_k) {
        uint64_t p = (uint64_t)t->t_ref * (65536u - c->tol_q);
        if (p >= ((uint64_t)c->t_be_ms << 16)) floor = 0;
    }
    uint64_t prod = (uint64_t)c->rho_q[t->mode] * (uint64_t)t->hat_q;
    uint64_t sq12 = (prod + 32768u) >> 16;
    uint64_t sint = (sq12 + 2048u) >> 12;
    uint32_t scaled = (sint >= c->t_max_ms) ? c->t_max_ms : (uint32_t)sint;
    if (floor > c->t_max_ms) floor = c->t_max_ms;
    uint32_t te = scaled < floor ? floor : scaled;
    if (te > c->t_max_ms) te = c->t_max_ms;
    t->t_eff_ms = te;
    uint64_t dl = (uint64_t)t->t_last + te;
    t->deadline_ms = dl > 0xFFFFFFFFull ? 0xFFFFFFFFu : (uint32_t)dl;
    t->armed = !(t->mode == 2 && c->inhibit_latency != 0);
}

static void fx_set_mode(fx_t *t, const fx_cfg_t *c, uint32_t m)
{
    if (m >= 4) return;
    t->mode = (uint8_t)m;
    fx_threshold(t, c);
}

static void fx_event(fx_t *t, const fx_cfg_t *c, uint32_t now)
{
    uint32_t idle = (now > t->t_last) ? (now - t->t_last) : 0u;
    uint32_t dev = idle > t->t_ref ? idle - t->t_ref : t->t_ref - idle;
    int match = (t->t_ref > 0) && ((uint64_t)dev << 16) <= (uint64_t)c->tol_q * t->t_ref;
    if (match) {
        if (t->n_stable != 0xFF) t->n_stable++;
    } else {
        t->n_stable = 0;
    }
    t->t_ref = idle;
    t->t_last = now;
    uint32_t idle_q = (idle >= 0x00100000u) ? 0xFFFFFFFFu : (idle << 12);
    uint64_t t1 = (uint64_t)c->lambda_q * t->hat_q;
    uint64_t t2 = (uint64_t)(65536u - c->lambda_q) * idle_q;
    uint64_t s = (t1 + t2 + 32768u) >> 16;
    t->hat_q = s > 0xFFFFFFFFull ? 0xFFFFFFFFu : (uint32_t)s;
    fx_threshold(t, c);
}

/* ---------------- twin mode ---------------- */
static int twin_mode(const char *stim_path, const char *out_path)
{
    FILE *fi = fopen(stim_path, "r");
    FILE *fo = fopen(out_path, "w");
    if (!fi || !fo) return 1;
    fx_cfg_t c = fx_default();
    fx_t t;
    fx_reset(&t, &c);
    char line[256];
    while (fgets(line, sizeof line, fi)) {
        if (line[0] == 'R' || line[0] == '#') {
            if (line[0] == 'R') fx_reset(&t, &c);
            continue;
        }
        if (line[0] == 'M') {
            unsigned m;
            if (sscanf(line + 1, "%u", &m) != 1) continue;
            fx_set_mode(&t, &c, m);
            fprintf(fo, "M %u %u %u %u %u %u\n", t.t_eff_ms, t.deadline_ms,
                    (unsigned)t.armed, (unsigned)t.mode, t.hat_q, (unsigned)t.n_stable);
        } else if (line[0] == 'E') {
            unsigned long long now;
            if (sscanf(line + 1, "%llu", &now) != 1) continue;
            fx_event(&t, &c, (uint32_t)now);
            fprintf(fo, "E %u %u %u %u %u %u\n", t.t_eff_ms, t.deadline_ms,
                    (unsigned)t.armed, (unsigned)t.mode, t.hat_q, (unsigned)t.n_stable);
        }
    }
    fclose(fi);
    fclose(fo);
    return 0;
}

/* ---------------- eval mode: fixed vs double core on a trace ---------------- */
typedef struct {
    double lambda, alpha;
    ua_ms_t t_hat0, t_be, t_max;
    ua_ms_t t_min[UA_MODE_COUNT];
    bool inhibit[UA_MODE_COUNT];
    double p_idle_mw, p_sleep_mw, e_tr_mj, tau_tr_ms;
    int trace_mode, amort_k;
    double amort_tol;
} simcad_t;

static int read_sim_cfg(const char *path, simcad_t *c)
{
    FILE *f = fopen(path, "r");
    if (!f) return -1;
    char k[64], val[64], line[256];
    while (fgets(line, sizeof line, f)) {
        if (sscanf(line, "%63s %63s", k, val) != 2 || k[0] == '#') continue;
        char *end = NULL;
        double v = strtod(val, &end);
        if (end == val) continue;
        if      (!strcmp(k, "lambda"))         c->lambda = v;
        else if (!strcmp(k, "alpha"))          c->alpha = v;
        else if (!strcmp(k, "t_hat0"))         c->t_hat0 = (ua_ms_t)v;
        else if (!strcmp(k, "t_be"))           c->t_be = (ua_ms_t)v;
        else if (!strcmp(k, "t_max"))          c->t_max = (ua_ms_t)v;
        else if (!strcmp(k, "t_min_energy"))   c->t_min[UA_MODE_ENERGY] = (ua_ms_t)v;
        else if (!strcmp(k, "t_min_balanced")) c->t_min[UA_MODE_BALANCED] = (ua_ms_t)v;
        else if (!strcmp(k, "t_min_latency"))  c->t_min[UA_MODE_LATENCY] = (ua_ms_t)v;
        else if (!strcmp(k, "t_min_duty"))     c->t_min[UA_MODE_DUTY] = (ua_ms_t)v;
        else if (!strcmp(k, "inhibit_latency")) c->inhibit[UA_MODE_LATENCY] = v != 0;
        else if (!strcmp(k, "inhibit_duty"))   c->inhibit[UA_MODE_DUTY] = v != 0;
        else if (!strcmp(k, "p_idle_mw"))      c->p_idle_mw = v;
        else if (!strcmp(k, "p_sleep_mw"))     c->p_sleep_mw = v;
        else if (!strcmp(k, "e_tr_mj"))        c->e_tr_mj = v;
        else if (!strcmp(k, "tau_tr_ms"))      c->tau_tr_ms = v;
        else if (!strcmp(k, "trace_mode"))     c->trace_mode = (int)v;
        else if (!strcmp(k, "amort_k"))        c->amort_k = (int)v;
        else if (!strcmp(k, "amort_tol"))      c->amort_tol = v;
    }
    fclose(f);
    return 0;
}

static void cfg_to_ua(const simcad_t *c, ua_config_t *cfg)
{
    memset(cfg, 0, sizeof *cfg);
    cfg->lambda = c->lambda;
    cfg->alpha = c->alpha;
    cfg->t_hat0 = c->t_hat0;
    cfg->t_be = c->t_be;
    cfg->t_max = c->t_max;
    cfg->amort_k = (uint8_t)c->amort_k;
    cfg->amort_tol = c->amort_tol;
    static const double w_e[UA_MODE_COUNT] = {0.8, 0.5, 0.2, 1.0};
    static const double w_d[UA_MODE_COUNT] = {0.2, 0.5, 0.8, 0.0};
    for (int m = 0; m < UA_MODE_COUNT; m++) {
        cfg->modes[m].w_e = w_e[m];
        cfg->modes[m].w_d = w_d[m];
        cfg->modes[m].t_min = c->t_min[m];
        cfg->modes[m].inhibit = c->inhibit[m];
        cfg->modes[m].immediate = (m == UA_MODE_DUTY);
    }
}

static double energy_mj(const simcad_t *c, double d, double thr)
{
    if (d <= thr) return c->p_idle_mw * d / 1000.0;
    return c->p_idle_mw * thr / 1000.0 + c->e_tr_mj + c->p_sleep_mw * (d - thr) / 1000.0;
}

static int eval_mode(const char *trace, const char *cfg_path)
{
    static ua_ms_t idle[MAX_EVENTS];
    static int mode[MAX_EVENTS];
    int n = 0;
    char line[256];
    simcad_t sc;
    memset(&sc, 0, sizeof sc);
    sc.lambda = 0.5; sc.alpha = 0.5; sc.t_hat0 = 1000; sc.t_be = 50; sc.t_max = 30000;
    sc.t_min[0] = 50; sc.t_min[1] = 50; sc.t_min[2] = 100; sc.t_min[3] = 50;
    sc.inhibit[UA_MODE_LATENCY] = true;
    sc.trace_mode = 1; sc.amort_k = 3; sc.amort_tol = 0.1;
    if (read_sim_cfg(cfg_path, &sc) != 0) { perror("cfg"); return 1; }
    FILE *f = fopen(trace, "r");
    if (!f) { perror("trace"); return 1; }
    while (fgets(line, sizeof line, f) && n < MAX_EVENTS) {
        long long v; int m = -1, got;
        if (line[0] == '#' || line[0] == '\n') continue;
        got = sscanf(line, "%lld %d", &v, &m);
        if (got < 1) continue;
        idle[n] = (ua_ms_t)v;
        mode[n] = (got >= 2) ? m : sc.trace_mode;
        n++;
    }
    fclose(f);

    ua_config_t ua;
    cfg_to_ua(&sc, &ua);
    for (int m = 0; m < UA_MODE_COUNT; m++)
        if (ua.modes[m].t_min < ua.t_be) ua.modes[m].t_min = ua.t_be;

    fx_cfg_t fc = fx_default();
    fc.lambda_q = (uint32_t)llround(sc.lambda * 65536.0);
    fc.t_hat0_ms = (uint32_t)sc.t_hat0;
    fc.t_be_ms = (uint32_t)sc.t_be;
    fc.t_max_ms = (uint32_t)sc.t_max;
    for (int m = 0; m < 4; m++) fc.t_min[m] = (uint32_t)sc.t_min[m];
    fc.rho_q[0] = (uint32_t)llround((1.0 + sc.alpha * (-0.6)) * 65536.0);
    fc.rho_q[1] = (uint32_t)llround((1.0 + sc.alpha * (0.0)) * 65536.0);
    fc.rho_q[2] = (uint32_t)llround((1.0 + sc.alpha * (0.6)) * 65536.0);
    fc.rho_q[3] = 0;
    fc.amort_k = (uint32_t)sc.amort_k;
    fc.tol_q = (uint32_t)llround(sc.amort_tol * 65536.0);
    fc.inhibit_latency = sc.inhibit[UA_MODE_LATENCY] ? 1 : 0;

    ua_timer_t t;
    ua_platform_t plat = { NULL, NULL, NULL, NULL };
    ua_init(&t, &ua, 0);
    fx_t ft;
    fx_reset(&ft, &fc);

    double e_double = 0.0, e_fixed = 0.0;
    double max_abs = 0.0;
    double sum_abs = 0.0;
    long exact = 0;
    ua_ms_t clock = 0;
    for (int i = 0; i < n; i++) {
        double d = (double)idle[i];
        if (mode[i] >= 0) {
            ua_set_mode(&t, &plat, (ua_mode_t)mode[i]);
            fx_set_mode(&ft, &fc, (uint32_t)mode[i]);
        }
        ua_ms_t td = ua_effective_threshold(&t);
        ua_ms_t tf = (ua_ms_t)ft.t_eff_ms;
        if (td == tf) exact++;
        double diff = fabs((double)td - (double)tf);
        if (diff > max_abs) max_abs = diff;
        sum_abs += diff;
        e_double += energy_mj(&sc, d, (double)td);
        e_fixed  += energy_mj(&sc, d, (double)tf);
        clock += idle[i];
        ua_on_event(&t, &plat, clock);
        fx_event(&ft, &fc, (uint32_t)clock);
    }
    printf("{\"trace\": \"%s\", \"config\": \"%s\", \"events\": %d, "
           "\"exact_match\": %ld, \"exact_match_pct\": %.4f, \"max_abs_diff_ms\": %.6f, "
           "\"mean_abs_diff_ms\": %.6f, \"energy_double_mj\": %.6f, \"energy_fixed_mj\": %.6f, "
           "\"energy_diff_pct\": %.6f}\n",
           trace, cfg_path, n, exact, 100.0 * exact / n, max_abs, sum_abs / n,
           e_double, e_fixed, e_double > 0 ? 100.0 * (e_fixed - e_double) / e_double : 0.0);
    return 0;
}

int main(int argc, char **argv)
{
    if (argc == 4 && !strcmp(argv[1], "--twin")) return twin_mode(argv[2], argv[3]);
    if (argc == 4 && !strcmp(argv[1], "--eval")) return eval_mode(argv[2], argv[3]);
    fprintf(stderr, "usage: %s --twin <stim> <out> | --eval <trace> <cfg>\n", argv[0]);
    return 2;
}
