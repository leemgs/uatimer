/*
 * simulate.c - Trace-driven ENERGY simulator for UATimer and the compared
 * policies, using the real policy core (src/uatimer.c).
 *
 * Unlike src/replay.c and src/ablate.c, which report control-logic counts
 * only, this program accounts energy and event delay for every policy on the
 * same inter-event trace, using a two-state power model:
 *
 *   P_idle   power while the device stays awake waiting for the next event
 *   P_sleep  power while suspended
 *   E_tr     energy of one entry+exit transition (mJ)
 *   tau_tr   duration of entry+exit (ms); the wake-up delay of an event that
 *            arrives while the device is suspended
 *
 * Energy over one idle interval of length d with effective threshold T:
 *
 *   awake part   P_idle * min(d, T)
 *   transition   + E_tr                       (only if d > T)
 *   sleep part   + P_sleep * (d - T)          (only if d > T)
 *
 * so a policy that suspends too early pays E_tr without covering it. The
 * break-even time T_be of Eq. (1) is precomputed in the config file.
 *
 * The power levels come from the modeled profiles in data/synthetic_profiles/
 * (see tools/build_sim_configs.py). They are NOT measurements: the simulator
 * produces MODELED numbers, and no result may be reported as a hardware
 * measurement.
 *
 * Conditions
 *   baseline     no policy-driven suspension inside the window (platform default)
 *   fixed        fixed timeout (--fixed-ms, 3000 ms mobile / 5000 ms IoT by default)
 *   fixed_tbe    fixed timeout equal to T_be (2-competitive static reference)
 *   lr           linear-regression predictor with re-arm: suspend at once when
 *                pred >= T_be; after waking at the predicted deadline with no
 *                event, ask the predictor again and re-enter sleep while the
 *                prediction still clears T_be (every re-entry is a transition)
 *   lr_oneshot   the earlier single-shot LR variant (one suspension of
 *                min(gap, pred) per interval, no re-arm) -- kept so the effect
 *                of the implementation asymmetry can be reported
 *   lr_floor     linear-regression predictor used as an adaptive timeout with
 *                the break-even floor: T_eff = clip(pred, T_be, T_max)
 *   spin         adaptive spin-down: a timeout that adapts multiplicatively
 *                (x0.9 after an interval cut short by the event, x1.1 after a
 *                suspended interval that repaid), clamped to [T_be, T_max]
 *   sliding      sliding-window oracle-free estimator (W = 16): minimises the
 *                empirical Eq. (7) energy of a candidate threshold over the
 *                last 16 observed intervals
 *   uatimer      full UATimer (A3): modes + floor + inhibit, with the shipped
 *                context rule table (periodic sensing -> duty-cycled mode)
 *   no_amort     uatimer without the period-amortized floor (duty floor stays T_be)
 *   duty_off     A3 with the duty-cycled label mapped back to the
 *                energy-conservative mode (the pre-revision rule table)
 *   A0_ewma      T_eff = clip(T_hat, 1 ms, T_max); no floor, no modes, no inhibit
 *   A1_floor     A0 + break-even floor
 *   A2_mode      A1 + mode scaling and per-mode floors, inhibit disabled
 *   immediate    fixed timeout equal to T_be, the reference for immediate sleep
 *   oracle       clairvoyant lower bound: on every interval, the cheaper of
 *                staying awake and suspending at once (needs the whole trace)
 *   oracle_dm    clairvoyant under UATimer's own wake-up-delay budget: the k
 *                largest single-interval savings, where k is the number of
 *                suspensions UATimer makes on the same trace
 *
 * Both oracle rows are computed from the same trace and the same accounting
 * function (Eq. 7) as every policy, so they bound what any causal policy can
 * reach inside this model. They are bounds, not policies: no run-time
 * algorithm can look ahead, and the manuscript says so.
 *
 * Hyperparameter overrides (for the sensitivity sweep):
 *   --lambda X     overwrite the smoothing coefficient of the config
 *   --alpha Y      overwrite the mode scaling strength of the config
 *
 * The A0--A2 ladder keeps the three mean-tracking modes: a duty-cycled label in
 * the trace is mapped back to the energy-conservative mode there, so the
 * contrasts A1-A0, A2-A1 measure the same components as in the earlier
 * revision. The duty mode itself enters at A3 and is isolated by duty_off.
 *
 * Delay and sleep-duration distributions
 *   Every policy row also reports the distribution of the two random quantities
 *   this model produces, not only their means: the per-event wake-up delay (the
 *   event either finds the device awake, 0 ms, or asleep, tau_tr) and the length
 *   of each suspension. Percentiles use the nearest-rank definition on the
 *   per-run samples, so a p95 of 0 ms means that no more than 5 % of the events
 *   paid a resume. These are MODEL-level distributions: the two-state abstraction
 *   yields a delay that is a multiple of tau_tr, so it bounds the tail and does
 *   not measure continuous latency or frame drops.
 *
 * Usage
 *   uatimer_simulate <trace> <config> [--fixed-ms N] [--only COND] [--timeout N]
 *                                    [--force-mode M] [--lambda X] [--alpha Y]
 *   output: CSV rows "condition,events,suspends,unprofitable,inhibited,
 *                     sleep_ms,idle_ms,awake_ms,energy_mj,mean_delay_ms,
 *                     delayed,p50_delay_ms,p95_delay_ms,p99_delay_ms,
 *                     max_delay_ms,delay_std_ms,sleep_p50_ms,sleep_p95_ms,
 *                     sleep_p99_ms,sleep_max_ms"
 *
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
    double   lambda, alpha;
    ua_ms_t  t_hat0, t_be, t_max;
    ua_ms_t  t_min[UA_MODE_COUNT];
    bool     inhibit[UA_MODE_COUNT];
    double   p_idle_mw, p_sleep_mw, e_tr_mj, tau_tr_ms;
    double   e_tail_mj;      /* extra modeled energy per transition (e.g. radio tail); 0 = unused */
    double   t_be_true_ms;   /* break-even used only to count unprofitable transitions; <=0 = t_be */
    double   fixed_ms;
    int      trace_mode;
    int      amort_k;
    double   amort_tol;
} sim_cfg_t;

