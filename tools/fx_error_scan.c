/*
 * fx_error_scan.c - exhaustive check of the fixed-point threshold against the
 * double-precision policy core over every Q20.12 estimate in the unclipped
 * range, for the shipped mode coefficients.
 *
 * The fixed-point RTL/twin computes (Q20.12 hat_q, Q0.16 rho_q, T_max ms):
 *     sq12   = (rho_q * hat_q + 32768) >> 16
 *     sint   = (sq12 + 2048) >> 12
 *     scaled = min(sint, T_max)
 * The double core computes floor(rho * (hat_q/4096) + 0.5) clipped to T_max
 * with rho = 7/10 (energy), 1 (balanced), 13/10 (latency), 0 (duty).  Using
 * exact integer arithmetic for the double core:
 *     rho = 7/10  -> floor((7*h + 20480) / 40960)
 *     rho = 1     -> floor((h + 2048) / 4096)
 *     rho = 13/10 -> floor((13*h + 20480) / 40960)
 * we scan every h from 0 up to the point where both expressions clip to T_max.
 *
 * Output: one line per mode (CSV) on stdout.
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stdio.h>

int main(void)
{
    const int64_t TMAX = 30000;
    const uint32_t rq[4] = {45875u, 65536u, 85197u, 0u};
    const char *names[4] = {"energy", "balanced", "latency", "duty"};
    uint64_t total = 0;

    printf("mode,rho_q,h_max,states_scanned,mismatches,max_abs_diff_ms,first_mismatch_h,last_mismatch_h\n");
    for (int m = 0; m < 4; m++) {
        uint64_t hmax;
        if (m == 0) hmax = ((uint64_t)(TMAX * 10 / 7) + 2) * 4096;
        else if (m == 2) hmax = ((uint64_t)(TMAX * 10 / 13) + 2) * 4096;
        else hmax = ((uint64_t)(TMAX + 2)) * 4096;
        uint64_t ndiff = 0, first = 0, last = 0;
        int64_t maxdiff = 0;
        for (uint64_t h = 0; h <= hmax; h++) {
            uint64_t prod = (uint64_t)rq[m] * h;
            uint64_t sq12 = (prod + 32768u) >> 16;
            uint64_t sint = (sq12 + 2048u) >> 12;
            int64_t fx = (sint >= (uint64_t)TMAX) ? TMAX : (int64_t)sint;
            int64_t dbl;
            if (m == 0) dbl = (int64_t)((7 * h + 20480ull) / 40960ull);
            else if (m == 1) dbl = (int64_t)((h + 2048ull) / 4096ull);
            else if (m == 2) dbl = (int64_t)((13 * h + 20480ull) / 40960ull);
            else dbl = 0;
            if (dbl > TMAX) dbl = TMAX;
            int64_t d = fx - dbl;
            if (d < 0) d = -d;
            if (d != 0) {
                ndiff++;
                if (first == 0) first = h;
                last = h;
                if (d > maxdiff) maxdiff = d;
            }
        }
        total += hmax + 1;
        printf("%s,%u,%llu,%llu,%llu,%lld,%llu,%llu\n", names[m], rq[m],
               (unsigned long long)hmax, (unsigned long long)(hmax + 1),
               (unsigned long long)ndiff, (long long)maxdiff,
               (unsigned long long)first, (unsigned long long)last);
    }
    fprintf(stderr, "total_states_scanned=%llu\n", (unsigned long long)total);
    return 0;
}
