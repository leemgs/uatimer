/* rtos_port_test.c - host self-test of the tickless-idle + radio-tail wrapper.
 * Built and run by tests/test_rtos_port.py. */
#include "rtos_port.h"
#define CK(c) do { if (!(c)) { fprintf(stderr, "FAIL %s:%d %s\n", __FILE__, __LINE__, #c); return 1; } } while (0)
#include <math.h>
#include <stdio.h>
#include <string.h>

typedef struct {
    int arm_calls, cancel_calls, suspend_calls;
    ua_ms_t now;
    ua_ms_t last_deadline;
    ua_ms_t sleep_ms;
} fake_hw_t;

static void f_arm(void *h, ua_ms_t dl) { fake_hw_t *f = h; f->arm_calls++; f->last_deadline = dl; }
static void f_cancel(void *h) { fake_hw_t *f = h; f->cancel_calls++; }
static ua_ms_t f_sleep(void *h) { fake_hw_t *f = h; f->suspend_calls++; return f->sleep_ms; }
static void t_arm(void *ctx, ua_ms_t dl) { const ua_hw_hooks_t *hw = ctx; hw->hw_timer_arm(hw->hw, dl); }
static void t_cancel(void *ctx) { const ua_hw_hooks_t *hw = ctx; hw->hw_timer_cancel(hw->hw); }
static ua_ms_t t_sleep(void *ctx) { const ua_hw_hooks_t *hw = ctx; return hw->hw_enter_low_power(hw->hw); }

int main(void)
{
    /* Eq. (1) with the tail folded into E_tr: web platform scalars */
    double t0 = ua_tail_adjusted_t_be(37.0757, 3.8, 8.0, 120.0, 0.0);
    double t1 = ua_tail_adjusted_t_be(37.0757, 3.8, 8.0, 120.0, 8.0);
    double t4 = ua_tail_adjusted_t_be(37.0757, 3.8, 8.0, 120.0, 32.0);
    CK(fabs(t0 - 226.712) < 0.01);
    CK(fabs(t1 - 467.13) < 0.1);
    CK(t4 > t1);
    /* saturation at tau_tr when the transition is nearly free */
    double ts = ua_tail_adjusted_t_be(125.0521, 3.8, 8.0, 120.0, 0.0);
    CK(fabs(ts - 120.0) < 1e-9);

    ua_config_t cfg;
    ua_config_default(&cfg);
    cfg.t_be = 226; cfg.t_max = 30000;
    for (int m = 0; m < UA_MODE_COUNT; m++) cfg.modes[m].t_min = (m == UA_MODE_LATENCY) ? 100 : 50;
    ua_radio_tail_t tail = { 8.0, 300.0, 0 };
    ua_ms_t fl = ua_apply_radio_tail(&cfg, 37.0757, 3.8, 8.0, 120.0, &tail);
    CK(fl == 468);
    CK(cfg.t_be == 468);
    for (int m = 0; m < UA_MODE_COUNT; m++) CK(cfg.modes[m].t_min >= 468);

    fake_hw_t f = {0};
    ua_hw_hooks_t hw = { f_arm, f_cancel, f_sleep, NULL, &f };
    ua_platform_t plat = { t_sleep, t_arm, t_cancel, &hw };
    ua_timer_t t;
    ua_init(&t, &cfg, 0);
    /* one event at t=0 arms the timer at T_eff = 1000 (t_hat0) */
    ua_on_event(&t, &plat, 1000);
    CK(f.arm_calls >= 1);
    /* expiry while the radio tail is active must be vetoed */
    tail.radio_busy = 1;
    CK(ua_rtos_idle_step(&t, &hw, &tail, 5000) == 0);
    CK(f.suspend_calls == 0);
    /* expiry with an idle radio suspends once */
    tail.radio_busy = 0;
    tail.tail_ms = 300.0;
    CK(ua_rtos_idle_step(&t, &hw, &tail, 5000) == 1);
    CK(f.suspend_calls == 1);
    CK(tail.radio_busy == 1);          /* the BSP clears it when the tail ends */
    printf("rtos_port ok: T_be(0)=%.2f T_be(E_tr)=%.2f T_be(4E_tr)=%.2f floor=%lld\n",
           t0, t1, t4, (long long)fl);
    return 0;
}
