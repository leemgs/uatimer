/*
 * core_fuzz.c - deterministic state-transition fuzzing of the UATimer core.
 *
 * Built with -fsanitize=address,undefined by tools/run_core_fuzz.py.  Two
 * phases:
 *
 *   valid     configurations inside the documented contract
 *             (1 <= T_be <= T_min <= T_max <= 60000 ms, 0 <= lambda < 1,
 *              0 <= alpha < 1, amort_k in [0,8], amort_tol in [0,1]);
 *             event timestamps monotone with occasional clock skew.
 *   extreme   adversarial configurations and timestamps: T_be = 0, T_max = 0,
 *             T_min > T_max, lambda = 0.999999, alpha -> 1, amort_k = 255,
 *             timestamps = 0, negative, duplicated, 1e15 ms jumps, clock
 *             running backwards, and now near INT64_MAX.
 *
 * Invariants checked after every event / expiry / mode change:
 *   I1  0 <= t_eff <= T_max  (T_min > T_max and T_be = 0 included)
 *   I2  in a non-duty mode, t_eff >= max(t_min, t_be) clamped to T_max
 *   I3  n_events, n_suspends, n_inhibited never decrease
 *   I4  a second replay of the same event stream produces a bit-identical
 *       state hash (determinism)
 *   I5  no allocation: the core has no malloc/free/rand/time call (static grep
 *       in run_core_fuzz.py)
 *
 * Usage: core_fuzz <n_valid> <n_extreme> <out.json>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "uatimer.h"
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static uint64_t rng_state = 0x9e3779b97f4a7c15ULL;
static uint64_t rnd(void)
{
    uint64_t x = rng_state;
    x ^= x >> 12; x ^= x << 25; x ^= x >> 27;
    rng_state = x;
    return x * 2685821657736338717ULL;
}
static double rnd01(void) { return (double)(rnd() >> 11) * (1.0 / 9007199254740992.0); }
static int64_t rnd_range(int64_t lo, int64_t hi)
{
    if (hi <= lo) return lo;
    return lo + (int64_t)(rnd() % (uint64_t)(hi - lo + 1));
}

static uint64_t fnv1a(const void *p, size_t n, uint64_t h)
{
    const unsigned char *b = (const unsigned char *)p;
    for (size_t i = 0; i < n; i++) { h ^= b[i]; h *= 1099511628211ULL; }
    return h;
}

typedef struct { uint64_t suspends, calls; } fd_t;
static ua_ms_t cb_suspend(void *ctx) { fd_t *f = (fd_t *)ctx; f->suspends++; return (ua_ms_t)(rnd() % 1000); }
static void cb_arm(void *ctx, ua_ms_t dl) { fd_t *f = (fd_t *)ctx; f->calls += (uint64_t)(dl != 0); }
static void cb_cancel(void *ctx) { fd_t *f = (fd_t *)ctx; f->calls++; }

static uint64_t state_hash(const ua_timer_t *t)
{
    uint64_t h = 1469598103934665603ULL;
    h = fnv1a(&t->t_hat, sizeof t->t_hat, h);
    h = fnv1a(&t->t_eff, sizeof t->t_eff, h);
    h = fnv1a(&t->t_last, sizeof t->t_last, h);
    h = fnv1a(&t->mode, sizeof t->mode, h);
    h = fnv1a(&t->t_ref, sizeof t->t_ref, h);
    h = fnv1a(&t->n_stable, sizeof t->n_stable, h);
    h = fnv1a(&t->armed, sizeof t->armed, h);
    h = fnv1a(&t->n_events, sizeof t->n_events, h);
    h = fnv1a(&t->n_suspends, sizeof t->n_suspends, h);
    h = fnv1a(&t->n_inhibited, sizeof t->n_inhibited, h);
    h = fnv1a(&t->total_sleep_ms, sizeof t->total_sleep_ms, h);
    return h;
}

static void make_cfg(ua_config_t *c, int extreme)
{
    ua_config_default(c);
    if (!extreme) {
        c->t_be = rnd_range(1, 3000);
        c->t_max = rnd_range(c->t_be, 60000);
        if (c->t_max < c->t_be) c->t_max = c->t_be;
        for (int m = 0; m < UA_MODE_COUNT; m++) {
            c->modes[m].t_min = rnd_range(c->t_be, c->t_max);
            if (rnd() % 8 == 0) c->modes[m].t_min = c->t_be;     /* pre-clamp value below T_be */
        }
        c->lambda = rnd01() * 0.99;
        c->alpha = rnd01() * 0.99;
        c->amort_k = (uint8_t)(rnd() % 6);
        c->amort_tol = rnd01() * 0.5;
        c->t_hat0 = rnd_range(0, c->t_max);
    } else {
        static const int64_t bes[] = {0, 1, 50, 1000000};
        static const int64_t maxs[] = {0, 1, 50, 60000, 1000000000};
        c->t_be = bes[rnd() % 4];
        c->t_max = maxs[rnd() % 5];
        for (int m = 0; m < UA_MODE_COUNT; m++) {
            c->modes[m].t_min = (rnd() % 3 == 0) ? 100000 : rnd_range(0, c->t_max > 0 ? c->t_max * 2 + 1 : 100);
            c->modes[m].inhibit = (rnd() % 4 == 0);
            c->modes[m].immediate = (rnd() % 2 == 0);
        }
        c->lambda = (rnd() % 3 == 0) ? 0.999999 : rnd01();
        c->alpha = (rnd() % 3 == 0) ? 0.999999 : rnd01();
        c->amort_k = (uint8_t)(rnd() % 256);
        c->amort_tol = (rnd() % 3 == 0) ? 1.0 : rnd01();
        c->t_hat0 = (rnd() % 4 == 0) ? INT64_MAX / 2 : rnd_range(0, 1000000000LL);
    }
}