typedef struct {
    uint64_t events, suspends, unprofitable, inhibited, delayed;
    double   energy_mj, sleep_ms, idle_ms, awake_ms, delay_ms_sum, delay_ms_sq;
} res_t;

/* Per-suspension sleep durations, kept only to take percentiles at emit time.
 * One trace at a time is simulated, so one buffer is enough. */
static double   g_sleep[MAX_EVENTS];
static uint64_t g_sleep_n;

static int cmp_double(const void *a, const void *b)
{
    double x = *(const double *)a, y = *(const double *)b;
    return (x > y) - (x < y);          /* ascending */
}

/* Nearest-rank percentile of a sorted sample; q in (0,1]. */
static double pctl_sorted(const double *v, uint64_t n, double q)
{
    if (!n) return 0.0;
    double  idx = q * (double)n;
    uint64_t k = (uint64_t)idx;
    if ((double)k < idx) k++;          /* ceil, nearest rank */
    if (k < 1) k = 1;
    if (k > n) k = n;
    return v[k - 1];
}

/* Percentile of a sample that takes only the values 0 and `hi`, given the
 * number of samples at `hi`: no sorting needed. */
static double pctl_two_point(uint64_t n, uint64_t at_hi, double hi, double q)
{
    if (!n) return 0.0;
    double  idx = q * (double)n;
    uint64_t k = (uint64_t)idx;
    if ((double)k < idx) k++;
    if (k > n - at_hi) return hi;
    return 0.0;
}

static ua_ms_t sim_suspend(void *ctx) { return *(ua_ms_t *)ctx; }

/* Break-even time against which a transition is called unprofitable. It is the
 * configured t_be unless the experiment supplies a separate true value (the
 * break-even-misspecification sweep varies the configured floor while the
 * device keeps its real t_be). */
static double true_t_be_ms(const sim_cfg_t *c)
{
    return c->t_be_true_ms > 0.0 ? c->t_be_true_ms : (double)c->t_be;
}

/* Energy of one entry+exit transition in this experiment: the modeled
 * transition energy plus an optional modeled tail cost (radio-tail sweep). */
static double trans_energy_mj(const sim_cfg_t *c)
{
    return c->e_tr_mj + c->e_tail_mj;
}

/* Accumulate the energy/delay of one idle interval for a policy that waits
 * up to thr_ms before suspending (thr_ms < 0 means "never suspend"). */
