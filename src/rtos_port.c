/*
 * rtos_port.c - reference tickless-idle + radio-tail wrapper for UATimer.
 * Host-compilable (no RTOS headers): the board support package passes the
 * hardware hooks in ua_hw_hooks_t.  See include/rtos_port.h.
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#include "rtos_port.h"

static void hook_arm(void *ctx, ua_ms_t dl_ms)
{
    const ua_hw_hooks_t *hw = (const ua_hw_hooks_t *)ctx;
    if (hw && hw->hw_timer_arm) hw->hw_timer_arm(hw->hw, dl_ms);
}

static void hook_cancel(void *ctx)
{
    const ua_hw_hooks_t *hw = (const ua_hw_hooks_t *)ctx;
    if (hw && hw->hw_timer_cancel) hw->hw_timer_cancel(hw->hw);
}

static ua_ms_t hook_suspend(void *ctx)
{
    const ua_hw_hooks_t *hw = (const ua_hw_hooks_t *)ctx;
    if (hw && hw->hw_enter_low_power) return hw->hw_enter_low_power(hw->hw);
    return 0;
}

double ua_tail_adjusted_t_be(double p_idle_mw, double p_sleep_mw,
                             double e_tr_mj, double tau_tr_ms, double e_tail_mj)
{
    double q = p_idle_mw - p_sleep_mw;
    if (!(q > 0.0)) return tau_tr_ms;
    double t = (e_tr_mj + e_tail_mj - p_sleep_mw * tau_tr_ms / 1000.0) / q * 1000.0;
    if (!(t > tau_tr_ms)) t = tau_tr_ms;
    return t;
}

ua_ms_t ua_apply_radio_tail(ua_config_t *cfg, double p_idle_mw, double p_sleep_mw,
                            double e_tr_mj, double tau_tr_ms,
                            ua_radio_tail_t *tail)
{
    double t = ua_tail_adjusted_t_be(p_idle_mw, p_sleep_mw, e_tr_mj, tau_tr_ms,
                                     tail ? tail->e_tail_mj : 0.0);
    ua_ms_t floor_ms = (ua_ms_t)(t + 0.999);       /* round up: never optimistic */
    if (floor_ms < 1) floor_ms = 1;
    cfg->t_be = floor_ms;
    for (int m = 0; m < UA_MODE_COUNT; m++)
        if (cfg->modes[m].t_min < floor_ms) cfg->modes[m].t_min = floor_ms;
    return floor_ms;
}

int ua_rtos_idle_step(ua_timer_t *t, const ua_hw_hooks_t *hw,
                      ua_radio_tail_t *tail, ua_ms_t now_ms)
{
    ua_platform_t plat = { hook_suspend, hook_arm, hook_cancel, (void *)hw };
    bool pending = (tail && tail->radio_busy) ? true : false;
    bool suspended = ua_on_expiry(t, &plat, now_ms, pending);
    if (suspended && tail && tail->tail_ms > 0.0)
        tail->radio_busy = 1;      /* the radio tail starts at resume */
    return suspended ? 1 : 0;
}