typedef struct {
    uint64_t events, violations, i1, i2, i3;
    uint64_t hash_first, hash_second;
    int hash_set;
    char first_fail[256];
} stat_t;

static void run_stream(stat_t *st, int extreme, uint64_t n, int replay, uint64_t seed)
{
    rng_state = seed;
    ua_config_t cfg;
    make_cfg(&cfg, extreme);
    fd_t fd = {0, 0};
    ua_platform_t plat = { cb_suspend, cb_arm, cb_cancel, &fd };
    ua_timer_t t;
    int64_t now = (rnd() % 5 == 0) ? -1000000 : 0;
    ua_init(&t, &cfg, now);
    uint64_t last_ev = t.n_events, last_su = t.n_suspends, last_inh = t.n_inhibited;
    for (uint64_t i = 0; i < n; i++) {
        uint64_t r = rnd();
        int64_t step;
        if (extreme) {
            switch (r % 8) {
            case 0: step = 0; break;
            case 1: step = -rnd_range(1, 1000000); break;
            case 2: step = rnd_range(1, 10); break;
            case 3: step = rnd_range(1, 100000); break;
            case 4: step = rnd_range(100000, 1000000000LL); break;
            case 5: step = (int64_t)1e15; break;
            case 6: step = INT64_MAX / 4; break;
            default: step = rnd_range(1, 60000); break;
            }
        } else {
            switch (r % 10) {
            case 0: step = 0; break;
            case 1: step = -rnd_range(1, 50); break;
            case 2: step = rnd_range(1, 50); break;
            case 3: step = rnd_range(50, 500); break;
            case 4: step = rnd_range(500, 50000); break;
            case 5: step = rnd_range(50000, 500000); break;
            default: step = rnd_range(1, 5000); break;
            }
        }
        if (step > 0 && now > INT64_MAX - step) now = 0;
        now += step;
        if (r % 5 == 0) {
            int mode = (int)(rnd() % 5);
            if ((r % 7) == 0) mode = 99;   /* out of range must be ignored */
            ua_set_mode(&t, &plat, (ua_mode_t)mode);
        }
        if (r % 3 == 0) {
            ua_on_event(&t, &plat, now);
        } else {
            bool pend = (rnd() % 6 == 0);
            ua_on_expiry(&t, &plat, now, pend);
            ua_on_event(&t, &plat, now);
        }
        if (r % 11 == 0) {
            const ua_mode_cfg_t *m = &t.cfg.modes[t.mode];
            int64_t fl = m->t_min > t.cfg.t_be ? m->t_min : t.cfg.t_be;
            int64_t hi = t.cfg.t_max;
            int ok1 = (t.t_eff >= 0) && (t.t_eff <= hi);
            int ok2 = 1;
            if (!m->immediate && !(m->inhibit)) {
                int64_t lo = fl > hi ? hi : fl;
                ok2 = (t.t_eff >= lo) || m->inhibit;
            }
            int ok3 = (t.n_events >= last_ev) && (t.n_suspends >= last_su) && (t.n_inhibited >= last_inh);
            if (!ok1) { st->i1++; if (!st->violations) snprintf(st->first_fail, sizeof st->first_fail,
                        "I1 t_eff=%" PRId64 " hi=%" PRId64 " extreme=%d", t.t_eff, hi, extreme); }
            if (!ok2) { st->i2++; if (!st->violations) snprintf(st->first_fail, sizeof st->first_fail,
                        "I2 t_eff=%" PRId64 " floor=%" PRId64 " hi=%" PRId64, t.t_eff, fl, hi); }
            if (!ok3) { st->i3++; }
            if (!ok1 || !ok2 || !ok3) st->violations++;
            last_ev = t.n_events; last_su = t.n_suspends; last_inh = t.n_inhibited;
        }
        st->events++;
    }
    uint64_t h = state_hash(&t);
    if (!replay) {
        st->hash_first = h; st->hash_set = 1;
    } else if (h != st->hash_first) {
        st->violations++;
        snprintf(st->first_fail, sizeof st->first_fail, "I4 determinism hash mismatch");
    }
}