static void account(res_t *r, const sim_cfg_t *c, double d, double thr)
{
    r->events++;
    r->idle_ms += d;
    if (thr < 0.0 || d <= thr) {
        r->awake_ms += d;
        r->energy_mj += c->p_idle_mw * d / 1000.0;
        return;
    }
    r->awake_ms += thr;
    r->sleep_ms += d - thr;
    r->suspends++;
    if (g_sleep_n < MAX_EVENTS) g_sleep[g_sleep_n++] = d - thr;
    if (d - thr < true_t_be_ms(c)) r->unprofitable++;
    r->energy_mj += c->p_idle_mw * thr / 1000.0
                  + trans_energy_mj(c)
                  + c->p_sleep_mw * (d - thr) / 1000.0;
    /* the event arrives while suspended: it pays exactly tau_tr */
    r->delayed++;
    r->delay_ms_sum += c->tau_tr_ms;
    r->delay_ms_sq  += c->tau_tr_ms * c->tau_tr_ms;
}

/* UATimer and its ablation variants share this loop. */
static res_t run_uatimer(const sim_cfg_t *c, const ua_config_t *cfg,
                         const ua_ms_t *idle, const int *mode, int n,
                         bool use_inhibit)
{
    res_t r;
    memset(&r, 0, sizeof(r));
    g_sleep_n = 0;
    ua_ms_t clock = 0, sleep_left = 0;
    ua_platform_t plat = { sim_suspend, NULL, NULL, &sleep_left };
    ua_timer_t t;
    ua_init(&t, cfg, 0);

    for (int i = 0; i < n; i++) {
        if (mode[i] >= 0) ua_set_mode(&t, &plat, (ua_mode_t)mode[i]);
        double d = (double)idle[i];
        bool inhibit = use_inhibit && cfg->modes[t.mode].inhibit;
        if (inhibit) {
            r.inhibited++;
            account(&r, c, d, -1.0);
        } else {
            double thr = (double)ua_effective_threshold(&t);
            sleep_left = (ua_ms_t)(d > thr ? d - thr : 0);
            ua_on_expiry(&t, &plat, clock + (ua_ms_t)thr, false);
            account(&r, c, d, thr);
        }
        clock += idle[i];
        ua_on_event(&t, &plat, clock);
    }
    return r;
}

/* Fixed timeout (constant) and fixed timeout equal to T_be use this. */
static res_t run_fixed(const sim_cfg_t *c, double timeout,
                       const ua_ms_t *idle, int n)
{
    res_t r;
    memset(&r, 0, sizeof(r));
    g_sleep_n = 0;
    for (int i = 0; i < n; i++) account(&r, c, (double)idle[i], timeout);
    return r;
}

/* Baseline: the platform default performs no policy-driven suspension inside
 * the observation window. */
static res_t run_baseline(const sim_cfg_t *c, const ua_ms_t *idle, int n)
{
    res_t r;
    memset(&r, 0, sizeof(r));
    g_sleep_n = 0;
    for (int i = 0; i < n; i++) account(&r, c, (double)idle[i], -1.0);
    return r;
}

/* Linear-regression predictor: fitted offline on the trace, then used to
 * decide whether to suspend at once (predictive shutdown).
 *
 * variant = 0 (lr): re-arming predictive shutdown. If pred >= T_be the device
 *   suspends at once for min(remaining, pred). When the predicted deadline
 *   passes without an event the device wakes, asks the predictor again (no new
 *   event has been observed, so the prediction is unchanged) and re-enters
 *   sleep while it still clears T_be. Every entry is a transition and is
 *   charged E_tr (plus E_tail) and tau_tr under the same Eq. (7) accounting as
 *   every other policy; an interval d > pred therefore pays ceil(d/pred)
 *   transitions instead of one.
 * variant = 1 (lr_oneshot): the earlier implementation, one suspension of
 *   min(gap, pred) per interval with no re-arm, kept for comparison only.
 * variant = 2 (lr_floor): the same predictor used as an adaptive timeout with
 *   the break-even floor, T_eff = clip(pred, T_be, T_max): the timer is armed
 *   at T_eff and, if no event arrives, the device suspends until the next
 *   event (identical accounting to fixed_tbe with an adaptive threshold).
 */
#define LR_REARM    0
#define LR_ONESHOT  1
#define LR_FLOOR    2

