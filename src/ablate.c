/*
 * ablate.c - Policy-level ablation replay for UATimer (protocol conditions A0-A4).
 *
 * Runs the SAME trace through five variants of the policy core and reports
 * control-logic counts only (suspends, profitable/unprofitable transitions,
 * time asleep). It does NOT model device power: it produces no energy or
 * latency number and must not be cited as one. Its purpose is to (i) show
 * that each variant behaves differently on a trace, and (ii) verify the
 * condition definitions before the hardware campaign.
 *
 * Conditions (see paper/ABLATION_PROTOCOL.md):
 *   A0 ewma      : T_eff = clip(T_hat, 1 ms, T_max); no floor, no modes, no inhibit
 *   A1 +floor    : A0 with the break-even floor T_be
 *   A2 +mode     : A1 plus mode scale rho_m and per-mode floors; inhibit disabled
 *   A3 full      : A2 plus inhibit and the shipped context rule table (sensing -> duty)
 *   A4 fixed_tbe : fixed timeout equal to T_be (static reference)
 *
 * A0--A2 keep the three mean-tracking modes: a duty-cycled label in the trace is
 * mapped back to the energy-conservative mode there, so the ladder measures the
 * same components as before the rho_m = 0 mode existed.
 *
 * Usage: ablate <trace> [config]    -> CSV on stdout
 * Trace/config formats are those of replay.c.
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#include "uatimer.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct { ua_ms_t sleep_ms; } sim_ctx_t;
static ua_ms_t sim_suspend(void *ctx) { return ((sim_ctx_t *)ctx)->sleep_ms; }

typedef struct {
    uint64_t events, suspends, profitable, unprofitable;
    ua_ms_t  total_sleep, total_idle;
} stats_t;

/* acct_tbe is the REAL break-even time used only for scoring transitions,
 * independent of the (possibly zeroed) floor inside the variant config. */
static stats_t run_policy(const ua_config_t *cfg, ua_ms_t acct_tbe,
                          const ua_ms_t *idle, const int *mode, int n)
{
    sim_ctx_t sc = { 0 };
    ua_platform_t plat = { sim_suspend, NULL, NULL, &sc };
    ua_timer_t t;
    stats_t s;
    ua_ms_t clock = 0;

    memset(&s, 0, sizeof(s));
    ua_init(&t, cfg, 0);
    for (int i = 0; i < n; i++) {
        if (mode[i] >= 0) ua_set_mode(&t, &plat, (ua_mode_t)mode[i]);
        ua_ms_t d = idle[i], t_eff = ua_effective_threshold(&t);
        s.total_idle += d;
        if (!cfg->modes[t.mode].inhibit && d > t_eff) {
            sc.sleep_ms = d - t_eff;
            if (ua_on_expiry(&t, &plat, clock + t_eff, false)) {
                s.suspends++;
                if (sc.sleep_ms >= acct_tbe) s.profitable++; else s.unprofitable++;
                s.total_sleep += sc.sleep_ms;
            }
        }
        clock += d;
        ua_on_event(&t, &plat, clock);
        s.events++;
    }
    return s;
}

static stats_t run_fixed(ua_ms_t timeout, ua_ms_t acct_tbe, const ua_ms_t *idle, int n)
{
    stats_t s;
    memset(&s, 0, sizeof(s));
    for (int i = 0; i < n; i++) {
        ua_ms_t d = idle[i];
        s.total_idle += d;
        if (d > timeout) {
            ua_ms_t slept = d - timeout;
            s.suspends++;
            if (slept >= acct_tbe) s.profitable++; else s.unprofitable++;
            s.total_sleep += slept;
        }
        s.events++;
    }
    return s;
}

static void emit(const char *trace, const char *cond, const stats_t *s)
{
    printf("%s,%s,%llu,%llu,%llu,%llu,%lld,%lld\n", trace, cond,
           (unsigned long long)s->events, (unsigned long long)s->suspends,
           (unsigned long long)s->profitable, (unsigned long long)s->unprofitable,
           (long long)s->total_sleep, (long long)s->total_idle);
}

int main(int argc, char **argv)
{
    static ua_ms_t idle[1 << 20];
    static int mode[1 << 20];
    static int mode_ec[1 << 20];
    int n = 0;
    char line[256];
    FILE *f;
    ua_config_t full, a0, a1, a2;

    if (argc < 2) { fprintf(stderr, "usage: %s <trace> [config]\n", argv[0]); return 2; }
    if (!(f = fopen(argv[1], "r"))) { perror("open trace"); return 1; }
    while (fgets(line, sizeof line, f) && n < (1 << 20)) {
        long long v; int m = -1, got;
        if (line[0] == '#' || line[0] == '\n') continue;
        got = sscanf(line, "%lld %d", &v, &m);
        if (got < 1) continue;
        idle[n] = (ua_ms_t)v; mode[n] = (got >= 2) ? m : -1; n++;
    }
    fclose(f);
    if (!n) { fprintf(stderr, "empty trace\n"); return 1; }

    ua_config_default(&full);
    if (argc >= 3) {
        f = fopen(argv[2], "r");
        if (!f) { perror("open config"); return 1; }
        char k[64]; double val;
        while (fgets(line, sizeof line, f)) {
            if (sscanf(line, "%63s %lf", k, &val) != 2 || k[0] == '#') continue;
            if      (!strcmp(k, "lambda")) full.lambda = val;
            else if (!strcmp(k, "alpha"))  full.alpha  = val;
            else if (!strcmp(k, "t_hat0")) full.t_hat0 = (ua_ms_t)val;
            else if (!strcmp(k, "t_be"))   full.t_be   = (ua_ms_t)val;
            else if (!strcmp(k, "t_max"))  full.t_max  = (ua_ms_t)val;
        }
        fclose(f);
    }
    /* Per-mode floors must not sit below T_be (header contract). */
    for (int m = 0; m < UA_MODE_COUNT; m++)
        if (full.modes[m].t_min < full.t_be) full.modes[m].t_min = full.t_be;

    /* A2: modes active, inhibit off. */
    a2 = full;
    for (int m = 0; m < UA_MODE_COUNT; m++) a2.modes[m].inhibit = false;
    /* A1: no mode scaling (alpha=0), floor = T_be for every mode. */
    a1 = a2; a1.alpha = 0.0;
    for (int m = 0; m < UA_MODE_COUNT; m++) a1.modes[m].t_min = a1.t_be;
    /* A0: additionally remove the floor (1 ms minimum only). */
    a0 = a1; a0.t_be = 1;
    for (int m = 0; m < UA_MODE_COUNT; m++) a0.modes[m].t_min = 1;

    printf("trace,condition,events,suspends,profitable,unprofitable,sleep_ms,idle_ms\n");
    for (int i = 0; i < n; i++)
        mode_ec[i] = (mode[i] == UA_MODE_DUTY) ? UA_MODE_ENERGY : mode[i];
    {
        stats_t r;
        r = run_policy(&a0,   full.t_be, idle, mode_ec, n); emit(argv[1], "A0_ewma", &r);
        r = run_policy(&a1,   full.t_be, idle, mode_ec, n); emit(argv[1], "A1_floor", &r);
        r = run_policy(&a2,   full.t_be, idle, mode_ec, n); emit(argv[1], "A2_mode", &r);
        r = run_policy(&full, full.t_be, idle, mode, n);    emit(argv[1], "A3_full", &r);
        r = run_fixed(full.t_be, full.t_be, idle, n);       emit(argv[1], "A4_fixed_tbe", &r);
    }
    return 0;
}
