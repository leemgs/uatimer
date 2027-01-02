/*
 * memory_regret.c - Memory-bounded threshold policies and their regret on one
 * inter-event trace (MODELED, Eq. (7) accounting).
 *
 * Every policy here is a causal rule that stores a bounded amount of mutable
 * state and picks a suspend threshold T in [T_be, T_max].  The quantity of
 * interest is the REGRET against the best threshold a policy could have used
 * on the same interval had it known it in advance (Theorem 2 of the paper):
 *
 *   OPT(d) = min_{T >= 0} e(d, T) = min(P_i d, K + P_s d) / 1000
 *          = P_i d / 1000                             if d <= b
 *            E_tr + P_s d / 1000                      if d >  b
 *   regret(d, T) = e(d, T) - OPT(d) >= 0,
 * (the unconstrained clairvoyant OPT(d) of Eq. (7), matching the oracle used
 * by the paper and the public-trace evaluation; b = 1000 E_tr/(P_i-P_s)).
 *
 * where b = 1000 E_tr / (P_i - P_s) is the break-even idle length of the
 * accounting model (Eq. 7).  The regret is the energy an online policy pays
 * because it does not know the next interval; it is zero exactly when the
 * threshold it used was a per-interval optimum.
 *
 * Policies (mutable state in bytes, excluding the fixed configuration)
 *   floor        0 B   fixed threshold T_be
 *   ewma8/16/32   1/2/4 B  fixed-point exponential average
 *   ewma64       8 B   double-precision exponential average (A1_floor)
 *   histH        2H B  log-spaced histogram, H = 8..256 bins of 16-bit counts
 *   winW         2W B  sliding window of the last W intervals (16-bit ms)
 *   uatimer      80 B  the shipped core (mutable state; src/uatimer.c)
 *   uatimer_sw  112 B  mode-gated hybrid: the shipped core with a W=16
 *                      sliding-window empirical minimiser (32 B) in
 *                      mean-tracking modes (r4 addition)
 *   oracle_opt         sum of OPT(d) (not a policy)
 *   baseline           no suspension (not a policy)
 *
 * Output: CSV rows
 *   policy,mem_bytes,events,suspends,sleep_ms,delay_ms,energy_mj,oracle_mj,
 *   regret_mj,regret_uj_per_event,regret_pct_of_oracle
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
#define GRID_N 48

typedef struct {
    double lambda, alpha;
    ua_ms_t t_be, t_max, t_hat0;
    double p_idle_mw, p_sleep_mw, e_tr_mj, tau_tr_ms;
    ua_ms_t t_min[4];
    int amort_k;
    double amort_tol;
} cfg_t;

static double g_grid[GRID_N];
static int g_grid_n;

typedef struct {
    uint64_t events, suspends;
    double sleep_ms, delay_ms, energy_mj;
} acc_t;

static double e_interval(const cfg_t *c, double d, double T)
{
    if (d <= T)
        return c->p_idle_mw * d / 1000.0;
    return c->p_idle_mw * T / 1000.0 + c->e_tr_mj + c->p_sleep_mw * (d - T) / 1000.0;
}

static double c_star(const cfg_t *c, double d)
{
    /* unconstrained clairvoyant oracle of Eq. (7): suspend at once (T = 0) or
     * stay awake; this is the OPT(d) of the paper's oracle rows. */
    double awake = c->p_idle_mw * d / 1000.0;
    double sleep = c->e_tr_mj + c->p_sleep_mw * d / 1000.0;
    return awake < sleep ? awake : sleep;
}

static double regret_of(const cfg_t *c, double d, double T)
{
    double r = e_interval(c, d, T) - c_star(c, d);
    return r < 0.0 && r > -1e-9 ? 0.0 : r;
}

static void acc_add(acc_t *a, const cfg_t *c, double d, double T)
{
    a->events++;
    if (d <= T) {
        a->energy_mj += c->p_idle_mw * d / 1000.0;
        return;
    }
    a->suspends++;
    a->sleep_ms += d - T;
    a->delay_ms += c->tau_tr_ms;
    a->energy_mj += c->p_idle_mw * T / 1000.0 + c->e_tr_mj + c->p_sleep_mw * (d - T) / 1000.0;
}