static res_t run_lr_variant(const sim_cfg_t *c, const ua_ms_t *idle, int n,
                            int variant)
{
    res_t r;
    memset(&r, 0, sizeof(r));
    g_sleep_n = 0;
    static double d[MAX_EVENTS];
    lr_predictor_t lr;
    lr_init(&lr, NULL);
    for (int i = 0; i < n; i++) d[i] = (double)idle[i];
    lr_fit(&lr, d, n);

    for (int i = 0; i < n; i++) {
        double gap = (double)idle[i];
        double pred = lr_predict(&lr);

        if (variant == LR_ONESHOT) {
            r.events++;
            r.idle_ms += gap;
            if (pred >= (double)c->t_be) {
                double slept = gap < pred ? gap : pred;
                r.suspends++;
                r.sleep_ms += slept;
                r.awake_ms += gap - slept;
                if (gap < true_t_be_ms(c)) r.unprofitable++;
                if (g_sleep_n < MAX_EVENTS) g_sleep[g_sleep_n++] = slept;
                r.energy_mj += c->p_sleep_mw * slept / 1000.0
                             + trans_energy_mj(c)
                             + c->p_idle_mw * (gap - slept) / 1000.0;
                if (gap <= pred) {
                    r.delayed++;
                    r.delay_ms_sum += c->tau_tr_ms;
                    r.delay_ms_sq  += c->tau_tr_ms * c->tau_tr_ms;
                }
            } else {
                r.awake_ms += gap;
                r.energy_mj += c->p_idle_mw * gap / 1000.0;
            }
            lr_observe(&lr, gap);
            continue;
        }

        if (variant == LR_FLOOR) {
            /* adaptive timeout: wait T_eff awake, then suspend until the event */
            double thr = pred;
            if (thr < (double)c->t_be) thr = (double)c->t_be;
            if (thr > (double)c->t_max) thr = (double)c->t_max;
            account(&r, c, gap, thr);
            lr_observe(&lr, gap);
            continue;
        }

        /* LR_REARM: chunked suspension while the prediction clears T_be */
        double rem = gap;
        r.events++;
        r.idle_ms += gap;
        while (rem > 0.0 && pred >= (double)c->t_be) {
            double slept = rem < pred ? rem : pred;
            r.suspends++;
            r.sleep_ms += slept;
            r.awake_ms += rem - slept;      /* zero between two chunks */
            if (g_sleep_n < MAX_EVENTS) g_sleep[g_sleep_n++] = slept;
            if (slept < true_t_be_ms(c)) r.unprofitable++;
            r.energy_mj += trans_energy_mj(c) + c->p_sleep_mw * slept / 1000.0;
            if (slept >= rem) {             /* the event arrived while suspended */
                r.delayed++;
                r.delay_ms_sum += c->tau_tr_ms;
                r.delay_ms_sq  += c->tau_tr_ms * c->tau_tr_ms;
            }
            rem -= slept;                   /* else: woke at pred, re-arm */
        }
        if (rem > 0.0) {                    /* stayed awake for the remainder */
            r.awake_ms += rem;
            r.energy_mj += c->p_idle_mw * rem / 1000.0;
        }
        lr_observe(&lr, gap);
    }
    return r;
}

static res_t run_lr(const sim_cfg_t *c, const ua_ms_t *idle, int n)
{
    return run_lr_variant(c, idle, n, LR_REARM);
}

/* Adaptive spin-down: a timeout that adapts multiplicatively. The threshold
 * starts at T_be; after an interval that the timeout cut short (the event
 * arrived during the awake wait, d <= T) the threshold shrinks by 0.9, and
 * after a suspended interval that repaid (d > T) it grows by 1.1, always
 * clamped to [T_be, T_max]. Waiting then suspending is the classic timeout
 * accounting of Eq. (7). */
/* Sliding-window oracle-free threshold estimator (the stronger baseline added
 * in r3). It keeps the last W observed intervals, evaluates the Eq. (7)
 * energy of every candidate threshold on that window and uses the minimizer
 * for the next interval. It uses no fitted coefficients, no future
 * information and no workload label: only past observations. */
#define SLIDE_GRID 48
#define SLIDE_W    16

static int sliding_grid(const sim_cfg_t *c, double *g)
{
    int m = 0;
    double t = (double)c->t_be;
    if (t < 1.0) t = 1.0;
    while (m < SLIDE_GRID - 1 && t < (double)c->t_max) {
        g[m++] = t;
        t *= 1.25;
    }
    g[m++] = (double)c->t_max;
    return m;
}

