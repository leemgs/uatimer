/*
 * waveform_decisions.c - dump the per-interval threshold decision of every
 * compared policy so that the decisions can be replayed over a MEASURED
 * current waveform (tools/waveform_replay.py).
 *
 * The policy set and the decision rules are the ones of src/simulate.c; this
 * tool only emits the decision sequence instead of the Eq. (7) energy, so the
 * waveform replay uses exactly the same thresholds as the simulator rows.
 *
 * Output (CSV, one row per condition and interval):
 *   condition,idx,d_ms,kind,param_ms
 *   kind = N  no suspension in this interval (stay awake)
 *          T  wait param_ms awake, then suspend until the next event if d>param
 *          R  re-arming predictive sleep in chunks of param_ms from the start
 *             of the idle interval (LR re-arming baseline)
 *
 * Usage: waveform_decisions <trace> <config>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "uatimer.h"
#include "lr_baseline.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MAX_EVENTS (1 << 20)

typedef struct {
    double lambda, alpha;
    ua_ms_t t_hat0, t_be, t_max;
    ua_ms_t t_min[UA_MODE_COUNT];
    bool inhibit[UA_MODE_COUNT];
    double p_idle_mw, p_sleep_mw, e_tr_mj, tau_tr_ms;
    double fixed_ms;
    int amort_k;
    double amort_tol;
} cfg_t;

static int read_cfg(const char *path, cfg_t *c)
{
    FILE *f = fopen(path, "r");
    if (!f) return -1;
    char k[64], val[64], line[256];
    while (fgets(line, sizeof line, f)) {
        if (sscanf(line, "%63s %63s", k, val) != 2 || k[0] == '#') continue;
        char *end = NULL;
        double v = strtod(val, &end);
        if (end == val) continue;
        if      (!strcmp(k, "lambda"))           c->lambda = v;
        else if (!strcmp(k, "alpha"))            c->alpha = v;
        else if (!strcmp(k, "t_hat0"))           c->t_hat0 = (ua_ms_t)v;
        else if (!strcmp(k, "t_be"))             c->t_be = (ua_ms_t)v;
        else if (!strcmp(k, "t_max"))            c->t_max = (ua_ms_t)v;
        else if (!strcmp(k, "p_idle_mw"))        c->p_idle_mw = v;
        else if (!strcmp(k, "p_sleep_mw"))       c->p_sleep_mw = v;
        else if (!strcmp(k, "e_tr_mj"))          c->e_tr_mj = v;
        else if (!strcmp(k, "tau_tr_ms"))        c->tau_tr_ms = v;
        else if (!strcmp(k, "t_min_energy"))     c->t_min[UA_MODE_ENERGY] = (ua_ms_t)v;
        else if (!strcmp(k, "t_min_balanced"))   c->t_min[UA_MODE_BALANCED] = (ua_ms_t)v;
        else if (!strcmp(k, "t_min_latency"))    c->t_min[UA_MODE_LATENCY] = (ua_ms_t)v;
        else if (!strcmp(k, "t_min_duty"))       c->t_min[UA_MODE_DUTY] = (ua_ms_t)v;
        else if (!strcmp(k, "inhibit_latency"))  c->inhibit[UA_MODE_LATENCY] = v != 0;
        else if (!strcmp(k, "inhibit_duty"))     c->inhibit[UA_MODE_DUTY] = v != 0;
        else if (!strcmp(k, "fixed_ms"))         c->fixed_ms = v;
        else if (!strcmp(k, "amort_k"))          c->amort_k = (int)v;
        else if (!strcmp(k, "amort_tol"))        c->amort_tol = v;
    }
    fclose(f);
    return 0;
}

static void cfg_to_ua(const cfg_t *c, ua_config_t *cfg)
{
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

static ua_ms_t g_sleep_left;
static ua_ms_t sim_suspend(void *ctx)
{
    (void)ctx;
    return g_sleep_left;
}

static void emit_dec(const char *cond, int idx, double d, char kind, double param)
{
    printf("%s,%d,%.6f,%c,%.6f\n", cond, idx, d, kind, param);
}

/* run the real core exactly as simulate.c run_uatimer does, emitting decisions */
static void emit_uatimer(const char *cond, const cfg_t *c_unused, const ua_config_t *cfg,
                         const ua_ms_t *idle, const int *mode, int n, bool use_inhibit)
{
    (void)c_unused;
    ua_ms_t clock = 0;
    ua_platform_t plat = { sim_suspend, NULL, NULL, NULL };
    ua_timer_t t;
    ua_init(&t, cfg, 0);
    for (int i = 0; i < n; i++) {
        if (mode[i] >= 0) ua_set_mode(&t, &plat, (ua_mode_t)mode[i]);
        double d = (double)idle[i];
        bool inhibit = use_inhibit && cfg->modes[t.mode].inhibit;
        if (inhibit) {
            emit_dec(cond, i, d, 'N', 0.0);
        } else {
            double thr = (double)ua_effective_threshold(&t);
            g_sleep_left = (ua_ms_t)(d > thr ? d - thr : 0);
            ua_on_expiry(&t, &plat, clock + (ua_ms_t)thr, false);
            emit_dec(cond, i, d, 'T', thr);
        }
        clock += idle[i];
        ua_on_event(&t, &plat, clock);
    }
}