static double clipd(double v, double lo, double hi)
{
    if (v < lo) return lo;
    if (v > hi) return hi;
    return v;
}

static void emit(const char *name, double mem, const acc_t *a, double oracle, double regret)
{
    double rpe = a->events ? regret * 1000.0 / (double)a->events : 0.0;   /* uJ */
    double pct = oracle > 0.0 ? 100.0 * regret / oracle : 0.0;
    printf("%s,%.0f,%llu,%llu,%.1f,%.3f,%.4f,%.4f,%.6f,%.4f,%.2f\n", name, mem,
           (unsigned long long)a->events, (unsigned long long)a->suspends,
           a->sleep_ms, a->events ? a->delay_ms / (double)a->events : 0.0,
           a->energy_mj, oracle, regret, rpe, pct);
}

static void build_grid(const cfg_t *c)
{
    double t = (double)c->t_be;
    if (t < 1.0) t = 1.0;
    g_grid_n = 0;
    while (g_grid_n < GRID_N - 1 && t < (double)c->t_max) {
        g_grid[g_grid_n++] = t;
        t *= 1.25;
    }
    g_grid[g_grid_n++] = (double)c->t_max;
}

static ua_ms_t dummy_suspend(void *ctx) { return *(ua_ms_t *)ctx; }

static int read_cfg(const char *path, cfg_t *c)
{
    FILE *f = fopen(path, "r");
    if (!f) return -1;
    char line[256], k[64], val[64];
    while (fgets(line, sizeof line, f)) {
        if (sscanf(line, "%63s %63s", k, val) != 2 || k[0] == '#') continue;
        char *end = NULL;
        double v = strtod(val, &end);
        if (end == val) continue;
        if (!strcmp(k, "lambda")) c->lambda = v;
        else if (!strcmp(k, "alpha")) c->alpha = v;
        else if (!strcmp(k, "t_hat0")) c->t_hat0 = (ua_ms_t)v;
        else if (!strcmp(k, "t_be")) c->t_be = (ua_ms_t)v;
        else if (!strcmp(k, "t_max")) c->t_max = (ua_ms_t)v;
        else if (!strcmp(k, "p_idle_mw")) c->p_idle_mw = v;
        else if (!strcmp(k, "p_sleep_mw")) c->p_sleep_mw = v;
        else if (!strcmp(k, "e_tr_mj")) c->e_tr_mj = v;
        else if (!strcmp(k, "tau_tr_ms")) c->tau_tr_ms = v;
        else if (!strcmp(k, "t_min_energy")) c->t_min[0] = (ua_ms_t)v;
        else if (!strcmp(k, "t_min_balanced")) c->t_min[1] = (ua_ms_t)v;
        else if (!strcmp(k, "t_min_latency")) c->t_min[2] = (ua_ms_t)v;
        else if (!strcmp(k, "t_min_duty")) c->t_min[3] = (ua_ms_t)v;
        else if (!strcmp(k, "amort_k")) c->amort_k = (int)v;
        else if (!strcmp(k, "amort_tol")) c->amort_tol = v;
    }
    fclose(f);
    return 0;
}