static double interval_energy_mj(const sim_cfg_t *c, double d, double thr)
{
    if (d <= thr)
        return c->p_idle_mw * d / 1000.0;
    return c->p_idle_mw * thr / 1000.0 + trans_energy_mj(c)
         + c->p_sleep_mw * (d - thr) / 1000.0;
}

static res_t run_sliding(const sim_cfg_t *c, const ua_ms_t *idle, int n, int W)
{
    res_t r;
    memset(&r, 0, sizeof(r));
    g_sleep_n = 0;
    double grid[SLIDE_GRID];
    int m = sliding_grid(c, grid);
    double win[SLIDE_W];
    int have = 0;
    for (int i = 0; i < n; i++) {
        double d = (double)idle[i];
        double best = grid[0], best_e = 1e300;
        if (have > 0) {
            for (int k = 0; k < m; k++) {
                double tot = 0.0;
                for (int j = 0; j < have; j++)
                    tot += interval_energy_mj(c, win[j], grid[k]);
                if (tot < best_e - 1e-12) { best_e = tot; best = grid[k]; }
            }
        }
        account(&r, c, d, best);
        if (have < W) {
            win[have++] = d;
        } else {
            for (int j = 1; j < W; j++) win[j - 1] = win[j];
            win[W - 1] = d;
        }
    }
    return r;
}

static res_t run_spin(const sim_cfg_t *c, const ua_ms_t *idle, int n)
{
    res_t r;
    memset(&r, 0, sizeof(r));
    g_sleep_n = 0;
    double thr = (double)c->t_be;
    double tmax = (double)c->t_max;
    for (int i = 0; i < n; i++) {
        double d = (double)idle[i];
        if (d <= thr) {
            r.events++;
            r.idle_ms += d;
            r.awake_ms += d;
            r.energy_mj += c->p_idle_mw * d / 1000.0;
            thr *= 0.9;
            if (thr < (double)c->t_be) thr = (double)c->t_be;
        } else {
            account(&r, c, d, thr);
            thr *= 1.1;
            if (thr > tmax) thr = tmax;
        }
    }
    return r;
}

/* Clairvoyant lower bound. With the whole trace known, the best the modeled
 * two-state device can do on one idle interval d is the cheaper of staying
 * awake (P_i d) and suspending at once (E_tr + P_s d); a later suspension is
 * never cheaper because the cost is linear in the waiting time. `double
 * d_star` is the interval length at which the two are equal, i.e. Eq. (7)
 * without the transition-time correction of Eq. (1). */
static res_t run_oracle(const sim_cfg_t *c, const ua_ms_t *idle, int n)
{
    res_t r;
    memset(&r, 0, sizeof(r));
    g_sleep_n = 0;
    double d_star = (c->p_idle_mw > c->p_sleep_mw)
                  ? 1000.0 * trans_energy_mj(c) / (c->p_idle_mw - c->p_sleep_mw)
                  : 1e18;
    for (int i = 0; i < n; i++) {
        double d = (double)idle[i];
        r.events++;
        r.idle_ms += d;
        if (d > d_star) {
            r.suspends++;
            r.sleep_ms += d;
            if (d < true_t_be_ms(c)) r.unprofitable++;
            if (g_sleep_n < MAX_EVENTS) g_sleep[g_sleep_n++] = d;
            r.energy_mj += trans_energy_mj(c) + c->p_sleep_mw * d / 1000.0;
            r.delayed++;                      /* same delay rule as every row */
            r.delay_ms_sum += c->tau_tr_ms;
            r.delay_ms_sq  += c->tau_tr_ms * c->tau_tr_ms;
        } else {
            r.awake_ms += d;
            r.energy_mj += c->p_idle_mw * d / 1000.0;
        }
    }
    return r;
}

typedef struct { double saving, d; } interval_t;

static int cmp_saving_desc(const void *a, const void *b)
{
    double x = ((const interval_t *)a)->saving, y = ((const interval_t *)b)->saving;
    return (x < y) - (x > y);
}

/* Clairvoyant under a delay budget. Every suspension costs the same wake-up
 * delay tau_tr, so the energy-optimal clairvoyant choice at no more than k
 * suspensions is the baseline minus the k largest positive single-interval
 * savings; k is the number of suspensions UATimer makes on the same trace, so
 * the two share a mean wake-up delay. */
