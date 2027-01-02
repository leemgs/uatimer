/*
 * harness.c - identical functional workload for the host (x86-64) and the
 * emulated Cortex-M4 (QEMU MPS2-AN386) builds of the UATimer policy core
 * (src/uatimer.c) and the tickless-idle + radio-tail RTOS port
 * (src/rtos_port.c).
 *
 * The harness emits one deterministic text line per step (threshold, deadline,
 * armed flag, mode, estimate as raw IEEE-754 bits, counters, hook call counts,
 * suspend return value, radio-tail flag) between the markers BEGIN-TRACE and
 * END-TRACE, followed by a FNV-1a digest over every emitted byte.  The two
 * builds must produce byte-identical output; tools/arm_qemu_verify.py checks
 * this line by line.
 *
 * The workload runs twice: a quiet pass (no output) that measures the stack
 * high-water mark of the policy event path below the workload frame with an
 * 0xA5 paint pattern, and a printing pass that emits the trace.  Both passes
 * reset the PRNG so they execute the same call sequence.
 *
 * No libc is required: formatting is done by the small helpers below so the
 * bare-metal Cortex-M4 image can link with -nostdlib + libgcc only.
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#include "uatimer.h"
#include "rtos_port.h"
#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>

#ifdef ARM_TARGET
extern void sh_write0(const char *s);
#else
#include <stdio.h>
#endif

/* ---------------- output with digest ------------------------------------- */
static uint64_t g_hash = 1469598103934665603ULL;
#ifdef ARM_TARGET
static char g_buf[512];
static int g_n;
static void out_flush(void)
{
    if (g_n) { g_buf[g_n] = 0; sh_write0(g_buf); g_n = 0; }
}
static void out_char(char c)
{
    g_buf[g_n++] = c;
    if (c == '\n' || g_n >= (int)sizeof(g_buf) - 1) out_flush();
}
#else
static void out_char(char c) { putchar(c); }
static void out_flush(void) { fflush(stdout); }
#endif

static void out_str(const char *s)
{
    while (*s) {
        out_char(*s);
        g_hash ^= (unsigned char)*s;
        g_hash *= 1099511628211ULL;
        s++;
    }
}
static void out_u64(uint64_t v)
{
    char tmp[24];
    int n = 0;
    if (v == 0) { out_char('0'); g_hash ^= '0'; g_hash *= 1099511628211ULL; return; }
    while (v) { tmp[n++] = (char)('0' + (v % 10)); v /= 10; }
    for (int i = n - 1; i >= 0; i--) {
        out_char(tmp[i]);
        g_hash ^= (unsigned char)tmp[i];
        g_hash *= 1099511628211ULL;
    }
}
static void out_i64(int64_t v)
{
    if (v < 0) { out_char('-'); g_hash ^= '-'; g_hash *= 1099511628211ULL;
                 out_u64((uint64_t)(-(v + 1)) + 1ULL); }
    else out_u64((uint64_t)v);
}
static void out_hex64(uint64_t v)
{
    static const char *hx = "0123456789abcdef";
    for (int i = 15; i >= 0; i--) {
        char c = hx[(v >> (i * 4)) & 0xF];
        out_char(c);
        g_hash ^= (unsigned char)c;
        g_hash *= 1099511628211ULL;
    }
}
static uint64_t dbl_bits(double d)
{
    union { double d; uint64_t u; } u;
    u.d = d;
    return u.u;
}

/* ---------------- fake BSP hooks / platform ------------------------------- */
typedef struct {
    int arm_calls;
    int cancel_calls;
    int suspend_calls;
    ua_ms_t last_deadline;
    ua_ms_t sleep_ms;          /* low-power duration reported by the BSP */
} fake_hw_t;

static void f_arm(void *h, ua_ms_t dl)
{
    fake_hw_t *f = (fake_hw_t *)h;
    f->arm_calls++;
    f->last_deadline = dl;
}
static void f_cancel(void *h) { ((fake_hw_t *)h)->cancel_calls++; }
static ua_ms_t f_sleep(void *h)
{
    fake_hw_t *f = (fake_hw_t *)h;
    f->suspend_calls++;
    return f->sleep_ms;
}
static void t_arm(void *ctx, ua_ms_t dl)
{
    const ua_hw_hooks_t *hw = (const ua_hw_hooks_t *)ctx;
    hw->hw_timer_arm(hw->hw, dl);
}
static void t_cancel(void *ctx)
{
    const ua_hw_hooks_t *hw = (const ua_hw_hooks_t *)ctx;
    hw->hw_timer_cancel(hw->hw);
}
static ua_ms_t t_sleep(void *ctx)
{
    const ua_hw_hooks_t *hw = (const ua_hw_hooks_t *)ctx;
    return hw->hw_enter_low_power(hw->hw);
}

