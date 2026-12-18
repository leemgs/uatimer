/*
 * test_uatimer.c - Unit tests for the UATimer policy core.
 *
 * Verifies the properties the manuscript states: EWMA convergence
 * (Eq. 3), mode ordering (Proposition 1), the break-even floor (Eq. 2),
 * the latency-critical inhibit, and the rho_m = 0 duty-cycled mode.
 * Exits non-zero on any failure.
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#include "uatimer.h"
#include <stdio.h>
#include <math.h>
#include <stdlib.h>

/* The platform suspend primitive used by the duty-mode test: it reports the
 * sleep duration the caller staged in sleep_left. */
static ua_ms_t test_suspend(void *ctx) { return *(ua_ms_t *)ctx; }

static int failures = 0;
#define CHECK(cond, msg) do { \
    if (!(cond)) { printf("FAIL: %s\n", msg); failures++; } \
    else         { printf("ok:   %s\n", msg); } } while (0)

int main(void)
{
    ua_config_t cfg;
    ua_config_default(&cfg);
    cfg.lambda = 0.5; cfg.alpha = 0.5; cfg.t_be = 50;
    cfg.t_max = 100000; cfg.t_hat0 = 0;
    for (int m = 0; m < UA_MODE_COUNT; m++) cfg.modes[m].t_min = 50;

    ua_platform_t plat = { NULL, NULL, NULL, NULL };

    /* 1. EWMA convergence: with constant idle t*, t_hat -> t* geometrically. */
    {
        ua_timer_t t; ua_init(&t, &cfg, 0);
        ua_ms_t star = 4000, clk = 0;
        for (int i = 0; i < 40; i++) { clk += star; ua_on_event(&t, &plat, clk); }
        CHECK(fabs(t.t_hat - (double)star) < 1.0, "EWMA converges to t* (Eq. 3)");
    }

    /* 2. Mode ordering: rho_energy < rho_balanced < rho_latency (Prop. 1). */
    {
        double re = ua_mode_scale(&cfg, UA_MODE_ENERGY);
        double rb = ua_mode_scale(&cfg, UA_MODE_BALANCED);
        double rl = ua_mode_scale(&cfg, UA_MODE_LATENCY);
        CHECK(re < rb && rb < rl, "mode scale is monotone in delay weight");
        CHECK(fabs(rb - 1.0) < 1e-9, "balanced mode has rho = 1");
    }

    /* 3. Effective threshold respects the break-even floor (Eq. 2). */
    {
        ua_config_t c2 = cfg; c2.t_be = 200;
        for (int m = 0; m < UA_MODE_COUNT; m++) c2.modes[m].t_min = 10; /* below t_be */
        ua_timer_t t; ua_init(&t, &c2, 0);
        ua_ms_t clk = 0;
        for (int i = 0; i < 20; i++) { clk += 30; ua_on_event(&t, &plat, clk); }
        ua_set_mode(&t, &plat, UA_MODE_ENERGY);
        CHECK(ua_effective_threshold(&t) >= c2.t_be,
              "threshold never drops below break-even time");
    }

    /* 4. Latency-critical mode inhibits suspension. */
    {
        ua_timer_t t; ua_init(&t, &cfg, 0);
        ua_set_mode(&t, &plat, UA_MODE_LATENCY);
        bool slept = ua_on_expiry(&t, &plat, 10000, /*has_pending=*/false);
        CHECK(!slept, "latency-critical mode suppresses suspend");
    }

    /* 5. Ordering carries to thresholds on the same estimate. */
    {
        ua_timer_t t; ua_init(&t, &cfg, 0);
        ua_ms_t clk = 0;
        for (int i = 0; i < 30; i++) { clk += 5000; ua_on_event(&t, &plat, clk); }
        ua_set_mode(&t, &plat, UA_MODE_ENERGY);   ua_ms_t te = ua_effective_threshold(&t);
        ua_set_mode(&t, &plat, UA_MODE_BALANCED); ua_ms_t tb = ua_effective_threshold(&t);
        ua_set_mode(&t, &plat, UA_MODE_LATENCY);  ua_ms_t tl = ua_effective_threshold(&t);
        CHECK(te <= tb && tb <= tl, "threshold nondecreasing with delay weight");
    }

    /* 6. Duty-cycled mode: rho_m = 0, so the threshold is the floor whatever
     * the estimate is, and it never falls below the break-even time. */
    {
        ua_config_t c3 = cfg; c3.t_be = 200;
        for (int m = 0; m < UA_MODE_COUNT; m++) c3.modes[m].t_min = 200;
        ua_timer_t t; ua_init(&t, &c3, 0);
        ua_set_mode(&t, &plat, UA_MODE_DUTY);
        CHECK(ua_mode_scale(&c3, UA_MODE_DUTY) == 0.0,
              "duty-cycled mode has rho_m = 0");
        CHECK(ua_effective_threshold(&t) == 200,
              "duty-cycled threshold equals the floor at t_hat0");
        ua_ms_t clk = 0;
        for (int i = 0; i < 40; i++) { clk += 10000; ua_on_event(&t, &plat, clk); }
        CHECK(fabs(t.t_hat - 10000.0) < 10.0 && ua_effective_threshold(&t) == 200,
              "duty-cycled threshold ignores a 10 s estimate (rho_m = 0)");
        /* with the floor configured below T_be, the break-even floor still wins */
        ua_config_t c4 = c3;
        for (int m = 0; m < UA_MODE_COUNT; m++) c4.modes[m].t_min = 10;
        ua_timer_t t4; ua_init(&t4, &c4, 0);
        ua_set_mode(&t4, &plat, UA_MODE_DUTY);
        CHECK(ua_effective_threshold(&t4) >= c4.t_be,
              "duty-cycled threshold never drops below break-even time");
    }

    /* 7. Duty-cycled mode suspends on every gap longer than the floor, and each
     * transition is profitable for a periodic 10 s stream. */
    {
        ua_config_t c5 = cfg; c5.t_be = 2; c5.t_max = 60000;
        for (int m = 0; m < UA_MODE_COUNT; m++) c5.modes[m].t_min = 2;
        ua_timer_t t; ua_init(&t, &c5, 0);
        ua_set_mode(&t, &plat, UA_MODE_DUTY);
        ua_ms_t clk = 0, slept_ms = 0;
        ua_ms_t sleep_left = 0;
        ua_platform_t sp = { test_suspend, NULL, NULL, &sleep_left };
        int suspends = 0;
        for (int i = 0; i < 10; i++) {
            clk += 10000;
            sleep_left = 10000 - ua_effective_threshold(&t);
            if (ua_on_expiry(&t, &sp, clk - sleep_left, false)) {
                suspends++;
                slept_ms += sleep_left;
            }
            ua_on_event(&t, &sp, clk);
        }
        CHECK(suspends == 10, "duty-cycled mode suspends on every 10 s period");
        CHECK(slept_ms >= 10 * 9900,
              "duty-cycled mode sleeps almost the whole period");
    }

    /* 8. The upper bound clips the threshold whatever the estimate is. */
    {
        ua_config_t c6 = cfg; c6.t_max = 5000;
        ua_timer_t t; ua_init(&t, &c6, 0);
        ua_ms_t clk = 0;
        for (int i = 0; i < 60; i++) { clk += 60000; ua_on_event(&t, &plat, clk); }
        CHECK(t.t_hat > 59000.0 && ua_effective_threshold(&t) == 5000,
              "threshold is clipped at T_max (Eq. 7)");
    }

    /* 9. lambda = 0 makes the estimate the last observed interval, the
     * adaptation-speed limit of Eq. 3. */
    {
        ua_config_t c7 = cfg; c7.lambda = 0.0;
        ua_timer_t t; ua_init(&t, &c7, 0);
        ua_on_event(&t, &plat, 1200);
        ua_on_event(&t, &plat, 1200 + 3700);
        CHECK(fabs(t.t_hat - 3700.0) < 1e-9,
              "lambda = 0 tracks the most recent idle interval exactly");
    }

    /* 10. At alpha = 1 the mode scale stays inside [0, 1+0.6] and the duty mode
     * stays at rho_m = 0, so Eq. 6 has no negative multiplier. */
    {
        ua_config_t c8 = cfg; c8.alpha = 1.0;
        double re = ua_mode_scale(&c8, UA_MODE_ENERGY);
        double rl = ua_mode_scale(&c8, UA_MODE_LATENCY);
        double rd = ua_mode_scale(&c8, UA_MODE_DUTY);
        CHECK(re >= 0.0 && fabs(re - 0.4) < 1e-9 && fabs(rl - 1.6) < 1e-9 && rd == 0.0,
              "alpha = 1 keeps the mode scale non-negative (Eq. 6)");
    }

    /* 11. Period-amortized floor (duty-cycled mode only): the floor drops to 0
     * after amort_k agreeing intervals that clear T_be, and one violating
     * interval restores T_be at once. Disabled (amort_k = 0), T_be always holds. */
    {
        ua_config_t c9 = cfg; c9.t_be = 2; c9.t_max = 60000;
        for (int m = 0; m < UA_MODE_COUNT; m++) c9.modes[m].t_min = 2;
        c9.amort_k = 3; c9.amort_tol = 0.1;
        ua_timer_t t; ua_init(&t, &c9, 0);
        ua_set_mode(&t, &plat, UA_MODE_DUTY);
        ua_ms_t clk = 0;
        for (int i = 0; i < 3; i++) { clk += 10000; ua_on_event(&t, &plat, clk); }
        CHECK(ua_effective_threshold(&t) == 2, "amortized floor waits for amort_k agreeing intervals");
        clk += 10100; ua_on_event(&t, &plat, clk);
        clk += 9900;  ua_on_event(&t, &plat, clk);
        CHECK(ua_effective_threshold(&t) == 0, "amortized floor reaches 0 on a verified period");
        clk += 1;     ua_on_event(&t, &plat, clk);   /* violating 1 ms interval */
        CHECK(ua_effective_threshold(&t) == 2, "one violating interval restores the T_be floor");
        ua_set_mode(&t, &plat, UA_MODE_BALANCED);
        for (int i = 0; i < 6; i++) { clk += 10000; ua_on_event(&t, &plat, clk); }
        CHECK(ua_effective_threshold(&t) >= c9.t_be, "amortization never applies outside the duty mode");
        ua_config_t c10 = c9; c10.amort_k = 0;
        ua_timer_t t2; ua_init(&t2, &c10, 0);
        ua_set_mode(&t2, &plat, UA_MODE_DUTY);
        clk = 0;
        for (int i = 0; i < 8; i++) { clk += 10000; ua_on_event(&t2, &plat, clk); }
        CHECK(ua_effective_threshold(&t2) == 2, "amort_k = 0 keeps the floor T_be");
    }

    printf("\n%s (%d failure%s)\n", failures ? "TESTS FAILED" : "ALL TESTS PASSED",
           failures, failures == 1 ? "" : "s");
    return failures ? 1 : 0;
}
