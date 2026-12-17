/*
 * overhead.c - Policy overhead measured on the build host.
 *
 * The manuscript claims that the policy layer is "lightweight". This program
 * replaces that adjective with three numbers that can be reproduced from the
 * released sources:
 *
 *   1. the resident state of the policy core   (sizeof of the structs)
 *   2. the per-event cost of the policy        (host CPU, ns per event)
 *   3. the per-event cost of the LR baseline   (same loop, same host)
 *
 * It measures the compiled code only: no device, no power meter, no MCU. The
 * timing loop runs the policy with the platform callbacks left NULL, so it
 * times the policy arithmetic and not the kernel's suspend path; that is the
 * quantity the "constant number of scalar operations per event" claim is
 * about. The loop's own overhead is measured the same way and reported, so a
 * reader can subtract it.
 *
 * Usage
 *   overhead [rounds] [events-per-round]
 *   output: "name,value,unit" CSV lines on stdout
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#define _POSIX_C_SOURCE 200809L   /* clock_gettime with -std=c11 */
#include "uatimer.h"
#include "lr_baseline.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static double now_ns(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec * 1e9 + (double)ts.tv_nsec;
}

static int cmp_double(const void *a, const void *b)
{
    double x = *(const double *)a, y = *(const double *)b;
    return (x > y) - (x < y);
}

/* Median of the per-round measurements (a host is noisy; the median is what we
 * report and the minimum is printed as the best case). */
static void report(const char *name, double *v, int n, const char *unit)
{
    qsort(v, (size_t)n, sizeof(v[0]), cmp_double);
    printf("%s,%.3f,%s\n", name, v[n / 2], unit);
    printf("%s_min,%.3f,%s\n", name, v[0], unit);
}

int main(int argc, char **argv)
{
    int rounds = (argc > 1) ? atoi(argv[1]) : 9;
    long events = (argc > 2) ? atol(argv[2]) : 2000000L;
    if (rounds < 1) rounds = 1;
    if (events < 1000) events = 1000;

    printf("name,value,unit\n");

    /* ---- 1. resident state ------------------------------------------- */
    printf("sizeof_ua_mode_cfg_t,%zu,B\n", sizeof(ua_mode_cfg_t));
    printf("sizeof_ua_config_t,%zu,B\n", sizeof(ua_config_t));
    printf("sizeof_ua_platform_t,%zu,B\n", sizeof(ua_platform_t));
    printf("sizeof_ua_timer_t,%zu,B\n", sizeof(ua_timer_t));
    printf("sizeof_lr_predictor_t,%zu,B\n", sizeof(lr_predictor_t));
    printf("sizeof_double,%zu,B\n", sizeof(double));
    printf("sizeof_ua_ms_t,%zu,B\n", sizeof(ua_ms_t));

    /* ---- 2. per-event cost ------------------------------------------- */
    ua_config_t cfg;
    ua_config_default(&cfg);
    cfg.t_be = 226; cfg.t_max = 30000; cfg.t_hat0 = 1000;

    ua_platform_t plat;
    memset(&plat, 0, sizeof(plat));   /* no callbacks: time the arithmetic */

    double *t_ua = calloc((size_t)rounds, sizeof(double));
    double *t_lr = calloc((size_t)rounds, sizeof(double));
    double *t_loop = calloc((size_t)rounds, sizeof(double));
    double *t_mode = calloc((size_t)rounds, sizeof(double));
    if (!t_ua || !t_lr || !t_loop || !t_mode) return 1;

    /* Two inter-event intervals alternate, as in a burst/pause stream, so the
     * estimate keeps moving instead of converging to a constant. */
    const ua_ms_t gaps[2] = {120, 4000};

    for (int r = 0; r < rounds; r++) {
        volatile ua_ms_t sink = 0;

        /* empty loop: the bound on what the loop itself costs */
        double t0 = now_ns();
        ua_ms_t clock = 0;
        for (long i = 0; i < events; i++) { clock += gaps[i & 1]; sink += clock & 1; }
        t_loop[r] = (now_ns() - t0) / (double)events;

        /* UATimer: one event (estimate update + re-arm) and one threshold read */
        ua_timer_t t;
        ua_init(&t, &cfg, 0);
        clock = 0;
        t0 = now_ns();
        for (long i = 0; i < events; i++) {
            clock += gaps[i & 1];
            ua_on_event(&t, &plat, clock);
            sink += ua_effective_threshold(&t) & 1;
        }
        t_ua[r] = (now_ns() - t0) / (double)events - t_loop[r];

        /* Context switch: one mode change per event is a gross overestimate of
         * how often the rule table runs, so it is reported per 1000 changes. */
        t0 = now_ns();
        for (long i = 0; i < events; i++) {
            ua_set_mode(&t, &plat, (ua_mode_t)(i & 3));
            sink += t.t_eff & 1;
        }
        t_mode[r] = (now_ns() - t0) / (double)events - t_loop[r];

        /* LR baseline: predict then observe, the whole per-event work */
        lr_predictor_t p;
        lr_init(&p, NULL);
        t0 = now_ns();
        for (long i = 0; i < events; i++) {
            double pred = lr_predict(&p);
            lr_observe(&p, (double)gaps[i & 1]);
            sink += (ua_ms_t)pred & 1;
        }
        t_lr[r] = (now_ns() - t0) / (double)events - t_loop[r];

        if (sink == 42) printf("sink,%lld,B\n", (long long)sink);  /* keep it live */
    }

    report("ns_per_event_uatimer", t_ua, rounds, "ns");
    report("ns_per_event_lr_baseline", t_lr, rounds, "ns");
    report("ns_per_mode_change", t_mode, rounds, "ns");
    report("ns_per_empty_loop_event", t_loop, rounds, "ns");
    printf("rounds,%d,count\n", rounds);
    printf("events_per_round,%ld,count\n", events);

    free(t_ua); free(t_lr); free(t_loop); free(t_mode);
    return 0;
}