static res_t run_oracle_dm(const sim_cfg_t *c, const ua_ms_t *idle, int n, uint64_t k)
{
    res_t r;
    memset(&r, 0, sizeof(r));
    g_sleep_n = 0;
    static interval_t iv[MAX_EVENTS];
    double base = 0.0;
    for (int i = 0; i < n; i++) {
        double d = (double)idle[i];
        base += c->p_idle_mw * d / 1000.0;
        iv[i].d = d;
        iv[i].saving = (c->p_idle_mw - c->p_sleep_mw) * d / 1000.0 - trans_energy_mj(c);
    }
    qsort(iv, (size_t)n, sizeof(iv[0]), cmp_saving_desc);
    uint64_t use = 0;
    double saved = 0.0, slept = 0.0;
    for (int i = 0; i < n && use < k; i++) {
        if (iv[i].saving <= 0.0) break;          /* "no more than k" suspensions */
        saved += iv[i].saving;
        slept += iv[i].d;
        if (g_sleep_n < MAX_EVENTS) g_sleep[g_sleep_n++] = iv[i].d;
        use++;
    }
    r.events    = (uint64_t)n;
    r.idle_ms   = 0.0;
    for (int i = 0; i < n; i++) r.idle_ms += (double)idle[i];
    r.suspends  = use;
    r.sleep_ms  = slept;
    r.awake_ms  = r.idle_ms - slept;
    r.energy_mj = base - saved;
    r.delayed      = use;
    r.delay_ms_sum = (double)use * c->tau_tr_ms;
    r.delay_ms_sq  = (double)use * c->tau_tr_ms * c->tau_tr_ms;
    return r;
}

static void emit(const char *cond, const res_t *r, double tau_ms)
{
    double delay = r->events ? r->delay_ms_sum / (double)r->events : 0.0;
    double var   = r->events ? r->delay_ms_sq / (double)r->events - delay * delay : 0.0;
    double jitter = var > 0.0 ? sqrt(var) : 0.0;
    /* The delay sample is degenerate per event, so its percentiles follow from
     * the count of delayed events; the sleep sample needs the buffer. */
    double hi = tau_ms;
    qsort(g_sleep, (size_t)g_sleep_n, sizeof(g_sleep[0]), cmp_double);
    double sp50 = pctl_sorted(g_sleep, g_sleep_n, 0.50);
    double sp95 = pctl_sorted(g_sleep, g_sleep_n, 0.95);
    double sp99 = pctl_sorted(g_sleep, g_sleep_n, 0.99);
    double smax = g_sleep_n ? g_sleep[g_sleep_n - 1] : 0.0;
    printf("%s,%llu,%llu,%llu,%llu,%.1f,%.1f,%.1f,%.4f,%.4f,"
           "%llu,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f\n", cond,
           (unsigned long long)r->events, (unsigned long long)r->suspends,
           (unsigned long long)r->unprofitable, (unsigned long long)r->inhibited,
           r->sleep_ms, r->idle_ms, r->awake_ms, r->energy_mj, delay,
           (unsigned long long)r->delayed,
           pctl_two_point(r->events, r->delayed, hi, 0.50),
           pctl_two_point(r->events, r->delayed, hi, 0.95),
           pctl_two_point(r->events, r->delayed, hi, 0.99),
           r->delayed ? hi : 0.0, jitter, sp50, sp95, sp99, smax);
}

static int read_cfg(const char *path, sim_cfg_t *c)
{
    FILE *f = fopen(path, "r");
    if (!f) return -1;
    char k[64], val[64];
    /* key/value pairs; a non-numeric value (e.g. "platform mobile") is skipped
     * without ending the scan. */
    char line[256];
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
        else if (!strcmp(k, "trace_mode"))       c->trace_mode = (int)v;
        else if (!strcmp(k, "amort_k"))          c->amort_k = (int)v;
        else if (!strcmp(k, "amort_tol"))        c->amort_tol = v;
        else if (!strcmp(k, "e_tail_mj"))        c->e_tail_mj = v;
        else if (!strcmp(k, "t_be_true"))        c->t_be_true_ms = v;
        /* unknown keys (platform/workload/v_nom) are ignored on purpose */
    }
    fclose(f);
    return 0;
}