/* deterministic 64-bit LCG (same sequence on both targets) */
static uint64_t g_rng;
static uint64_t rnd(void)
{
    g_rng = g_rng * 6364136223846793005ULL + 1442695040888963407ULL;
    return g_rng >> 16;
}

static void make_config(ua_config_t *cfg)
{
    ua_config_default(cfg);
    cfg->t_be = 226;
    cfg->t_max = 30000;
    cfg->amort_k = 3;          /* period-amortised duty floor enabled */
    cfg->amort_tol = 0.1;
    for (int m = 0; m < UA_MODE_COUNT; m++)
        cfg->modes[m].t_min = (m == UA_MODE_LATENCY) ? 100 : 50;
}

#define NSTEPS 400
#define PAINT_BYTES 2048u
#define PAINT_PATTERN 0xA5A5A5A5u

/* One workload pass.  quiet=1: no output, returns the stack high-water mark
 * (bytes below the workload frame touched during the pass). */
static __attribute__((noinline)) uint32_t run_workload(int quiet)
{
    ua_config_t cfg;
    ua_radio_tail_t tail;
    fake_hw_t f;
    ua_timer_t t;
    ua_ms_t clock, tail_end;
    int cur_mode;

    uintptr_t sp_now = 0;
    uint32_t *paint_base = NULL, *paint_top = NULL;
#ifdef ARM_TARGET
    if (quiet) {
        __asm__ volatile("mov %0, sp" : "=r"(sp_now));
        uintptr_t top = sp_now & ~(uintptr_t)7u;
        paint_top = (uint32_t *)top;
        paint_base = (uint32_t *)(top - PAINT_BYTES);
        for (uint32_t *p = paint_base; p < paint_top; p++) *p = PAINT_PATTERN;
    }
#else
    (void)sp_now; (void)paint_base; (void)paint_top;
#endif

    make_config(&cfg);
    tail.e_tail_mj = 8.0;
    tail.tail_ms = 300.0;
    tail.radio_busy = 0;
    ua_apply_radio_tail(&cfg, 37.0757, 3.8, 8.0, 120.0, &tail);

    f.arm_calls = f.cancel_calls = f.suspend_calls = 0;
    f.last_deadline = 0;
    f.sleep_ms = 250;
    ua_hw_hooks_t hw = { f_arm, f_cancel, f_sleep, NULL, &f };
    ua_platform_t plat = { t_sleep, t_arm, t_cancel, &hw };

    ua_init(&t, &cfg, 0);
    clock = 0;
    tail_end = -1;
    cur_mode = -1;
    g_rng = 0x9E3779B97F4A7C15ULL;

    for (int i = 0; i < NSTEPS; i++) {
        /* mode schedule: blocks of 25 steps cycling through the four modes */
        int want = (i / 25) % UA_MODE_COUNT;
        if (want != cur_mode) {
            cur_mode = want;
            ua_set_mode(&t, &plat, (ua_mode_t)cur_mode);
        }
        uint64_t r = rnd();
        ua_ms_t gap;
        if (cur_mode == UA_MODE_DUTY && (i % 40) < 14) {
            int jit = (int)(rnd() % 201) - 100;          /* periodic +/-100 ms */
            gap = 10000 + jit;
        } else if ((r % 100) < 8) {
            gap = 0;                                      /* repeated timestamp */
        } else if ((r % 100) < 14) {
            gap = 500000 + (ua_ms_t)(rnd() % 1000000);    /* long idle */
        } else {
            gap = 100 + (ua_ms_t)(rnd() % 30000);
        }
        if (gap > 0) clock += gap;

        /* the BSP clears the radio-busy flag when the tail has elapsed */
        if (tail.radio_busy && clock >= tail_end) tail.radio_busy = 0;

        ua_on_event(&t, &plat, clock);

        ua_ms_t exp_now = clock + (t.armed ? t.t_eff : 1);
        int did = ua_rtos_idle_step(&t, &hw, &tail, exp_now);
        if (did) tail_end = exp_now + (ua_ms_t)tail.tail_ms;

        if (!quiet) {
            out_str("STEP "); out_u64((uint64_t)i);
            out_str(" m="); out_i64((int64_t)cur_mode);
            out_str(" clk="); out_i64(clock);
            out_str(" gap="); out_i64(gap);
            out_str(" teff="); out_i64(t.t_eff);
            out_str(" tlast="); out_i64(t.t_last);
            out_str(" armed="); out_u64(t.armed ? 1 : 0);
            out_str(" nst="); out_u64(t.n_stable);
            out_str(" hat="); out_hex64(dbl_bits(t.t_hat));
            out_str(" nev="); out_u64(t.n_events);
            out_str(" nsus="); out_u64(t.n_suspends);
            out_str(" ninh="); out_u64(t.n_inhibited);
            out_str(" sleep="); out_i64(t.total_sleep_ms);
            out_str(" arm="); out_u64((uint64_t)f.arm_calls);
            out_str(" can="); out_u64((uint64_t)f.cancel_calls);
            out_str(" sus="); out_u64((uint64_t)f.suspend_calls);
            out_str(" dl="); out_i64(f.last_deadline);
            out_str(" did="); out_u64((uint64_t)did);
            out_str(" rb="); out_u64(tail.radio_busy ? 1 : 0);
            out_str(" tbe="); out_i64(ua_effective_threshold(&t));
            out_str("\n");
        }
    }

    uint32_t watermark = 0;
    if (quiet) {
        uint32_t *p = paint_base;
        while (p < paint_top && *p == PAINT_PATTERN) p++;
        watermark = (uint32_t)((uintptr_t)paint_top - (uintptr_t)p);
    }

    if (!quiet) {
        out_str("FINAL nev="); out_u64(t.n_events);
        out_str(" nsus="); out_u64(t.n_suspends);
        out_str(" ninh="); out_u64(t.n_inhibited);
        out_str(" sleep="); out_i64(t.total_sleep_ms);
        out_str(" arm="); out_u64((uint64_t)f.arm_calls);
        out_str(" can="); out_u64((uint64_t)f.cancel_calls);
        out_str(" sus="); out_u64((uint64_t)f.suspend_calls);
        out_str(" hat="); out_hex64(dbl_bits(t.t_hat));
        out_str("\nEND-TRACE\n");
    }
    return watermark;
}

