/*
 * rtos_port.h - reference hardware/software co-design contract for UATimer on
 * a bare-metal / RTOS tickless-idle path with a radio tail-state wrapper.
 *
 * The policy core (include/uatimer.h) touches no OS.  This layer supplies the
 * three platform callbacks from hardware timers and the MCU low-power entry
 * primitive, and converts a radio tail energy (energy drawn after resume until
 * the modem returns to its idle state) into the break-even floor the core uses.
 *
 * Hardware mapping (see Table "rtos" of the manuscript):
 *   arm_timer   -> one-shot hardware compare/timer (Zephyr k_timer, FreeRTOS
 *                  xTimerCreate / RTC wake-up) at t_last + T_eff
 *   suspend     -> PMU low-power entry (WFI + SCB->SCR SLEEPDEEP, Zephyr
 *                  pm_state_force / sys_power_state_set, FreeRTOS
 *                  portSUPPRESS_TICKS_AND_SLEEP)
 *   next event  -> interrupt exit (GPIO/radio/sensor IRQ) calling ua_on_event
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#ifndef RTOS_PORT_H
#define RTOS_PORT_H

#include "uatimer.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Hardware hooks supplied by the board support package.  No allocation. */
typedef struct {
    /* Arm a one-shot wake-up interrupt at absolute monotonic time dl_ms. */
    void (*hw_timer_arm)(void *hw, ua_ms_t dl_ms);
    /* Cancel a pending one-shot wake-up. */
    void (*hw_timer_cancel)(void *hw);
    /* Enter the low-power state now; returns the slept time in ms. */
    ua_ms_t (*hw_enter_low_power)(void *hw);
    /* Current monotonic tick in ms (kernel tick or LPTIM counter). */
    ua_ms_t (*hw_now_ms)(void *hw);
    void *hw;
} ua_hw_hooks_t;

/* Radio tail-state wrapper: the modeled/measured energy drawn after a resume
 * until the radio returns to its idle state (e.g. RRC inactivity tail). */
typedef struct {
    double e_tail_mj;      /* extra energy per transition (0 if no radio) */
    double tail_ms;        /* duration the tail keeps the radio active     */
    int    radio_busy;     /* set by the radio IRQ while the tail is active */
} ua_radio_tail_t;

/* Break-even floor with the radio tail folded into E_tr (Eq. 1 extension):
 *   T_be' = max(tau_tr, (E_tr + e_tail - P_s tau_tr / 1000) / (P_i - P_s) * 1000)
 * Returns T_be' in ms (0 if P_i <= P_s). */
double ua_tail_adjusted_t_be(double p_idle_mw, double p_sleep_mw,
                             double e_tr_mj, double tau_tr_ms, double e_tail_mj);

/* Recompute the four mode floors from the tail-adjusted T_be':
 *   t_min[m] <- max(t_min[m], T_be'),  cfg->t_be <- T_be'.
 * Returns the applied floor (ms).  The core then never arms a threshold that
 * cannot repay a transition that also pays the radio tail. */
ua_ms_t ua_apply_radio_tail(ua_config_t *cfg, double p_idle_mw, double p_sleep_mw,
                            double e_tr_mj, double tau_tr_ms,
                            ua_radio_tail_t *tail);

/* Tickless-idle hook: call from the idle loop after servicing events.
 * Returns 1 if the core suspended, 0 otherwise.  While the radio tail is
 * active (tail->radio_busy) the hook vetoes the transition through the core's
 * has_pending argument, so a resume never collides with a live tail. */
int ua_rtos_idle_step(ua_timer_t *t, const ua_hw_hooks_t *hw,
                      ua_radio_tail_t *tail, ua_ms_t now_ms);

#ifdef __cplusplus
}
#endif

#endif /* RTOS_PORT_H */