static void cfg_to_ua(const sim_cfg_t *c, ua_config_t *cfg)
{
    cfg->lambda = c->lambda;
    cfg->alpha  = c->alpha;
    cfg->t_hat0 = c->t_hat0;
    cfg->t_be   = c->t_be;
    cfg->t_max  = c->t_max;
    cfg->amort_k   = (uint8_t)c->amort_k;
    cfg->amort_tol = c->amort_tol;
    /* Energy/delay weights of Section III-D, as in ua_config_default(). */
    static const double w_e[UA_MODE_COUNT] = {0.8, 0.5, 0.2, 1.0};
    static const double w_d[UA_MODE_COUNT] = {0.2, 0.5, 0.8, 0.0};
    for (int m = 0; m < UA_MODE_COUNT; m++) {
        cfg->modes[m].w_e       = w_e[m];
        cfg->modes[m].w_d       = w_d[m];
        cfg->modes[m].t_min     = c->t_min[m];
        cfg->modes[m].inhibit   = c->inhibit[m];
        cfg->modes[m].immediate = (m == UA_MODE_DUTY);
    }
}

int main(int argc, char **argv)
{
    static ua_ms_t idle[MAX_EVENTS];
    static int mode[MAX_EVENTS];
    static int mode_ec[MAX_EVENTS];
    int n = 0;
    char line[256];
    sim_cfg_t c;
    ua_config_t ua_cfg;
    double fixed_ms = -1.0, only_timeout = -1.0;
    double over_lambda = -1.0, over_alpha = -1.0;
    int force_mode = -1;
    const char *only = NULL;

    if (argc < 3) {
        fprintf(stderr, "usage: %s <trace> <config> [--fixed-ms N] [--only COND] [--timeout N]\n", argv[0]);
        return 2;
    }

    /* defaults close to ua_config_default(), so a missing key is not silent */
    memset(&c, 0, sizeof(c));
    c.lambda = 0.5; c.alpha = 0.5; c.t_hat0 = 1000; c.t_be = 50; c.t_max = 30000;
    c.t_min[UA_MODE_ENERGY] = 50; c.t_min[UA_MODE_BALANCED] = 50;
    c.t_min[UA_MODE_LATENCY] = 100; c.t_min[UA_MODE_DUTY] = 50;
    c.inhibit[UA_MODE_LATENCY] = true; c.inhibit[UA_MODE_DUTY] = false;
    c.p_idle_mw = 40.0; c.p_sleep_mw = 4.0; c.e_tr_mj = 8.0; c.tau_tr_ms = 120.0;
    c.fixed_ms = 3000.0;
    c.amort_k = 3; c.amort_tol = 0.1;
    c.e_tail_mj = 0.0; c.t_be_true_ms = -1.0;

    if (read_cfg(argv[2], &c) != 0) { perror("open config"); return 1; }
    for (int a = 3; a < argc; a++) {
        if (!strcmp(argv[a], "--fixed-ms") && a + 1 < argc) fixed_ms = atof(argv[++a]);
        else if (!strcmp(argv[a], "--only") && a + 1 < argc) only = argv[++a];
        else if (!strcmp(argv[a], "--timeout") && a + 1 < argc) only_timeout = atof(argv[++a]);
        else if (!strcmp(argv[a], "--force-mode") && a + 1 < argc) force_mode = atoi(argv[++a]);
        else if (!strcmp(argv[a], "--lambda") && a + 1 < argc) over_lambda = atof(argv[++a]);
        else if (!strcmp(argv[a], "--alpha") && a + 1 < argc) over_alpha = atof(argv[++a]);
    }
    if (fixed_ms < 0.0) fixed_ms = c.fixed_ms;
    if (over_lambda >= 0.0) c.lambda = over_lambda;
    if (over_alpha >= 0.0) c.alpha = over_alpha;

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
    if (!n) { fprintf(stderr, "empty trace\n"); return 1; }

    /* --force-mode overrides the context label (used to measure what a
     * mislabelled context would cost, never for a reported policy row). */
    for (int i = 0; i < n; i++) {
        if (force_mode >= 0 && force_mode < UA_MODE_COUNT) mode[i] = force_mode;
        /* ladder view: the duty label collapses to energy-conservative */
        mode_ec[i] = (mode[i] == UA_MODE_DUTY) ? UA_MODE_ENERGY : mode[i];
    }

    cfg_to_ua(&c, &ua_cfg);
    /* the header contract is that a per-mode floor is never below T_be */
    for (int m = 0; m < UA_MODE_COUNT; m++)
        if (ua_cfg.modes[m].t_min < ua_cfg.t_be) ua_cfg.modes[m].t_min = ua_cfg.t_be;

    /* single-timeout mode, used by the static-timeout sweep */
    printf("condition,events,suspends,unprofitable,inhibited,sleep_ms,idle_ms,awake_ms,energy_mj,mean_delay_ms,"
           "delayed,p50_delay_ms,p95_delay_ms,p99_delay_ms,max_delay_ms,delay_std_ms,"
           "sleep_p50_ms,sleep_p95_ms,sleep_p99_ms,sleep_max_ms\n");

    if (only_timeout >= 0.0) {
        res_t r = run_fixed(&c, only_timeout, idle, n);
        emit("fixed", &r, c.tau_tr_ms);
        return 0;
    }

#define WANT(name) (!only || !strcmp(only, name))
    if (WANT("baseline"))  { res_t r = run_baseline(&c, idle, n);                    emit("baseline", &r, c.tau_tr_ms); }
    if (WANT("fixed"))     { res_t r = run_fixed(&c, fixed_ms, idle, n);             emit("fixed", &r, c.tau_tr_ms); }
    if (WANT("fixed_tbe")) { res_t r = run_fixed(&c, (double)c.t_be, idle, n);       emit("fixed_tbe", &r, c.tau_tr_ms); }
    if (WANT("lr"))        { res_t r = run_lr(&c, idle, n);                          emit("lr", &r, c.tau_tr_ms); }
    if (WANT("lr_oneshot")) { res_t r = run_lr_variant(&c, idle, n, LR_ONESHOT);    emit("lr_oneshot", &r, c.tau_tr_ms); }
    if (WANT("lr_floor"))  { res_t r = run_lr_variant(&c, idle, n, LR_FLOOR);      emit("lr_floor", &r, c.tau_tr_ms); }
    if (WANT("spin"))      { res_t r = run_spin(&c, idle, n);                       emit("spin", &r, c.tau_tr_ms); }
    if (WANT("sliding"))   { res_t r = run_sliding(&c, idle, n, SLIDE_W);           emit("sliding", &r, c.tau_tr_ms); }
    if (WANT("uatimer"))   { res_t r = run_uatimer(&c, &ua_cfg, idle, mode, n, true); emit("uatimer", &r, c.tau_tr_ms); }
    if (WANT("no_amort"))  { ua_config_t na = ua_cfg; na.amort_k = 0;
                             res_t r = run_uatimer(&c, &na, idle, mode, n, true); emit("no_amort", &r, c.tau_tr_ms); }
    if (WANT("duty_off"))  { res_t r = run_uatimer(&c, &ua_cfg, idle, mode_ec, n, true); emit("duty_off", &r, c.tau_tr_ms); }
    if (WANT("oracle"))    { res_t r = run_oracle(&c, idle, n);                    emit("oracle", &r, c.tau_tr_ms); }
    if (WANT("oracle_dm")) {
        res_t u = run_uatimer(&c, &ua_cfg, idle, mode, n, true);
        res_t r = run_oracle_dm(&c, idle, n, u.suspends);
        emit("oracle_dm", &r, c.tau_tr_ms);
    }

    if (WANT("A0_ewma") || WANT("A1_floor") || WANT("A2_mode")) {
        ua_config_t a2 = ua_cfg, a1, a0;
        for (int m = 0; m < UA_MODE_COUNT; m++) a2.modes[m].inhibit = false;
        a1 = a2; a1.alpha = 0.0;
        for (int m = 0; m < UA_MODE_COUNT; m++) a1.modes[m].t_min = a1.t_be;
        a0 = a1; a0.t_be = 1;
        for (int m = 0; m < UA_MODE_COUNT; m++) a0.modes[m].t_min = 1;

        if (WANT("A0_ewma"))  { res_t r = run_uatimer(&c, &a0, idle, mode_ec, n, false); emit("A0_ewma", &r, c.tau_tr_ms); }
        if (WANT("A1_floor")) { res_t r = run_uatimer(&c, &a1, idle, mode_ec, n, false); emit("A1_floor", &r, c.tau_tr_ms); }
        if (WANT("A2_mode"))  { res_t r = run_uatimer(&c, &a2, idle, mode_ec, n, false); emit("A2_mode", &r, c.tau_tr_ms); }
    }
#undef WANT
    return 0;
}