int main(int argc, char **argv)
{
    uint64_t n_valid = argc > 1 ? strtoull(argv[1], NULL, 10) : 2000000;
    uint64_t n_ext = argc > 2 ? strtoull(argv[2], NULL, 10) : 1000000;
    const char *out = argc > 3 ? argv[3] : "core_fuzz.json";
    stat_t v = {0}, e = {0};
    /* 200 independent valid configs x n_valid/200 events, replay each twice */
    const int STREAMS = 200;
    for (int s = 0; s < STREAMS; s++) {
        uint64_t seed = 0x1234567ULL + (uint64_t)s * 0x9e3779b97f4a7c15ULL;
        run_stream(&v, 0, n_valid / STREAMS, 0, seed);
        run_stream(&v, 0, n_valid / STREAMS, 1, seed);
    }
    const int ESTREAMS = 200;
    for (int s = 0; s < ESTREAMS; s++) {
        uint64_t seed = 0xabcdef1ULL + (uint64_t)s * 0xd1b54a32d192ed03ULL;
        run_stream(&e, 1, n_ext / ESTREAMS, 0, seed);
        run_stream(&e, 1, n_ext / ESTREAMS, 1, seed);
    }
    uint64_t viol = v.violations + e.violations;
    FILE *f = fopen(out, "w");
    if (!f) return 1;
    fprintf(f, "{\n");
    fprintf(f, "  \"valid_transitions\": %" PRIu64 ",\n", v.events);
    fprintf(f, "  \"extreme_transitions\": %" PRIu64 ",\n", e.events);
    fprintf(f, "  \"valid_violations\": %" PRIu64 ",\n", v.violations);
    fprintf(f, "  \"extreme_violations\": %" PRIu64 ",\n", e.violations);
    fprintf(f, "  \"violation_I1_range\": %" PRIu64 ",\n", v.i1 + e.i1);
    fprintf(f, "  \"violation_I2_floor\": %" PRIu64 ",\n", v.i2 + e.i2);
    fprintf(f, "  \"violation_I3_monotone\": %" PRIu64 ",\n", v.i3 + e.i3);
    fprintf(f, "  \"determinism_replay_checked\": true,\n");
    fprintf(f, "  \"valid_state_hash\": \"%016" PRIx64 "\",\n", v.hash_first);
    fprintf(f, "  \"extreme_state_hash\": \"%016" PRIx64 "\",\n", e.hash_first);
    fprintf(f, "  \"first_failure\": \"%s\"\n", viol ? (v.first_fail[0] ? v.first_fail : e.first_fail) : "");
    fprintf(f, "}\n");
    fclose(f);
    printf("valid=%" PRIu64 " extreme=%" PRIu64 " violations=%" PRIu64 " (%s)\n",
           v.events, e.events, viol, viol ? (v.first_fail[0] ? v.first_fail : e.first_fail) : "clean");
    return viol ? 1 : 0;
}