typedef struct { double saving, d; } iv_t;
static int cmp_desc(const void *a, const void *b)
{
    double x = ((const iv_t *)a)->saving, y = ((const iv_t *)b)->saving;
    return (x < y) - (x > y);
}

int main(int argc, char **argv)
{
    static ua_ms_t idle[MAX_EVENTS];
    static int mode[MAX_EVENTS], mode_ec[MAX_EVENTS];
    int n = 0;
    cfg_t c;
    ua_config_t ua_cfg;
    char line[256];

    if (argc < 3) {
        fprintf(stderr, "usage: %s <trace> <config>\n", argv[0]);
        return 2;
    }
    memset(&c, 0, sizeof c);
    c.lambda = 0.5; c.alpha = 0.5; c.t_hat0 = 1000; c.t_be = 50; c.t_max = 30000;
    c.t_min[UA_MODE_ENERGY] = 50; c.t_min[UA_MODE_BALANCED] = 50;
    c.t_min[UA_MODE_LATENCY] = 100; c.t_min[UA_MODE_DUTY] = 50;
    c.inhibit[UA_MODE_LATENCY] = true;
    c.p_idle_mw = 40.0; c.p_sleep_mw = 4.0; c.e_tr_mj = 8.0; c.tau_tr_ms = 120.0;
    c.fixed_ms = 3000.0; c.amort_k = 3; c.amort_tol = 0.1;
    if (read_cfg(argv[2], &c) != 0) { perror("open config"); return 1; }
    FILE *f = fopen(argv[1], "r");
    if (!f) { perror("open trace"); return 1; }
    while (fgets(line, sizeof line, f) && n < MAX_EVENTS) {
        long long v; int m = -1, got;
        if (line[0] == '#' || line[0] == '\n') continue;
        got = sscanf(line, "%lld %d", &v, &m);
        if (got < 1) continue;
        idle[n] = (ua_ms_t)v;
        mode[n] = (got >= 2) ? m : -1;
        n++;
    }
    fclose(f);
    for (int i = 0; i < n; i++)
        mode_ec[i] = (mode[i] == UA_MODE_DUTY) ? UA_MODE_ENERGY : mode[i];

    cfg_to_ua(&c, &ua_cfg);
    for (int m = 0; m < UA_MODE_COUNT; m++)
        if (ua_cfg.modes[m].t_min < ua_cfg.t_be) ua_cfg.modes[m].t_min = ua_cfg.t_be;

    printf("condition,idx,d_ms,kind,param_ms\n");
    for (int i = 0; i < n; i++) emit_dec("baseline", i, (double)idle[i], 'N', 0.0);
    for (int i = 0; i < n; i++) emit_dec("fixed", i, (double)idle[i], 'T', c.fixed_ms);
    for (int i = 0; i < n; i++) emit_dec("fixed_tbe", i, (double)idle[i], 'T', (double)c.t_be);

    /* LR predictor: fit once on the trace, then per-interval predict/observe */
    static double dv[MAX_EVENTS];
    lr_predictor_t lr;
    lr_init(&lr, NULL);
    for (int i = 0; i < n; i++) dv[i] = (double)idle[i];
    lr_fit(&lr, dv, n);
    lr_predictor_t lr2;
    lr_init(&lr2, NULL);
    lr_fit(&lr2, dv, n);
    /* lr (re-arm) and lr_floor use the same predictor sequence */
    for (int i = 0; i < n; i++) {
        double gap = (double)idle[i];
        double pred = lr_predict(&lr);
        double thr = pred;
        if (thr < (double)c.t_be) thr = (double)c.t_be;
        if (thr > (double)c.t_max) thr = (double)c.t_max;
        emit_dec("lr_floor", i, gap, 'T', thr);
        if (pred >= (double)c.t_be) emit_dec("lr", i, gap, 'R', pred);
        else emit_dec("lr", i, gap, 'N', 0.0);
        lr_observe(&lr, gap);
    }

    /* adaptive spin-down */
    {
        double thr = (double)c.t_be, tmax = (double)c.t_max;
        for (int i = 0; i < n; i++) {
            double d = (double)idle[i];
            emit_dec("spin", i, d, 'T', thr);
            if (d <= thr) {
                thr *= 0.9;
                if (thr < (double)c.t_be) thr = (double)c.t_be;
            } else {
                thr *= 1.1;
                if (thr > tmax) thr = tmax;
            }
        }
    }

    /* sliding-window estimator (W=16, 48 thresholds) */
    {
        double grid[48];
        int m = 0;
        double t = (double)c.t_be;
        if (t < 1.0) t = 1.0;
        while (m < 47 && t < (double)c.t_max) { grid[m++] = t; t *= 1.25; }
        grid[m++] = (double)c.t_max;
        double win[16];
        int have = 0;
        for (int i = 0; i < n; i++) {
            double d = (double)idle[i];
            double best = grid[0], best_e = 1e300;
            if (have > 0) {
                for (int k = 0; k < m; k++) {
                    double tot = 0.0;
                    for (int j = 0; j < have; j++) {
                        double dd = win[j], th = grid[k];
                        double e = (dd <= th) ? c.p_idle_mw * dd / 1000.0
                                 : c.p_idle_mw * th / 1000.0 + c.e_tr_mj
                                   + c.p_sleep_mw * (dd - th) / 1000.0;
                        tot += e;
                    }
                    if (tot < best_e - 1e-12) { best_e = tot; best = grid[k]; }
                }
            }
            emit_dec("sliding", i, d, 'T', best);
            if (have < 16) win[have++] = d;
            else { for (int j = 1; j < 16; j++) win[j - 1] = win[j]; win[15] = d; }
        }
    }

    emit_uatimer("uatimer", &c, &ua_cfg, idle, mode, n, true);

    /* A0 EWMA-only ladder (same config ladder as simulate.c) */
    {
        ua_config_t a2 = ua_cfg, a0, a1;
        for (int mm = 0; mm < UA_MODE_COUNT; mm++) a2.modes[mm].inhibit = false;
        a1 = a2; a1.alpha = 0.0;
        for (int mm = 0; mm < UA_MODE_COUNT; mm++) a1.modes[mm].t_min = a1.t_be;
        a0 = a1; a0.t_be = 1;
        for (int mm = 0; mm < UA_MODE_COUNT; mm++) a0.modes[mm].t_min = 1;
        emit_uatimer("A0_ewma", &c, &a0, idle, mode_ec, n, false);
    }

    /* clairvoyant oracle: suspend at once whenever d > d_star */
    {
        double d_star = (c.p_idle_mw > c.p_sleep_mw)
                      ? 1000.0 * c.e_tr_mj / (c.p_idle_mw - c.p_sleep_mw) : 1e18;
        for (int i = 0; i < n; i++) {
            double d = (double)idle[i];
            emit_dec("oracle", i, d, d > d_star ? 'T' : 'N', 0.0);
        }
        /* oracle_dm: k = number of suspensions UATimer makes; k largest savings */
        static iv_t iv[MAX_EVENTS];
        for (int i = 0; i < n; i++) {
            double d = (double)idle[i];
            iv[i].d = d;
            iv[i].saving = (c.p_idle_mw - c.p_sleep_mw) * d / 1000.0 - c.e_tr_mj;
        }
        qsort(iv, (size_t)n, sizeof(iv[0]), cmp_desc);
        double kth = (n > 0) ? iv[n - 1].saving : 0.0;
        /* number of uatimer suspensions: recompute via core counter */
        ua_timer_t t; ua_config_t cc = ua_cfg;
        ua_platform_t plat = { sim_suspend, NULL, NULL, NULL };
        ua_init(&t, &cc, 0);
        ua_ms_t clock = 0;
        for (int i = 0; i < n; i++) {
            if (mode[i] >= 0) ua_set_mode(&t, &plat, (ua_mode_t)mode[i]);
            double d = (double)idle[i];
            if (!(cc.modes[t.mode].inhibit)) {
                double thr = (double)ua_effective_threshold(&t);
                g_sleep_left = (ua_ms_t)(d > thr ? d - thr : 0);
                ua_on_expiry(&t, &plat, clock + (ua_ms_t)thr, false);
            }
            clock += idle[i];
            ua_on_event(&t, &plat, clock);
        }
        uint64_t k = t.n_suspends;
        /* mark the k largest-saving intervals: re-run threshold on sorted copy */
        (void)kth;
        static double cut;
        if ((int)k >= n) cut = -1e300;
        else cut = iv[(size_t)k - 1].saving;
        /* emit: interval is chosen if its saving >= cut (ties may add one) */
        for (int i = 0; i < n; i++) {
            double d = (double)idle[i];
            double saving = (c.p_idle_mw - c.p_sleep_mw) * d / 1000.0 - c.e_tr_mj;
            int chosen = (k >= (uint64_t)n) ? (saving > 0.0) : (saving >= cut && saving > 0.0);
            emit_dec("oracle_dm", i, d, chosen ? 'T' : 'N', 0.0);
        }
    }
    return 0;
}