int main(void)
{
    out_str("UATIMER-ARM-HARNESS v1\n");
    out_str("BEGIN-TRACE\n");

    /* 1. Radio-tail break-even scalars (same values as tools/rtos_port_test.c) */
    double t0 = ua_tail_adjusted_t_be(37.0757, 3.8, 8.0, 120.0, 0.0);
    double t1 = ua_tail_adjusted_t_be(37.0757, 3.8, 8.0, 120.0, 8.0);
    double t4 = ua_tail_adjusted_t_be(37.0757, 3.8, 8.0, 120.0, 32.0);
    double ts = ua_tail_adjusted_t_be(125.0521, 3.8, 8.0, 120.0, 0.0);
    out_str("SCALAR t0="); out_hex64(dbl_bits(t0));
    out_str(" t1="); out_hex64(dbl_bits(t1));
    out_str(" t4="); out_hex64(dbl_bits(t4));
    out_str(" ts="); out_hex64(dbl_bits(ts));
    out_str(" c0="); out_u64((t0 - 226.712 < 0.01 && 226.712 - t0 < 0.01) ? 1 : 0);
    out_str(" c1="); out_u64((t1 - 467.13 < 0.1 && 467.13 - t1 < 0.1) ? 1 : 0);
    out_str(" c4="); out_u64(t4 > t1 ? 1 : 0);
    out_str(" cs="); out_u64((ts - 120.0 < 1e-9 && 120.0 - ts < 1e-9) ? 1 : 0);
    out_str("\n");

    /* 2. Configuration + radio-tail floor */
    ua_config_t cfg;
    make_config(&cfg);
    ua_radio_tail_t tail = { 8.0, 300.0, 0 };
    ua_ms_t fl = ua_apply_radio_tail(&cfg, 37.0757, 3.8, 8.0, 120.0, &tail);
    out_str("FLOOR ms="); out_i64(fl);
    out_str(" t_be="); out_i64(cfg.t_be);
    out_str(" t_min=");
    for (int m = 0; m < UA_MODE_COUNT; m++) { out_i64(cfg.modes[m].t_min); out_char(' '); }
    out_str("hat0_bits="); out_hex64(dbl_bits(cfg.lambda * (double)cfg.t_hat0));
    out_str("\n");

    /* 3. Quiet pass: stack high-water mark of the policy event path */
    uint32_t wm = run_workload(1);
    /* 4. Printing pass: deterministic trace */
    run_workload(0);

    out_str("DIGEST ");
    out_hex64(g_hash);           /* hash covers every byte before this line */
    out_str("\n");
    /* target-dependent stack high-water mark, printed after the digest so the
     * digest itself is identical for the host and Cortex-M4 builds */
    out_str("POLICY_STACK_WATERMARK bytes=");
    out_u64((uint64_t)wm);
    out_str(" painted=");
    out_u64(PAINT_BYTES);
    out_str("\n");
    out_flush();
    return 0;
}