int main(int argc, char **argv)
{
    if (argc < 3) {
        fprintf(stderr, "usage: %s <trace> <config>\n", argv[0]);
        return 2;
    }
    cfg_t c;
    memset(&c, 0, sizeof c);
    c.lambda = 0.5; c.alpha = 0.5; c.t_hat0 = 1000; c.t_be = 50; c.t_max = 30000;
    c.p_idle_mw = 40.0; c.p_sleep_mw = 4.0; c.e_tr_mj = 8.0; c.tau_tr_ms = 120.0;
    c.t_min[0] = 50; c.t_min[1] = 50; c.t_min[2] = 100; c.t_min[3] = 50;
    c.amort_k = 3; c.amort_tol = 0.1;
    if (read_cfg(argv[2], &c) != 0) { perror("open config"); return 1; }
    for (int m = 0; m < 4; m++)
        if (c.t_min[m] < c.t_be) c.t_min[m] = c.t_be;
    build_grid(&c);

    static int idle[MAX_EVENTS], mode[MAX_EVENTS];
    int n = 0;
    FILE *f = fopen(argv[1], "r");
    if (!f) { perror("open trace"); return 1; }
    char line[256];
    while (fgets(line, sizeof line, f) && n < MAX_EVENTS) {
        long long v; int m = 1, got;
        if (line[0] == '#' || line[0] == '\n') continue;
        got = sscanf(line, "%lld %d", &v, &m);
        if (got < 1) continue;
        idle[n] = (int)v;
        mode[n] = (got >= 2) ? m : 1;
        n++;
    }
    fclose(f);
    if (!n) { fprintf(stderr, "empty trace\n"); return 1; }

    double oracle = 0.0;
    for (int i = 0; i < n; i++) oracle += c_star(&c, (double)idle[i]);

    printf("policy,mem_bytes,events,suspends,sleep_ms,delay_ms,energy_mj,oracle_mj,"
           "regret_mj,regret_uj_per_event,regret_pct_of_oracle\n");

    {   /* baseline: no suspension; regret is the excess over the oracle */
        acc_t a = {0}; double reg = 0.0;
        for (int i = 0; i < n; i++) {
            a.events++;
            a.energy_mj += c.p_idle_mw * (double)idle[i] / 1000.0;
            reg += c.p_idle_mw * (double)idle[i] / 1000.0 - c_star(&c, (double)idle[i]);
        }
        emit("baseline", 0, &a, oracle, reg);
    }
    printf("oracle_opt,0,%d,0,0,0,%.4f,%.4f,0,0,0\n", n, oracle, oracle);

    {   /* fixed floor */
        acc_t a = {0}; double reg = 0.0;
        for (int i = 0; i < n; i++) {
            reg += regret_of(&c, (double)idle[i], (double)c.t_be);
            acc_add(&a, &c, (double)idle[i], (double)c.t_be);
        }
        emit("floor", 0, &a, oracle, reg);
    }
    /* EWMA: 8/16/32-bit fixed point and 64-bit double */
    for (int bits = 8; bits <= 32; bits *= 2) {
        acc_t a = {0}; double reg = 0.0;
        int64_t levels = (bits == 32) ? 4294967295LL : ((1LL << bits) - 1);
        double scale = (double)levels / (double)c.t_max;
        double q = c.lambda;
        int64_t est = (int64_t)llround(clipd((double)c.t_hat0, 0.0, (double)c.t_max) * scale);
        for (int i = 0; i < n; i++) {
            double T = clipd((double)est / scale, (double)c.t_be, (double)c.t_max);
            reg += regret_of(&c, (double)idle[i], T);
            acc_add(&a, &c, (double)idle[i], T);
            double ds = clipd((double)idle[i], 0.0, (double)c.t_max) * scale;
            double ne = q * (double)est + (1.0 - q) * ds;
            if (ne < 0) ne = 0;
            if (ne > (double)levels) ne = (double)levels;
            est = (int64_t)llround(ne);
        }
        char nm[32]; snprintf(nm, sizeof nm, "ewma%d", bits);
        emit(nm, bits / 8.0, &a, oracle, reg);
    }
    {
        acc_t a = {0}; double reg = 0.0, est = (double)c.t_hat0;
        for (int i = 0; i < n; i++) {
            double T = clipd(est, (double)c.t_be, (double)c.t_max);
            reg += regret_of(&c, (double)idle[i], T);
            acc_add(&a, &c, (double)idle[i], T);
            est = c.lambda * est + (1.0 - c.lambda) * (double)idle[i];
        }
        emit("ewma64", 8, &a, oracle, reg);
    }
    /* histograms (H bins, 16-bit counts) */
    {
        int Hs[] = {8, 16, 32, 64, 128, 256};
        for (unsigned hi = 0; hi < sizeof Hs / sizeof Hs[0]; hi++) {
            int H = Hs[hi];
            acc_t a = {0}; double reg = 0.0;
            double lo = (double)c.t_be, hh = (double)c.t_max;
            if (lo < 1.0) lo = 1.0;
            double ratio = pow(hh / lo, 1.0 / H);
            double edge[257], rep[256];
            for (int k = 0; k <= H; k++) edge[k] = lo * pow(ratio, k);
            for (int k = 0; k < H; k++) rep[k] = sqrt(edge[k] * edge[k + 1]);
            uint16_t cnt[256];
            memset(cnt, 0, sizeof cnt);
            for (int i = 0; i < n; i++) {
                double d = (double)idle[i];
                double best = g_grid[0], best_e = 1e300;
                int any = 0;
                for (int k = 0; k < H; k++) any |= cnt[k] != 0;
                if (any) {
                    for (int g = 0; g < g_grid_n; g++) {
                        double tot = 0.0;
                        for (int k = 0; k < H; k++)
                            if (cnt[k]) tot += cnt[k] * e_interval(&c, rep[k], g_grid[g]);
                        if (tot < best_e - 1e-12) { best_e = tot; best = g_grid[g]; }
                    }
                }
                reg += regret_of(&c, d, best);
                acc_add(&a, &c, d, best);
                int b = 0;
                while (b < H - 1 && d >= edge[b + 1]) b++;
                if (cnt[b] == 65535) for (int k = 0; k < H; k++) cnt[k] >>= 1;
                cnt[b]++;
            }
            char nm[32]; snprintf(nm, sizeof nm, "hist%d", H);
            emit(nm, 2.0 * H, &a, oracle, reg);
        }
    }
    /* sliding windows (16-bit ms samples) and the whole-past reference */
    {
        int Ws[] = {4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, 0};
        for (unsigned wi = 0; wi < sizeof Ws / sizeof Ws[0]; wi++) {
            int W = Ws[wi];
            acc_t a = {0}; double reg = 0.0;
            uint16_t *win = (uint16_t *)malloc(sizeof(uint16_t) * (size_t)n);
            int have = 0;
            for (int i = 0; i < n; i++) {
                double d = (double)idle[i];
                double best = g_grid[0], best_e = 1e300;
                if (have > 0) {
                    int start = (W > 0 && have > W) ? have - W : 0;
                    for (int g = 0; g < g_grid_n; g++) {
                        double tot = 0.0;
                        for (int j = start; j < have; j++)
                            tot += e_interval(&c, (double)win[j], g_grid[g]);
                        if (tot < best_e - 1e-12) { best_e = tot; best = g_grid[g]; }
                    }
                }
                reg += regret_of(&c, d, best);
                acc_add(&a, &c, d, best);
                win[have++] = (uint16_t)(d > 65535.0 ? 65535.0 : d);
            }
            char nm[32];
            if (W > 0)
                snprintf(nm, sizeof nm, "win%d", W);
            else
                snprintf(nm, sizeof nm, "fullpast");
            emit(nm, 2.0 * ((W > 0 && W < n) ? W : n), &a, oracle, reg);
            free(win);
        }
    }
    {   /* the shipped core */
        acc_t a = {0}; double reg = 0.0;
        ua_config_t ucfg;
        memset(&ucfg, 0, sizeof ucfg);
        ucfg.lambda = c.lambda; ucfg.alpha = c.alpha; ucfg.t_hat0 = c.t_hat0;
        ucfg.t_be = c.t_be; ucfg.t_max = c.t_max;
        ucfg.amort_k = (uint8_t)c.amort_k; ucfg.amort_tol = c.amort_tol;
        static const double w_e[4] = {0.8, 0.5, 0.2, 1.0};
        static const double w_d[4] = {0.2, 0.5, 0.8, 0.0};
        for (int m = 0; m < 4; m++) {
            ucfg.modes[m].w_e = w_e[m]; ucfg.modes[m].w_d = w_d[m];
            ucfg.modes[m].t_min = c.t_min[m];
            ucfg.modes[m].inhibit = (m == 2);
            ucfg.modes[m].immediate = (m == 3);
        }
        ua_ms_t sleep_left = 0;
        ua_platform_t plat = { dummy_suspend, NULL, NULL, &sleep_left };
        ua_timer_t t;
        ua_init(&t, &ucfg, 0);
        ua_ms_t clock = 0;
        for (int i = 0; i < n; i++) {
            if (mode[i] >= 0 && mode[i] < 4) ua_set_mode(&t, &plat, (ua_mode_t)mode[i]);
            double d = (double)idle[i];
            if (ucfg.modes[t.mode].inhibit) {
                a.events++;
                a.energy_mj += c.p_idle_mw * d / 1000.0;
            } else {
                double T = (double)ua_effective_threshold(&t);
                reg += regret_of(&c, d, T);
                acc_add(&a, &c, d, T);
                sleep_left = (ua_ms_t)(d > T ? d - T : 0);
                ua_on_expiry(&t, &plat, clock + (ua_ms_t)T, false);
            }
            clock += idle[i];
            ua_on_event(&t, &plat, clock);
        }
        emit("uatimer", 80, &a, oracle, reg);
    }
    {   /* Mode-gated sliding-window hybrid (r4): the shipped core keeps its
         * floor, mode ordering, inhibit flag and amortized duty rule; in
         * mean-tracking modes the EWMA threshold is replaced by the W=16
         * sliding-window empirical minimiser of the Eq. (7) energy on the
         * same grid, scaled by rho_m and clamped to the mode floor/T_max.
         * Mutable state: 80 B core + 32 B window = 112 B. */
        acc_t a = {0}; double reg = 0.0;
        ua_config_t ucfg;
        memset(&ucfg, 0, sizeof ucfg);
        ucfg.lambda = c.lambda; ucfg.alpha = c.alpha; ucfg.t_hat0 = c.t_hat0;
        ucfg.t_be = c.t_be; ucfg.t_max = c.t_max;
        ucfg.amort_k = (uint8_t)c.amort_k; ucfg.amort_tol = c.amort_tol;
        static const double w_e[4] = {0.8, 0.5, 0.2, 1.0};
        static const double w_d[4] = {0.2, 0.5, 0.8, 0.0};
        for (int m = 0; m < 4; m++) {
            ucfg.modes[m].w_e = w_e[m]; ucfg.modes[m].w_d = w_d[m];
            ucfg.modes[m].t_min = c.t_min[m];
            ucfg.modes[m].inhibit = (m == 2);
            ucfg.modes[m].immediate = (m == 3);
        }
        ua_ms_t sleep_left = 0;
        ua_platform_t plat = { dummy_suspend, NULL, NULL, &sleep_left };
        ua_timer_t t;
        ua_init(&t, &ucfg, 0);
        ua_ms_t clock = 0;
        enum { SW_W = 16 };
        uint16_t win[SW_W];
        memset(win, 0, sizeof win);
        int have = 0, pos = 0;
        for (int i = 0; i < n; i++) {
            if (mode[i] >= 0 && mode[i] < 4) ua_set_mode(&t, &plat, (ua_mode_t)mode[i]);
            double d = (double)idle[i];
            if (ucfg.modes[t.mode].inhibit) {
                a.events++;
                a.energy_mj += c.p_idle_mw * d / 1000.0;
            } else {
                double T;
                if (ucfg.modes[t.mode].immediate) {
                    T = (double)ua_effective_threshold(&t);
                } else {
                    double best = g_grid[0], best_e = 1e300;
                    if (have > 0) {
                        int cnt = have < SW_W ? have : SW_W;
                        for (int g = 0; g < g_grid_n; g++) {
                            double tot = 0.0;
                            for (int j = 0; j < cnt; j++)
                                tot += e_interval(&c, (double)win[j], g_grid[g]);
                            if (tot < best_e - 1e-12) { best_e = tot; best = g_grid[g]; }
                        }
                    }
                    double floor = (double)ucfg.modes[t.mode].t_min;
                    if (floor < (double)ucfg.t_be) floor = (double)ucfg.t_be;
                    double rho = ua_mode_scale(&ucfg, t.mode);
                    T = clipd(rho * best, floor, (double)ucfg.t_max);
                }
                reg += regret_of(&c, d, T);
                acc_add(&a, &c, d, T);
                sleep_left = (ua_ms_t)(d > T ? d - T : 0);
                ua_on_expiry(&t, &plat, clock + (ua_ms_t)T, false);
            }
            clock += idle[i];
            ua_on_event(&t, &plat, clock);
            win[pos] = (uint16_t)(d > 65535.0 ? 65535.0 : d);
            pos = (pos + 1) % SW_W;
            if (have < SW_W) have++;
        }
        emit("uatimer_sw", 112, &a, oracle, reg);
    }
    return 0;
}
