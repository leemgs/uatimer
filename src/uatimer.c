/*
 * uatimer.c - Portable policy core for the User-Aware Adaptive Timer.
 *
 * Implements Algorithm 1 and Eqs. (3), (6), (7) of the manuscript. No
 * OS-specific calls appear here; all platform interaction goes through
 * the ua_platform_t callbacks. See include/uatimer.h.
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#include "uatimer.h"

void ua_config_default(ua_config_t *cfg)
{
    /* Weights of Section III-D. Timing values are placeholders and MUST be
     * replaced with platform measurements (see header contract). */
    cfg->lambda = 0.5;
    cfg->alpha  = 0.5;
    cfg->t_hat0 = 1000;   /* 1 s   */
    cfg->t_be   = 50;     /* 50 ms */
    cfg->t_max  = 30000;  /* 30 s  */

    cfg->modes[UA_MODE_ENERGY]   = (ua_mode_cfg_t){0.8, 0.2, 50,  false, false};
    cfg->modes[UA_MODE_BALANCED] = (ua_mode_cfg_t){0.5, 0.5, 50,  false, false};
    cfg->modes[UA_MODE_LATENCY]  = (ua_mode_cfg_t){0.2, 0.8, 100, true,  false};
    cfg->modes[UA_MODE_DUTY]     = (ua_mode_cfg_t){1.0, 0.0, 50,  false, true};
    cfg->amort_k   = 0;   /* off by default: the floor T_be then always holds */
    cfg->amort_tol = 0.1;
}

double ua_mode_scale(const ua_config_t *cfg, ua_mode_t mode)
{
    const ua_mode_cfg_t *m = &cfg->modes[mode];
    /* Duty-cycled sensing: rho_m = 0, the alpha = 1 limit of Eq. (6).
     * The threshold is then the mode floor, never below T_be. */
    if (m->immediate) return 0.0;
    double rho = 1.0 + cfg->alpha * (m->w_d - m->w_e);
    if (rho < 0.0) rho = 0.0;   /* guarantee rho > 0 for alpha < 1 anyway */
    return rho;
}

/* Period-amortized floor: in the duty-cycled mode, after amort_k agreeing
 * intervals whose verified length clears T_be, waiting T_be for an event that
 * is known to be far away only burns P_i * T_be per period. */
static bool amortized(const ua_timer_t *t)
{
    return t->cfg.amort_k > 0 && t->cfg.modes[t->mode].immediate &&
           t->n_stable >= t->cfg.amort_k &&
           (double)t->t_ref * (1.0 - t->cfg.amort_tol) >= (double)t->cfg.t_be;
}

ua_ms_t ua_effective_threshold(const ua_timer_t *t)
{
    const ua_mode_cfg_t *m = &t->cfg.modes[t->mode];
    double  rho   = ua_mode_scale(&t->cfg, t->mode);
    /* Saturate in double before the integer cast so an extreme or corrupted
     * estimate (or NaN) cannot overflow the conversion.  For every value of
     * the documented contract this is identical to clip(rho*t_hat, floor, T_max). */
    double  scaled_d = rho * t->t_hat + 0.5;
    ua_ms_t scaled;
    if (!(scaled_d > 0.0)) scaled = 0;                    /* NaN or <= 0 -> 0 */
    else if (scaled_d >= (double)t->cfg.t_max) scaled = t->cfg.t_max;
    else scaled = (ua_ms_t)scaled_d;
    /* The floor is never allowed below the break-even time (Eq. 2), except
     * under the verified-periodicity rule above, which a violating interval
     * revokes at once. */
    ua_ms_t floor = m->t_min > t->cfg.t_be ? m->t_min : t->cfg.t_be;
    if (amortized(t)) floor = 0;
    if (floor > t->cfg.t_max) floor = t->cfg.t_max;       /* inverted config: T_min > T_max */
    if (scaled < floor) return floor;
    if (scaled > t->cfg.t_max) return t->cfg.t_max;
    return scaled;
}

/* Re-arm (or cancel) the one-shot timer for the current mode/estimate. */
static void ua_rearm(ua_timer_t *t, const ua_platform_t *plat)
{
    t->t_eff = ua_effective_threshold(t);

    if (t->cfg.modes[t->mode].inhibit) {
        t->armed = false;
        if (plat && plat->cancel_timer)
            plat->cancel_timer(plat->ctx);
        return;
    }
    t->armed = true;
    if (plat && plat->arm_timer) {
        ua_ms_t dl;
        if (t->t_eff > 0 && t->t_last > INT64_MAX - t->t_eff) dl = INT64_MAX;
        else dl = t->t_last + t->t_eff;
        plat->arm_timer(plat->ctx, dl);
    }
}

void ua_init(ua_timer_t *t, const ua_config_t *cfg, ua_ms_t now_ms)
{
    t->cfg           = *cfg;
    t->t_hat         = (double)cfg->t_hat0;
    t->t_last        = now_ms;
    t->mode          = UA_MODE_BALANCED;
    t->t_ref         = 0;
    t->n_stable      = 0;
    t->armed         = false;
    t->n_events      = 0;
    t->n_suspends    = 0;
    t->n_inhibited   = 0;
    t->total_sleep_ms = 0;
    t->t_eff         = ua_effective_threshold(t);
}

void ua_on_event(ua_timer_t *t, const ua_platform_t *plat, ua_ms_t now_ms)
{
    ua_ms_t idle;
    if (now_ms <= t->t_last) {
        idle = 0;                               /* guard against clock skew / rewind */
    } else {
        uint64_t d = (uint64_t)now_ms - (uint64_t)t->t_last;
        idle = d > (uint64_t)INT64_MAX ? INT64_MAX : (ua_ms_t)d;
    }
    t->t_last = now_ms;
    t->n_events++;

    /* Periodicity check: is this interval within amort_tol of the last one? */
    {
        ua_ms_t dev = idle > t->t_ref ? idle - t->t_ref : t->t_ref - idle;
        if (t->t_ref > 0 && (double)dev <= t->cfg.amort_tol * (double)t->t_ref) {
            if (t->n_stable < 255) t->n_stable++;
        } else {
            t->n_stable = 0;
        }
        t->t_ref = idle;
    }

    /* Exponential-average update, Eq. (3). */
    t->t_hat = t->cfg.lambda * t->t_hat + (1.0 - t->cfg.lambda) * (double)idle;

    ua_rearm(t, plat);
}

void ua_set_mode(ua_timer_t *t, const ua_platform_t *plat, ua_mode_t mode)
{
    if (mode >= UA_MODE_COUNT) return;
    t->mode = mode;
    ua_rearm(t, plat);
}

bool ua_on_expiry(ua_timer_t *t, const ua_platform_t *plat,
                  ua_ms_t now_ms, bool has_pending)
{
    (void)now_ms;
    /* Do not suspend if inhibited, disarmed, or work is pending. */
    if (has_pending || !t->armed || t->cfg.modes[t->mode].inhibit) {
        t->n_inhibited++;
        return false;
    }
    t->armed = false;
    t->n_suspends++;

    if (plat && plat->suspend) {
        ua_ms_t slept = plat->suspend(plat->ctx);
        if (slept > 0) t->total_sleep_ms += slept;
    }
    return true;
}
