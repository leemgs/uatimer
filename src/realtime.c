/*
 * realtime.c - Wall-clock Linux OS testbed runner for UATimer.
 *
 * Unlike src/replay.c and src/simulate.c (which advance a virtual millisecond
 * clock in zero wall time), this harness replays a trace through the real C
 * policy core (src/uatimer.c) and the LR baseline (src/lr_baseline.c) on top of
 * real Linux kernel timers:
 *
 *   - CLOCK_MONOTONIC wall-clock timestamps (clock_gettime)
 *   - one-shot timerfd deadlines driven through epoll
 *   - getrusage(RUSAGE_SELF) for process CPU time / context switches / max RSS
 *   - /proc/self/status for current RSS and high-water mark (VmHWM)
 *   - optional RAPL (/sys/class/powercap/intel-rapl*) and cpuidle
 *     (/sys/devices/system/cpu[/cpu0]/cpuidle) counter capture when the host
 *     exposes them (graceful fallback with a note when absent or not readable)
 *
 * A trace is replayed at wall-clock speed given by --time-scale S (wall
 * seconds per trace second; default 1.0, 0.01 = 100x faster).  The policy core
 * still sees millisecond timestamps: virtual_ms = elapsed_wall_ns / (S*1e6),
 * and every threshold is converted to an absolute CLOCK_MONOTONIC deadline.
 *
 * This is an OS-level TESTBED, not a power measurement: it measures timer
 * wake-ups, active-wait vs policy-sleep residence, kernel wake-up jitter,
 * process CPU time and RSS.  It reports no mW/mJ and must never be described
 * as a Monsoon HVPM / Nordic PPK2 device measurement.
 *
 * Supported policies (--policy):
 *   baseline    no policy-driven suspension (stays awake for every interval)
 *   fixed3      fixed 3 s timeout
 *   fixed5      fixed 5 s timeout
 *   fixed       fixed timeout = config fixed_ms (or --fixed-ms N)
 *   fixed_tbe   fixed timeout equal to T_be (immediate-sleep reference)
 *   lr          linear-regression predictor (src/lr_baseline.c), suspend
 *               immediately when the prediction >= T_be, wake at min(pred, gap)
 *   uatimer     full UATimer policy core (modes, floor, inhibit, duty mode)
 *   all         baseline, fixed3, fixed5, fixed_tbe, lr, uatimer (in that order)
 *
 * Usage:
 *   uatimer_realtime <trace> <config> [options]
 *     --policy NAME      policy to run (default uatimer; "all" for the six)
 *     --time-scale S     wall seconds per trace second (default 1.0)
 *     --fixed-ms N       timeout for --policy fixed (default config fixed_ms)
 *     --max-events N     replay only the first N trace events (default all)
 *     --out FILE         per-event CSV path ('-' = stdout, default)
 *     --summary FILE     summary CSV path (policy,key,value rows)
 *     --quiet            suppress the human-readable summary
 *
 * Per-event CSV columns:
 *   policy,event_idx,scheduled_trace_ms,idle_ms,mode,event_wall_ns,
 *   event_jitter_ns,t_eff_ms,decision,t_hat_ms,next_t_eff_ms,
 *   timer_jitter_ns,sleep_wall_ns,awake_wall_ns
 * (-1 means not applicable: baseline has no threshold; a timer that never fired
 * has no timer jitter; t_hat is UATimer-only.)
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#include "uatimer.h"
#include "lr_baseline.h"

#include <dirent.h>
#include <errno.h>
#include <limits.h>
#include <math.h>
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/epoll.h>
#include <sys/resource.h>
#include <sys/timerfd.h>
#include <time.h>
#include <unistd.h>

#ifndef UA_HAVE_LINUX
#error "src/realtime.c requires a Linux host (build with -DUA_HAVE_LINUX)"
#endif

#define MAX_EVENTS (1 << 20)
#define NS_PER_MS 1000000LL
#define NS_PER_S  1000000000LL

static int g_quiet = 0;

/* ------------------------------------------------------------------------- */
/* Configuration (same key/value format as src/simulate.c)                   */
/* ------------------------------------------------------------------------- */
typedef struct {
    char   platform[32];
    char   workload[32];
    double v_nom;
    double lambda, alpha;
    int64_t t_hat0, t_be, t_max;
    int64_t t_min[UA_MODE_COUNT];
    int    inhibit[UA_MODE_COUNT];
    double p_idle_mw, p_sleep_mw, e_tr_mj, tau_tr_ms;
    double fixed_ms;
    int    trace_mode;
    int    amort_k;
    double amort_tol;
} sim_cfg_t;

static void cfg_defaults(sim_cfg_t *c)
{
    memset(c, 0, sizeof(*c));
    snprintf(c->platform, sizeof c->platform, "unknown");
    snprintf(c->workload, sizeof c->workload, "unknown");
    c->v_nom = 0.0;
    c->lambda = 0.5; c->alpha = 0.5;
    c->t_hat0 = 1000; c->t_be = 50; c->t_max = 30000;
    c->t_min[UA_MODE_ENERGY] = 50;
    c->t_min[UA_MODE_BALANCED] = 50;
    c->t_min[UA_MODE_LATENCY] = 100;
    c->t_min[UA_MODE_DUTY] = 50;
    c->inhibit[UA_MODE_LATENCY] = 1;
    c->p_idle_mw = 40.0; c->p_sleep_mw = 4.0; c->e_tr_mj = 8.0; c->tau_tr_ms = 120.0;
    c->fixed_ms = 3000.0;
    c->trace_mode = 1;
    c->amort_k = 0;
    c->amort_tol = 0.1;
}

static int read_cfg(const char *path, sim_cfg_t *c)
{
    FILE *f = fopen(path, "r");
    if (!f) return -1;
    char k[64], val[64];
    /* key/value pairs; non-numeric values (platform, workload) are kept as
     * strings and other non-numeric tokens are skipped, as in simulate.c. */
    char line[256];
    while (fgets(line, sizeof line, f)) {
        if (sscanf(line, "%63s %63s", k, val) != 2 || k[0] == '#') continue;
        if (!strcmp(k, "platform")) { strncpy(c->platform, val, sizeof c->platform - 1); continue; }
        if (!strcmp(k, "workload")) { strncpy(c->workload, val, sizeof c->workload - 1); continue; }
        char *end = NULL;
        double v = strtod(val, &end);
        if (end == val) continue;
        if      (!strcmp(k, "lambda"))          c->lambda = v;
        else if (!strcmp(k, "alpha"))           c->alpha = v;
        else if (!strcmp(k, "t_hat0"))          c->t_hat0 = (int64_t)v;
        else if (!strcmp(k, "t_be"))            c->t_be = (int64_t)v;
        else if (!strcmp(k, "t_max"))           c->t_max = (int64_t)v;
        else if (!strcmp(k, "p_idle_mw"))       c->p_idle_mw = v;
        else if (!strcmp(k, "p_sleep_mw"))      c->p_sleep_mw = v;
        else if (!strcmp(k, "e_tr_mj"))         c->e_tr_mj = v;
        else if (!strcmp(k, "tau_tr_ms"))       c->tau_tr_ms = v;
        else if (!strcmp(k, "t_min_energy"))    c->t_min[UA_MODE_ENERGY] = (int64_t)v;
        else if (!strcmp(k, "t_min_balanced"))  c->t_min[UA_MODE_BALANCED] = (int64_t)v;
        else if (!strcmp(k, "t_min_latency"))   c->t_min[UA_MODE_LATENCY] = (int64_t)v;
        else if (!strcmp(k, "t_min_duty"))      c->t_min[UA_MODE_DUTY] = (int64_t)v;
        else if (!strcmp(k, "inhibit_latency")) c->inhibit[UA_MODE_LATENCY] = v != 0;
        else if (!strcmp(k, "inhibit_duty"))    c->inhibit[UA_MODE_DUTY] = v != 0;
        else if (!strcmp(k, "fixed_ms"))        c->fixed_ms = v;
        else if (!strcmp(k, "trace_mode"))      c->trace_mode = (int)v;
        else if (!strcmp(k, "amort_k"))         c->amort_k = (int)v;
        else if (!strcmp(k, "amort_tol"))       c->amort_tol = v;
        else if (!strcmp(k, "v_nom"))           c->v_nom = v;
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
    static const double w_e[UA_MODE_COUNT] = {0.8, 0.5, 0.2, 1.0};
    static const double w_d[UA_MODE_COUNT] = {0.2, 0.5, 0.8, 0.0};
    for (int m = 0; m < UA_MODE_COUNT; m++) {
        cfg->modes[m].w_e       = w_e[m];
        cfg->modes[m].w_d       = w_d[m];
        cfg->modes[m].t_min     = c->t_min[m];
        cfg->modes[m].inhibit   = c->inhibit[m] != 0;
        cfg->modes[m].immediate = (m == UA_MODE_DUTY);
    }
    for (int m = 0; m < UA_MODE_COUNT; m++)
        if (cfg->modes[m].t_min < cfg->t_be) cfg->modes[m].t_min = cfg->t_be;
}

/* ------------------------------------------------------------------------- */
/* Trace                                                                      */
/* ------------------------------------------------------------------------- */
typedef struct {
    ua_ms_t idle[MAX_EVENTS];
    int     mode[MAX_EVENTS];
    int     n;
} trace_t;

static int load_trace(const char *path, trace_t *T)
{
    FILE *f = fopen(path, "r");
    if (!f) { perror("open trace"); return -1; }
    char line[256];
    T->n = 0;
    while (fgets(line, sizeof line, f) && T->n < MAX_EVENTS) {
        if (line[0] == '#' || line[0] == '\n' || line[0] == '\r') continue;
        long long v; int m = -1;
        int got = sscanf(line, "%lld %d", &v, &m);
        if (got < 1) continue;
        if (v < 0) v = 0;
        T->idle[T->n] = (ua_ms_t)v;
        T->mode[T->n] = (got >= 2) ? m : -1;
        T->n++;
    }
    fclose(f);
    if (T->n == 0) { fprintf(stderr, "empty trace: %s\n", path); return -1; }
    return 0;
}

/* ------------------------------------------------------------------------- */
/* Monotonic clock and timerfd helpers                                        */
/* ------------------------------------------------------------------------- */
static int64_t now_ns(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (int64_t)ts.tv_sec * NS_PER_S + ts.tv_nsec;
}

static inline int64_t ms_to_wall_ns(double scale, int64_t ms)
{
    return (int64_t)llround((double)ms * scale * (double)NS_PER_MS);
}

static inline ua_ms_t wall_to_virt_ms(int64_t base_ns, double scale, int64_t wall_ns)
{
    double v = (double)(wall_ns - base_ns) / (scale * (double)NS_PER_MS);
    if (v < 0.0) v = 0.0;
    return (ua_ms_t)llround(v);
}

/* Arm a one-shot timerfd at an absolute CLOCK_MONOTONIC nanosecond deadline. */
static void tfd_arm_abs(int fd, int64_t abs_ns)
{
    struct itimerspec its;
    memset(&its, 0, sizeof its);
    if (abs_ns < 1) abs_ns = 1;
    its.it_value.tv_sec  = (time_t)(abs_ns / NS_PER_S);
    its.it_value.tv_nsec = (long)(abs_ns % NS_PER_S);
    timerfd_settime(fd, TFD_TIMER_ABSTIME, &its, NULL);
}

static void tfd_disarm(int fd)
{
    struct itimerspec its;
    memset(&its, 0, sizeof its);
    timerfd_settime(fd, 0, &its, NULL);
}

/* ------------------------------------------------------------------------- */
/* CPU / RSS snapshot via getrusage and /proc/self/status                     */
/* ------------------------------------------------------------------------- */
typedef struct {
    double user_s, sys_s;
    unsigned long nvcsw, nivcsw;
    long maxrss_kb;
    long vm_rss_kb, vm_hwm_kb;
} cpu_snap_t;

static void read_proc_status(long *rss_kb, long *hwm_kb)
{
    *rss_kb = -1; *hwm_kb = -1;
    FILE *f = fopen("/proc/self/status", "r");
    if (!f) return;
    char line[256];
    while (fgets(line, sizeof line, f)) {
        if (!strncmp(line, "VmRSS:", 6))        sscanf(line + 6, "%ld", rss_kb);
        else if (!strncmp(line, "VmHWM:", 6))  sscanf(line + 6, "%ld", hwm_kb);
    }
    fclose(f);
}

static void cpu_snapshot(cpu_snap_t *s)
{
    struct rusage ru;
    memset(s, 0, sizeof *s);
    if (getrusage(RUSAGE_SELF, &ru) == 0) {
        s->user_s = (double)ru.ru_utime.tv_sec + (double)ru.ru_utime.tv_usec / 1e6;
        s->sys_s  = (double)ru.ru_stime.tv_sec + (double)ru.ru_stime.tv_usec / 1e6;
        s->nvcsw  = ru.ru_nvcsw;
        s->nivcsw = ru.ru_nivcsw;
        s->maxrss_kb = ru.ru_maxrss;
    }
    read_proc_status(&s->vm_rss_kb, &s->vm_hwm_kb);
}

/* ------------------------------------------------------------------------- */
/* Optional RAPL telemetry (/sys/class/powercap)                              */
/* ------------------------------------------------------------------------- */
#define MAX_ZONES 16
typedef struct {
    int available;
    char note[256];
    int ndom;
    char name[MAX_ZONES][64];
    unsigned long long energy_uj[MAX_ZONES];
    unsigned long long max_uj[MAX_ZONES];
    int top[MAX_ZONES];       /* 1 = top-level zone (intel-rapl:N) */
} rapl_snap_t;

static int read_ull(const char *path, unsigned long long *out)
{
    FILE *f = fopen(path, "r");
    if (!f) return -1;
    char buf[64];
    if (!fgets(buf, sizeof buf, f)) { fclose(f); return -1; }
    fclose(f);
    char *end = NULL;
    unsigned long long v = strtoull(buf, &end, 10);
    if (end == buf) return -1;
    *out = v;
    return 0;
}

static int read_str(const char *path, char *out, size_t sz)
{
    FILE *f = fopen(path, "r");
    if (!f) return -1;
    if (!fgets(out, (int)sz, f)) { fclose(f); return -1; }
    fclose(f);
    out[strcspn(out, "\r\n")] = '\0';
    return 0;
}

static void rapl_snapshot(rapl_snap_t *s)
{
    memset(s, 0, sizeof *s);
    DIR *d = opendir("/sys/class/powercap");
    if (!d) {
        s->available = 0;
        snprintf(s->note, sizeof s->note,
                 "no /sys/class/powercap on this host (%s)", strerror(errno));
        return;
    }
    int perm_denied = 0, seen_zone = 0;
    struct dirent *de;
    while ((de = readdir(d)) && s->ndom < MAX_ZONES) {
        if (strncmp(de->d_name, "intel-rapl", 10) != 0) continue;
        seen_zone = 1;
        char p[512];
        snprintf(p, sizeof p, "/sys/class/powercap/%s/energy_uj", de->d_name);
        unsigned long long e = 0;
        if (read_ull(p, &e) != 0) {
            if (errno == EACCES || errno == EPERM) perm_denied = 1;
            continue;
        }
        unsigned long long mx = 0;
        snprintf(p, sizeof p, "/sys/class/powercap/%s/max_energy_range_uj", de->d_name);
        (void)read_ull(p, &mx);
        char nm[64] = "";
        snprintf(p, sizeof p, "/sys/class/powercap/%s/name", de->d_name);
        (void)read_str(p, nm, sizeof nm);
        int colons = 0;
        for (const char *q = de->d_name; *q; q++) if (*q == ':') colons++;
        snprintf(s->name[s->ndom], sizeof s->name[0], "%s", nm[0] ? nm : de->d_name);
        s->energy_uj[s->ndom] = e;
        s->max_uj[s->ndom] = mx;
        s->top[s->ndom] = (colons == 1);
        s->ndom++;
    }
    closedir(d);
    /* sort zones by name for a deterministic summary */
    for (int i = 1; i < s->ndom; i++)
        for (int j = i; j > 0 && strcmp(s->name[j - 1], s->name[j]) > 0; j--) {
            char tn[64]; memcpy(tn, s->name[j - 1], 64); memcpy(s->name[j - 1], s->name[j], 64); memcpy(s->name[j], tn, 64);
            unsigned long long te = s->energy_uj[j - 1]; s->energy_uj[j - 1] = s->energy_uj[j]; s->energy_uj[j] = te;
            unsigned long long tm = s->max_uj[j - 1]; s->max_uj[j - 1] = s->max_uj[j]; s->max_uj[j] = tm;
            int tt = s->top[j - 1]; s->top[j - 1] = s->top[j]; s->top[j] = tt;
        }
    if (s->ndom > 0) {
        s->available = 1;
        s->note[0] = '\0';
    } else if (perm_denied) {
        s->available = 0;
        snprintf(s->note, sizeof s->note,
                 "intel-rapl energy_uj not readable (permission denied; run as root)");
    } else {
        s->available = 0;
        snprintf(s->note, sizeof s->note, "%s",
                 seen_zone ? "intel-rapl zones present but no readable energy_uj"
                           : "no intel-rapl zones under /sys/class/powercap");
    }
}

static unsigned long long rapl_delta(const rapl_snap_t *a, const rapl_snap_t *b, int idx)
{
    unsigned long long before = a->energy_uj[idx], after = b->energy_uj[idx];
    if (after >= before) return after - before;
    unsigned long long mx = b->max_uj[idx];
    if (mx == 0) mx = a->max_uj[idx];
    if (mx == 0) return after;   /* wrap range unknown: report the raw after value */
    return (mx - before) + after + 1ULL;
}

/* ------------------------------------------------------------------------- */
/* Optional cpuidle telemetry (/sys/devices/system/cpu[/cpu0]/cpuidle)        */
/* ------------------------------------------------------------------------- */
#define MAX_CSTATES 16
typedef struct {
    int available;
    char note[256];
    char path[256];
    char governor[64];
    char driver[64];
    int nstates;
    char st_name[MAX_CSTATES][32];
    int  has_usage[MAX_CSTATES], has_time[MAX_CSTATES];
    unsigned long long st_usage[MAX_CSTATES];
    unsigned long long st_time_us[MAX_CSTATES];
} cpuidle_snap_t;

static int state_index(const char *name)
{
    if (strncmp(name, "state", 5) != 0) return -1;
    char *end = NULL;
    long v = strtol(name + 5, &end, 10);
    if (end == name + 5 || *end != '\0' || v < 0) return -1;
    return (int)v;
}

typedef struct { int idx; char name[32]; } st_ent_t;
static int cmp_st(const void *a, const void *b)
{
    return ((const st_ent_t *)a)->idx - ((const st_ent_t *)b)->idx;
}

static void cpuidle_snapshot(cpuidle_snap_t *s)
{
    memset(s, 0, sizeof *s);
    snprintf(s->governor, sizeof s->governor, "unknown");
    snprintf(s->driver, sizeof s->driver, "unknown");
    const char *root = NULL;
    const char *cands[2] = { "/sys/devices/system/cpu/cpuidle",
                             "/sys/devices/system/cpu/cpu0/cpuidle" };
    for (int ci = 0; ci < 2 && !root; ci++) {
        DIR *d = opendir(cands[ci]);
        if (!d) continue;
        struct dirent *de;
        while ((de = readdir(d))) {
            if (state_index(de->d_name) >= 0) { root = cands[ci]; break; }
        }
        closedir(d);
    }
    if (!root) {
        s->available = 0;
        snprintf(s->note, sizeof s->note,
                 "no cpuidle state directories under /sys/devices/system/cpu/cpuidle or cpu0/cpuidle");
        return;
    }
    snprintf(s->path, sizeof s->path, "%s", root);
    /* governor / driver files */
    const char *gov_cands[5];
    char g0[512], g1[512];
    snprintf(g0, sizeof g0, "%s/current_governor", root);
    snprintf(g1, sizeof g1, "%s/governor", root);
    gov_cands[0] = "/sys/devices/system/cpu/cpuidle/current_governor";
    gov_cands[1] = "/sys/devices/system/cpu/cpuidle/current_governor_ro";
    gov_cands[2] = g0;
    gov_cands[3] = g1;
    gov_cands[4] = "/sys/devices/system/cpu/cpu0/cpuidle/governor";
    for (int i = 0; i < 5; i++) {
        if (read_str(gov_cands[i], s->governor, sizeof s->governor) == 0) break;
    }
    char d0[512];
    snprintf(d0, sizeof d0, "%s/current_driver", root);
    if (read_str("/sys/devices/system/cpu/cpuidle/current_driver", s->driver, sizeof s->driver) != 0)
        (void)read_str(d0, s->driver, sizeof s->driver);

    /* state directories, sorted by numeric suffix */
    DIR *d = opendir(root);
    if (!d) return;
    st_ent_t ents[MAX_CSTATES];
    int ne = 0;
    struct dirent *de;
    while ((de = readdir(d)) && ne < MAX_CSTATES) {
        int idx = state_index(de->d_name);
        if (idx < 0) continue;
        ents[ne].idx = idx;
        snprintf(ents[ne].name, sizeof ents[ne].name, "%s", de->d_name);
        ne++;
    }
    closedir(d);
    qsort(ents, (size_t)ne, sizeof ents[0], cmp_st);
    int ok = 0;
    for (int i = 0; i < ne && i < MAX_CSTATES; i++) {
        char p[512], nm[32] = "";
        snprintf(p, sizeof p, "%s/%s/name", root, ents[i].name);
        (void)read_str(p, nm, sizeof nm);
        snprintf(s->st_name[i], sizeof s->st_name[0], "%s", nm[0] ? nm : ents[i].name);
        unsigned long long v = 0;
        snprintf(p, sizeof p, "%s/%s/usage", root, ents[i].name);
        if (read_ull(p, &v) == 0) { s->has_usage[i] = 1; s->st_usage[i] = v; }
        snprintf(p, sizeof p, "%s/%s/time", root, ents[i].name);
        if (read_ull(p, &v) == 0) { s->has_time[i] = 1; s->st_time_us[i] = v; }
        if (s->has_usage[i] || s->has_time[i]) ok = 1;
        s->nstates++;
    }
    if (s->nstates == 0) {
        s->available = 0;
        snprintf(s->note, sizeof s->note, "cpuidle state directories found but none usable");
        s->nstates = 0;
        return;
    }
    s->available = 1;
    if (!ok) snprintf(s->note, sizeof s->note, "cpuidle states found but usage/time not readable");
}

/* ------------------------------------------------------------------------- */
/* Jitter statistics                                                          */
/* ------------------------------------------------------------------------- */
static int cmp_i64(const void *a, const void *b)
{
    int64_t x = *(const int64_t *)a, y = *(const int64_t *)b;
    return (x > y) - (x < y);
}

static int64_t pctl_i64(const int64_t *v, size_t n, double q)
{
    if (n == 0) return -1;
    double idx = q * (double)n;
    size_t k = (size_t)idx;
    if ((double)k < idx) k++;
    if (k < 1) k = 1;
    if (k > n) k = n;
    return v[k - 1];
}

typedef struct {
    double mean;
    int64_t p50, p95, p99, max;
    size_t n;
} jstat_t;

static jstat_t jitter_stats(int64_t *arr, size_t n)
{
    jstat_t st;
    memset(&st, 0, sizeof st);
    st.n = n;
    st.p50 = st.p95 = st.p99 = st.max = -1;
    if (n == 0) return st;
    double sum = 0.0;
    for (size_t i = 0; i < n; i++) {
        if (arr[i] < 0) arr[i] = 0;    /* wake never precedes its deadline; clamp noise */
        sum += (double)arr[i];
    }
    st.mean = sum / (double)n;
    qsort(arr, n, sizeof arr[0], cmp_i64);
    st.p50 = pctl_i64(arr, n, 0.50);
    st.p95 = pctl_i64(arr, n, 0.95);
    st.p99 = pctl_i64(arr, n, 0.99);
    st.max = arr[n - 1];
    return st;
}

/* ------------------------------------------------------------------------- */
/* Policy identifiers                                                         */
/* ------------------------------------------------------------------------- */
typedef enum {
    P_BASELINE = 0,
    P_FIXED3,
    P_FIXED5,
    P_FIXED,
    P_FIXED_TBE,
    P_LR,
    P_UATIMER
} policy_t;

#define MAX_POLICIES 8

static const char *policy_name(policy_t p)
{
    switch (p) {
        case P_BASELINE:  return "baseline";
        case P_FIXED3:    return "fixed3";
        case P_FIXED5:    return "fixed5";
        case P_FIXED:     return "fixed";
        case P_FIXED_TBE: return "fixed_tbe";
        case P_LR:        return "lr";
        case P_UATIMER:   return "uatimer";
    }
    return "?";
}

static int parse_policy(const char *name, policy_t *out, int *is_all)
{
    *is_all = 0;
    if (!strcmp(name, "all")) { *is_all = 1; return 0; }
    if (!strcmp(name, "baseline"))  { *out = P_BASELINE; return 0; }
    if (!strcmp(name, "fixed3"))    { *out = P_FIXED3; return 0; }
    if (!strcmp(name, "fixed5"))    { *out = P_FIXED5; return 0; }
    if (!strcmp(name, "fixed"))     { *out = P_FIXED; return 0; }
    if (!strcmp(name, "fixed_tbe") || !strcmp(name, "immediate")) { *out = P_FIXED_TBE; return 0; }
    if (!strcmp(name, "lr"))        { *out = P_LR; return 0; }
    if (!strcmp(name, "uatimer"))   { *out = P_UATIMER; return 0; }
    return -1;
}

static ua_ms_t fixed_threshold(policy_t p, const sim_cfg_t *c, ua_ms_t fixed_override_ms)
{
    switch (p) {
        case P_FIXED3:    return 3000;
        case P_FIXED5:    return 5000;
        case P_FIXED:     return fixed_override_ms > 0 ? fixed_override_ms : (ua_ms_t)c->fixed_ms;
        case P_FIXED_TBE: return (ua_ms_t)c->t_be;
        default:          return -1;
    }
}

/* ------------------------------------------------------------------------- */
/* Run state shared with the platform callbacks                               */
/* ------------------------------------------------------------------------- */
typedef struct {
    policy_t  policy;
    double    scale;
    int64_t   base_wall_ns;

    int       ev_tfd, pol_tfd, epfd;
    int64_t   event_deadline_ns;
    int64_t   pol_deadline_ns;
    int       pol_armed;
    int       have_next_event;
    int       event_ready;
    int64_t   event_wake_ns;
    int64_t   event_jitter_ns;
    int64_t   sleep_start_ns;
    ua_ms_t   last_sleep_virt_ms;
    ua_ms_t   last_virt_ms;

    /* per-interval residue reused across events */
    int       interval_suspended;

    /* measured counters */
    uint64_t  kernel_timer_wakeups, event_timer_wakeups, policy_timer_wakeups;
    uint64_t  suspends, unprofitable, inhibited_events, events;
    int64_t   awake_wall_ns, sleep_wall_ns;
    int64_t   wall_start_ns, wall_end_ns;

    int64_t  *ev_jit;
    size_t    n_ev_jit;
    int64_t  *tm_jit;
    size_t    n_tm_jit;
} run_t;

static void realtime_store_summary(policy_t pol, const trace_t *T,
                                   const sim_cfg_t *scfg, double scale,
                                   ua_ms_t fixed_override_ms, const run_t *R,
                                   jstat_t ej, jstat_t tj, int64_t wall_total,
                                   double awake_frac, double sleep_frac);

static void cb_arm(void *ctx, ua_ms_t deadline_virt_ms)
{
    run_t *R = (run_t *)ctx;
    R->pol_deadline_ns = R->base_wall_ns + ms_to_wall_ns(R->scale, deadline_virt_ms);
    R->pol_armed = 1;
    tfd_arm_abs(R->pol_tfd, R->pol_deadline_ns);
}

static void cb_cancel(void *ctx)
{
    run_t *R = (run_t *)ctx;
    R->pol_armed = 0;
    R->pol_deadline_ns = 0;
    tfd_disarm(R->pol_tfd);
}

/* Platform suspend primitive: block in the "low-power" state until the next
 * trace event (kernel timerfd expiry).  The runner cannot suspend the OS, so
 * this models the suspend state as a blocking wait on the event timer and
 * measures the actual wall-clock residence and wake-up jitter. */
static ua_ms_t cb_suspend(void *ctx)
{
    run_t *R = (run_t *)ctx;
    int64_t start = now_ns();
    R->sleep_start_ns = start;
    if (!R->have_next_event) return 0;
    for (;;) {
        struct pollfd pfd;
        pfd.fd = R->ev_tfd;
        pfd.events = POLLIN;
        pfd.revents = 0;
        int pr = poll(&pfd, 1, -1);
        if (pr < 0) {
            if (errno == EINTR) continue;
            break;
        }
        if (pfd.revents & POLLIN) {
            uint64_t exp;
            ssize_t rr = read(R->ev_tfd, &exp, sizeof exp);
            if (rr == (ssize_t)sizeof exp) {
                R->event_timer_wakeups++;
                R->kernel_timer_wakeups++;
            }
            break;
        }
    }
    int64_t wake = now_ns();
    R->event_wake_ns = wake;
    R->event_jitter_ns = wake - R->event_deadline_ns;
    R->event_ready = 1;
    double slept = (double)(wake - start) / (R->scale * (double)NS_PER_MS);
    R->last_sleep_virt_ms = (ua_ms_t)llround(slept);
    return R->last_sleep_virt_ms;
}

/* ------------------------------------------------------------------------- */
/* Per-event row output                                                       */
/* ------------------------------------------------------------------------- */
static void emit_event_row(FILE *out, policy_t policy, int idx,
                           ua_ms_t scheduled_trace_ms, ua_ms_t idle_ms, int mode,
                           int64_t event_wall_ns, int64_t event_jitter_ns,
                           ua_ms_t t_eff_ms, const char *decision,
                           ua_ms_t t_hat_ms, ua_ms_t next_t_eff_ms,
                           int64_t timer_jitter_ns,
                           int64_t sleep_wall_ns, int64_t awake_wall_ns)
{
    fprintf(out, "%s,%d,%lld,%lld,%d,%lld,%lld,%lld,%s,%lld,%lld,%lld,%lld,%lld\n",
            policy_name(policy), idx,
            (long long)scheduled_trace_ms, (long long)idle_ms, mode,
            (long long)event_wall_ns, (long long)event_jitter_ns,
            (long long)t_eff_ms, decision,
            (long long)t_hat_ms, (long long)next_t_eff_ms,
            (long long)timer_jitter_ns,
            (long long)sleep_wall_ns, (long long)awake_wall_ns);
}

static void jit_push(int64_t **arr, size_t *n, size_t cap, int64_t v)
{
    if (*n < cap) (*arr)[(*n)++] = v;
}

/* ------------------------------------------------------------------------- */
/* Generic event loop for the expiry-based policies:                          */
/*   uatimer, fixed3, fixed5, fixed, fixed_tbe                                */
/* ------------------------------------------------------------------------- */
static int run_expiry_policy(const trace_t *T, const sim_cfg_t *scfg,
                             const ua_config_t *ucfg, policy_t pol,
                             double scale, ua_ms_t fixed_override_ms,
                             int64_t fixed_override_wall_ms,
                             FILE *out)
{
    (void)fixed_override_wall_ms;
    run_t R;
    memset(&R, 0, sizeof R);
    R.policy = pol;
    R.scale = scale;
    int n = T->n;
    R.ev_jit = (int64_t *)malloc((size_t)n * sizeof(int64_t));
    R.tm_jit = (int64_t *)malloc((size_t)n * sizeof(int64_t));
    if (!R.ev_jit || !R.tm_jit) { free(R.ev_jit); free(R.tm_jit); return -1; }

    R.epfd = epoll_create1(0);
    R.ev_tfd = timerfd_create(CLOCK_MONOTONIC, TFD_NONBLOCK | TFD_CLOEXEC);
    R.pol_tfd = timerfd_create(CLOCK_MONOTONIC, TFD_NONBLOCK | TFD_CLOEXEC);
    if (R.epfd < 0 || R.ev_tfd < 0 || R.pol_tfd < 0) {
        perror("timerfd/epoll");
        free(R.ev_jit); free(R.tm_jit);
        return -1;
    }
    struct epoll_event ev;
    ev.events = EPOLLIN; ev.data.fd = R.ev_tfd;
    epoll_ctl(R.epfd, EPOLL_CTL_ADD, R.ev_tfd, &ev);
    ev.events = EPOLLIN; ev.data.fd = R.pol_tfd;
    epoll_ctl(R.epfd, EPOLL_CTL_ADD, R.pol_tfd, &ev);

    R.base_wall_ns = now_ns();
    R.wall_start_ns = R.base_wall_ns;
    R.last_virt_ms = 0;

    ua_timer_t ua;
    ua_platform_t plat;
    plat.suspend = cb_suspend;
    plat.arm_timer = cb_arm;
    plat.cancel_timer = cb_cancel;
    plat.ctx = &R;

    int64_t cum_ms = T->idle[0];
    R.event_deadline_ns = R.base_wall_ns + ms_to_wall_ns(scale, cum_ms);
    R.have_next_event = 1;
    tfd_arm_abs(R.ev_tfd, R.event_deadline_ns);

    ua_ms_t interval_teff = -1;
    int interval_mode = -1;
    if (pol == P_UATIMER) {
        ua_init(&ua, ucfg, 0);
        ua_mode_t m0 = (T->mode[0] >= 0) ? (ua_mode_t)T->mode[0] : UA_MODE_BALANCED;
        ua_set_mode(&ua, &plat, m0);          /* arms or inhibits interval 0 */
        interval_mode = (int)m0;
        interval_teff = ua_effective_threshold(&ua);
    } else {
        interval_teff = fixed_threshold(pol, scfg, fixed_override_ms);
        interval_mode = -1;
        R.pol_deadline_ns = R.base_wall_ns + ms_to_wall_ns(scale, interval_teff);
        R.pol_armed = 1;
        tfd_arm_abs(R.pol_tfd, R.pol_deadline_ns);
    }

    int64_t interval_start_wall = R.base_wall_ns;
    int i = 0;
    while (i < n) {
        int suspended = 0;
        int64_t suspend_start = 0;
        int64_t timer_jitter = -1;

        while (!R.event_ready) {
            struct epoll_event evs[4];
            int rc = epoll_wait(R.epfd, evs, 4, -1);
            if (rc < 0) {
                if (errno == EINTR) continue;
                perror("epoll_wait");
                R.wall_end_ns = now_ns();
                goto done;
            }
            int ev_r = 0, pol_r = 0;
            for (int k = 0; k < rc; k++) {
                if (evs[k].data.fd == R.ev_tfd) ev_r = 1;
                else if (evs[k].data.fd == R.pol_tfd) pol_r = 1;
            }
            if (ev_r && pol_r && R.pol_armed) {
                /* process whichever deadline came first */
                if (R.pol_deadline_ns < R.event_deadline_ns) ev_r = 0;
                else pol_r = 0;
            }
            if (pol_r) {
                uint64_t exp = 0;
                ssize_t rr = read(R.pol_tfd, &exp, sizeof exp);
                if (rr == (ssize_t)sizeof exp) {
                    R.policy_timer_wakeups++;
                    R.kernel_timer_wakeups++;
                }
                int64_t fire = now_ns();
                timer_jitter = fire - R.pol_deadline_ns;
                R.pol_armed = 0;
                if (pol == P_UATIMER) {
                    ua_ms_t vnow = wall_to_virt_ms(R.base_wall_ns, scale, fire);
                    if (vnow < R.last_virt_ms) vnow = R.last_virt_ms;
                    bool slept = ua_on_expiry(&ua, &plat, vnow, false);
                    if (slept) {
                        suspended = 1;
                        suspend_start = R.sleep_start_ns;
                    }
                } else {
                    (void)cb_suspend(&R);
                    suspended = 1;
                    suspend_start = R.sleep_start_ns;
                    R.suspends++;
                }
                if (!R.event_ready) continue;
            }
            if (ev_r) {
                uint64_t exp = 0;
                ssize_t rr = read(R.ev_tfd, &exp, sizeof exp);
                if (rr == (ssize_t)sizeof exp) {
                    R.event_timer_wakeups++;
                    R.kernel_timer_wakeups++;
                }
                int64_t wake = now_ns();
                R.event_wake_ns = wake;
                R.event_jitter_ns = wake - R.event_deadline_ns;
                R.event_ready = 1;
            }
        }

        /* Event i is ready. */
        R.events++;
        int64_t wake = R.event_wake_ns;
        int64_t ejit = R.event_jitter_ns;
        int64_t sleep_ns = 0, awake_ns = 0;
        if (suspended) {
            sleep_ns = wake - suspend_start;
            awake_ns = suspend_start - interval_start_wall;
            if (awake_ns < 0) awake_ns = 0;
            R.sleep_wall_ns += sleep_ns;
            R.awake_wall_ns += awake_ns;
            if (pol == P_UATIMER) {
                ua_ms_t slept_virt = (ua_ms_t)llround((double)sleep_ns / (scale * (double)NS_PER_MS));
                if (slept_virt < scfg->t_be) R.unprofitable++;
            } else {
                if (wall_to_virt_ms(R.base_wall_ns, scale, wake) -
                    wall_to_virt_ms(R.base_wall_ns, scale, suspend_start) < scfg->t_be)
                    R.unprofitable++;
            }
        } else {
            awake_ns = wake - interval_start_wall;
            if (awake_ns < 0) awake_ns = 0;
            R.awake_wall_ns += awake_ns;
        }
        jit_push(&R.ev_jit, &R.n_ev_jit, (size_t)n, ejit);
        if (timer_jitter >= 0) jit_push(&R.tm_jit, &R.n_tm_jit, (size_t)n, timer_jitter);

        ua_ms_t vnow = wall_to_virt_ms(R.base_wall_ns, scale, wake);
        if (vnow < R.last_virt_ms) vnow = R.last_virt_ms;

        ua_ms_t row_teff = interval_teff;
        ua_ms_t t_hat = -1, next_teff = -1;
        const char *decision;
        if (pol == P_UATIMER) {
            ua_on_event(&ua, &plat, vnow);     /* Eq. (3) update + re-arm */
            t_hat = (ua_ms_t)llround(ua.t_hat);
            next_teff = ua_effective_threshold(&ua);
            if (suspended) {
                decision = "suspend_resume";
                R.suspends++;
            } else if (ucfg->modes[interval_mode].inhibit) {
                decision = "inhibited";
                R.inhibited_events++;
            } else {
                decision = "awake";
            }
        } else {
            next_teff = fixed_threshold(pol, scfg, fixed_override_ms);
            decision = suspended ? "suspend_resume" : "awake";
        }
        R.last_virt_ms = vnow;

        emit_event_row(out, pol, i, cum_ms, T->idle[i], T->mode[i],
                       wake, ejit, row_teff, decision, t_hat, next_teff,
                       timer_jitter, sleep_ns, awake_ns);

        i++;
        R.event_ready = 0;
        if (i < n) {
            cum_ms += T->idle[i];
            R.event_deadline_ns = R.base_wall_ns + ms_to_wall_ns(scale, cum_ms);
            tfd_arm_abs(R.ev_tfd, R.event_deadline_ns);
            interval_start_wall = wake;
            if (pol == P_UATIMER) {
                if (T->mode[i] >= 0) ua_set_mode(&ua, &plat, (ua_mode_t)T->mode[i]);
                interval_mode = (int)ua.mode;
                interval_teff = ua_effective_threshold(&ua);
            } else {
                interval_teff = fixed_threshold(pol, scfg, fixed_override_ms);
                R.pol_deadline_ns = wake + ms_to_wall_ns(scale, interval_teff);
                R.pol_armed = 1;
                tfd_arm_abs(R.pol_tfd, R.pol_deadline_ns);
            }
        } else {
            R.wall_end_ns = wake;
            tfd_disarm(R.ev_tfd);
            tfd_disarm(R.pol_tfd);
            R.pol_armed = 0;
        }
    }

done:
    close(R.ev_tfd);
    close(R.pol_tfd);
    close(R.epfd);

    /* ---- summary ---- */
    jstat_t ej = jitter_stats(R.ev_jit, R.n_ev_jit);
    jstat_t tj = jitter_stats(R.tm_jit, R.n_tm_jit);
    int64_t wall_total = R.wall_end_ns - R.wall_start_ns;
    if (wall_total < 1) wall_total = 1;
    double awake_frac = (double)R.awake_wall_ns / (double)wall_total;
    double sleep_frac = (double)R.sleep_wall_ns / (double)wall_total;

    if (!g_quiet)
        fprintf(stderr, "[realtime] policy=%-9s events=%d suspends=%llu jitter_p50=%.1fus p99=%.1fus max=%.1fus sleep_frac=%.4f timer_wakeups=%llu\n",
                policy_name(pol), n, (unsigned long long)R.suspends,
                (double)ej.p50 / 1000.0, (double)ej.p99 / 1000.0, (double)ej.max / 1000.0,
                sleep_frac, (unsigned long long)R.policy_timer_wakeups);

    /* stash summary into globals for the caller via static values */
    realtime_store_summary(pol, T, scfg, scale, fixed_override_ms, &R, ej, tj,
                           wall_total, awake_frac, sleep_frac);
    free(R.ev_jit);
    free(R.tm_jit);
    return 0;
}

/* ------------------------------------------------------------------------- */
/* Baseline: no policy-driven suspension, wait awake for every event          */
/* ------------------------------------------------------------------------- */
static int run_baseline(const trace_t *T, const sim_cfg_t *scfg,
                        double scale, ua_ms_t fixed_override_ms, FILE *out)
{
    run_t R;
    memset(&R, 0, sizeof R);
    R.policy = P_BASELINE;
    R.scale = scale;
    int n = T->n;
    R.ev_jit = (int64_t *)malloc((size_t)n * sizeof(int64_t));
    R.tm_jit = (int64_t *)malloc((size_t)n * sizeof(int64_t));
    if (!R.ev_jit || !R.tm_jit) { free(R.ev_jit); free(R.tm_jit); return -1; }

    R.epfd = epoll_create1(0);
    R.ev_tfd = timerfd_create(CLOCK_MONOTONIC, TFD_NONBLOCK | TFD_CLOEXEC);
    R.pol_tfd = -1;
    if (R.epfd < 0 || R.ev_tfd < 0) { perror("timerfd/epoll"); free(R.ev_jit); free(R.tm_jit); return -1; }
    struct epoll_event ev;
    ev.events = EPOLLIN; ev.data.fd = R.ev_tfd;
    epoll_ctl(R.epfd, EPOLL_CTL_ADD, R.ev_tfd, &ev);

    R.base_wall_ns = now_ns();
    R.wall_start_ns = R.base_wall_ns;
    int64_t cum_ms = T->idle[0];
    R.event_deadline_ns = R.base_wall_ns + ms_to_wall_ns(scale, cum_ms);
    tfd_arm_abs(R.ev_tfd, R.event_deadline_ns);
    int64_t interval_start_wall = R.base_wall_ns;
    int i = 0;
    while (i < n) {
        int64_t wake = 0, ejit = 0;
        for (;;) {
            struct epoll_event evs[2];
            int rc = epoll_wait(R.epfd, evs, 2, -1);
            if (rc < 0) {
                if (errno == EINTR) continue;
                perror("epoll_wait");
                R.wall_end_ns = now_ns();
                goto done;
            }
            int ev_r = 0;
            for (int k = 0; k < rc; k++) if (evs[k].data.fd == R.ev_tfd) ev_r = 1;
            if (!ev_r) continue;
            uint64_t exp = 0;
            ssize_t rr = read(R.ev_tfd, &exp, sizeof exp);
            if (rr == (ssize_t)sizeof exp) {
                R.event_timer_wakeups++;
                R.kernel_timer_wakeups++;
            }
            wake = now_ns();
            ejit = wake - R.event_deadline_ns;
            break;
        }
        R.events++;
        int64_t awake_ns = wake - interval_start_wall;
        if (awake_ns < 0) awake_ns = 0;
        R.awake_wall_ns += awake_ns;
        jit_push(&R.ev_jit, &R.n_ev_jit, (size_t)n, ejit);
        emit_event_row(out, P_BASELINE, i, cum_ms, T->idle[i], T->mode[i],
                       wake, ejit, -1, "awake", -1, -1, -1, 0, awake_ns);
        i++;
        if (i < n) {
            cum_ms += T->idle[i];
            R.event_deadline_ns = R.base_wall_ns + ms_to_wall_ns(scale, cum_ms);
            tfd_arm_abs(R.ev_tfd, R.event_deadline_ns);
            interval_start_wall = wake;
        } else {
            R.wall_end_ns = wake;
            tfd_disarm(R.ev_tfd);
        }
    }
done:
    close(R.ev_tfd);
    close(R.epfd);
    jstat_t ej = jitter_stats(R.ev_jit, R.n_ev_jit);
    jstat_t tj = jitter_stats(R.tm_jit, R.n_tm_jit);
    int64_t wall_total = R.wall_end_ns - R.wall_start_ns;
    if (wall_total < 1) wall_total = 1;
    double awake_frac = (double)R.awake_wall_ns / (double)wall_total;
    double sleep_frac = 0.0;
    if (!g_quiet)
        fprintf(stderr, "[realtime] policy=%-9s events=%d suspends=0 jitter_p50=%.1fus p99=%.1fus max=%.1fus sleep_frac=0.0000 timer_wakeups=0\n",
                policy_name(P_BASELINE), n,
                (double)ej.p50 / 1000.0, (double)ej.p99 / 1000.0, (double)ej.max / 1000.0);
    realtime_store_summary(P_BASELINE, T, scfg, scale, fixed_override_ms, &R, ej, tj,
                           wall_total, awake_frac, sleep_frac);
    free(R.ev_jit);
    free(R.tm_jit);
    return 0;
}

/* ------------------------------------------------------------------------- */
/* LR predictor: offline OLS fit (as in src/simulate.c), real-time replay    */
/* ------------------------------------------------------------------------- */
static int run_lr_policy(const trace_t *T, const sim_cfg_t *scfg,
                         double scale, ua_ms_t fixed_override_ms, FILE *out)
{
    run_t R;
    memset(&R, 0, sizeof R);
    R.policy = P_LR;
    R.scale = scale;
    int n = T->n;
    R.ev_jit = (int64_t *)malloc((size_t)n * sizeof(int64_t));
    R.tm_jit = (int64_t *)malloc((size_t)n * sizeof(int64_t));
    if (!R.ev_jit || !R.tm_jit) { free(R.ev_jit); free(R.tm_jit); return -1; }

    double *gaps = (double *)malloc((size_t)n * sizeof(double));
    if (!gaps) { free(R.ev_jit); free(R.tm_jit); return -1; }
    for (int i = 0; i < n; i++) gaps[i] = (double)T->idle[i];
    lr_predictor_t lr;
    lr_init(&lr, NULL);
    if (n >= 5) lr_fit(&lr, gaps, n);     /* offline fit exactly as the simulator */
    free(gaps);

    R.epfd = epoll_create1(0);
    R.ev_tfd = timerfd_create(CLOCK_MONOTONIC, TFD_NONBLOCK | TFD_CLOEXEC);
    R.pol_tfd = timerfd_create(CLOCK_MONOTONIC, TFD_NONBLOCK | TFD_CLOEXEC);
    if (R.epfd < 0 || R.ev_tfd < 0 || R.pol_tfd < 0) {
        perror("timerfd/epoll");
        free(R.ev_jit); free(R.tm_jit);
        return -1;
    }
    struct epoll_event ev;
    ev.events = EPOLLIN; ev.data.fd = R.ev_tfd;
    epoll_ctl(R.epfd, EPOLL_CTL_ADD, R.ev_tfd, &ev);
    ev.events = EPOLLIN; ev.data.fd = R.pol_tfd;
    epoll_ctl(R.epfd, EPOLL_CTL_ADD, R.pol_tfd, &ev);

    R.base_wall_ns = now_ns();
    R.wall_start_ns = R.base_wall_ns;
    int64_t cum_ms = T->idle[0];
    R.event_deadline_ns = R.base_wall_ns + ms_to_wall_ns(scale, cum_ms);
    tfd_arm_abs(R.ev_tfd, R.event_deadline_ns);
    int64_t interval_start_wall = R.base_wall_ns;

    /* initial prediction (same state as simulate.c at i = 0) */
    double pred = lr_predict(&lr);

    int i = 0;
    while (i < n) {
        int suspend_now = (pred >= (double)scfg->t_be);
        int suspended = 0;         /* entered suspend state this interval */
        int pred_woke = 0;
        int64_t suspend_start = 0, pred_wake_wall = 0;
        int64_t timer_jitter = -1;
        int64_t interval_start = interval_start_wall;
        int64_t event_wake = 0, event_jit = 0;

        if (suspend_now) {
            suspended = 1;
            int64_t now0 = now_ns();
            suspend_start = now0 > interval_start ? now0 : interval_start;
            R.last_sleep_virt_ms = 0;
            R.pol_deadline_ns = interval_start_wall +
                (int64_t)llround(pred * scale * (double)NS_PER_MS);
            R.pol_armed = 1;
            tfd_arm_abs(R.pol_tfd, R.pol_deadline_ns);
            R.suspends++;
        } else {
            R.pol_armed = 0;
        }

        while (1) {
            struct epoll_event evs[4];
            int rc = epoll_wait(R.epfd, evs, 4, -1);
            if (rc < 0) {
                if (errno == EINTR) continue;
                perror("epoll_wait");
                R.wall_end_ns = now_ns();
                goto done;
            }
            int ev_r = 0, pol_r = 0;
            for (int k = 0; k < rc; k++) {
                if (evs[k].data.fd == R.ev_tfd) ev_r = 1;
                else if (evs[k].data.fd == R.pol_tfd) pol_r = 1;
            }
            if (ev_r && pol_r && R.pol_armed) {
                if (R.pol_deadline_ns < R.event_deadline_ns) ev_r = 0;
                else pol_r = 0;
            }
            if (pol_r) {
                uint64_t exp = 0;
                ssize_t rr = read(R.pol_tfd, &exp, sizeof exp);
                if (rr == (ssize_t)sizeof exp) {
                    R.policy_timer_wakeups++;
                    R.kernel_timer_wakeups++;
                }
                pred_wake_wall = now_ns();
                timer_jitter = pred_wake_wall - R.pol_deadline_ns;
                R.pol_armed = 0;
                pred_woke = 1;
            }
            if (ev_r) {
                uint64_t exp = 0;
                ssize_t rr = read(R.ev_tfd, &exp, sizeof exp);
                if (rr == (ssize_t)sizeof exp) {
                    R.event_timer_wakeups++;
                    R.kernel_timer_wakeups++;
                }
                event_wake = now_ns();
                event_jit = event_wake - R.event_deadline_ns;
                break;
            }
        }

        R.events++;
        int64_t sleep_ns = 0, awake_ns = 0;
        if (suspended) {
            int64_t woke_at = pred_woke ? pred_wake_wall : event_wake;
            sleep_ns = woke_at - suspend_start;
            if (sleep_ns < 0) sleep_ns = 0;
            int64_t awake_pre = suspend_start - interval_start;
            int64_t awake_post = event_wake - woke_at;
            if (awake_pre < 0) awake_pre = 0;
            if (awake_post < 0) awake_post = 0;
            awake_ns = awake_pre + awake_post;
            R.sleep_wall_ns += sleep_ns;
            R.awake_wall_ns += awake_ns;
        } else {
            awake_ns = event_wake - interval_start;
            if (awake_ns < 0) awake_ns = 0;
            R.awake_wall_ns += awake_ns;
        }
        jit_push(&R.ev_jit, &R.n_ev_jit, (size_t)n, event_jit);
        if (timer_jitter >= 0) jit_push(&R.tm_jit, &R.n_tm_jit, (size_t)n, timer_jitter);

        /* unprofitable if the observed gap is shorter than T_be (simulator rule) */
        ua_ms_t vgap = wall_to_virt_ms(R.base_wall_ns, scale, event_wake) -
                       wall_to_virt_ms(R.base_wall_ns, scale, interval_start_wall);
        if (suspend_now && vgap < (ua_ms_t)scfg->t_be) R.unprofitable++;

        const char *decision;
        if (!suspend_now) decision = "awake";
        else if (pred_woke) decision = "pred_wake";
        else decision = "suspend_resume";

        ua_ms_t pred_ms = (ua_ms_t)llround(pred);
        emit_event_row(out, P_LR, i, cum_ms, T->idle[i], T->mode[i],
                       event_wake, event_jit, pred_ms, decision,
                       -1, -1, timer_jitter, sleep_ns, awake_ns);

        lr_observe(&lr, (double)vgap);
        pred = lr_predict(&lr);

        i++;
        if (i < n) {
            cum_ms += T->idle[i];
            R.event_deadline_ns = R.base_wall_ns + ms_to_wall_ns(scale, cum_ms);
            tfd_arm_abs(R.ev_tfd, R.event_deadline_ns);
            interval_start_wall = event_wake;
            tfd_disarm(R.pol_tfd);    /* clear any stale prediction timer */
            R.pol_armed = 0;
        } else {
            R.wall_end_ns = event_wake;
            tfd_disarm(R.ev_tfd);
            tfd_disarm(R.pol_tfd);
            R.pol_armed = 0;
        }
    }
done:
    close(R.ev_tfd);
    close(R.pol_tfd);
    close(R.epfd);
    jstat_t ej = jitter_stats(R.ev_jit, R.n_ev_jit);
    jstat_t tj = jitter_stats(R.tm_jit, R.n_tm_jit);
    int64_t wall_total = R.wall_end_ns - R.wall_start_ns;
    if (wall_total < 1) wall_total = 1;
    double awake_frac = (double)R.awake_wall_ns / (double)wall_total;
    double sleep_frac = (double)R.sleep_wall_ns / (double)wall_total;
    if (!g_quiet)
        fprintf(stderr, "[realtime] policy=%-9s events=%d suspends=%llu jitter_p50=%.1fus p99=%.1fus max=%.1fus sleep_frac=%.4f timer_wakeups=%llu\n",
                policy_name(P_LR), n, (unsigned long long)R.suspends,
                (double)ej.p50 / 1000.0, (double)ej.p99 / 1000.0, (double)ej.max / 1000.0,
                sleep_frac, (unsigned long long)R.policy_timer_wakeups);
    realtime_store_summary(P_LR, T, scfg, scale, fixed_override_ms, &R, ej, tj,
                           wall_total, awake_frac, sleep_frac);
    free(R.ev_jit);
    free(R.tm_jit);
    return 0;
}

/* ------------------------------------------------------------------------- */
/* Summary storage + writer (populated once per policy run)                  */
/* ------------------------------------------------------------------------- */
typedef struct {
    int       valid;
    policy_t  pol;
    int       events;
    uint64_t  kernel_timer_wakeups, event_timer_wakeups, policy_timer_wakeups;
    uint64_t  suspends, unprofitable, inhibited_events;
    jstat_t   ej, tj;
    int64_t   wall_total, awake_wall, sleep_wall;
    double    awake_frac, sleep_frac;
    ua_ms_t   t_be;
    double    scale;
    cpu_snap_t cpu_before, cpu_after;
    rapl_snap_t rapl_before, rapl_after;
    cpuidle_snap_t idle_before, idle_after;
} stored_summary_t;

static stored_summary_t g_sum;

static void realtime_store_summary(policy_t pol,
                            const trace_t *T, const sim_cfg_t *scfg,
                            double scale, ua_ms_t fixed_override_ms,
                            const run_t *R, jstat_t ej, jstat_t tj,
                            int64_t wall_total, double awake_frac,
                            double sleep_frac)
{
    (void)T; (void)fixed_override_ms;
    g_sum.valid = 1;
    g_sum.pol = pol;
    g_sum.events = (int)R->events;
    g_sum.kernel_timer_wakeups = R->kernel_timer_wakeups;
    g_sum.event_timer_wakeups = R->event_timer_wakeups;
    g_sum.policy_timer_wakeups = R->policy_timer_wakeups;
    g_sum.suspends = R->suspends;
    g_sum.unprofitable = R->unprofitable;
    g_sum.inhibited_events = R->inhibited_events;
    g_sum.ej = ej;
    g_sum.tj = tj;
    g_sum.wall_total = wall_total;
    g_sum.awake_wall = R->awake_wall_ns;
    g_sum.sleep_wall = R->sleep_wall_ns;
    g_sum.awake_frac = awake_frac;
    g_sum.sleep_frac = sleep_frac;
    g_sum.t_be = (ua_ms_t)scfg->t_be;
    g_sum.scale = scale;
}

static void csv_value(FILE *f, const char *s)
{
    if (strchr(s, ',') || strchr(s, '"') || strchr(s, '\n')) {
        fputc('"', f);
        for (const char *p = s; *p; p++) {
            if (*p == '"') fputc('"', f);
            fputc(*p, f);
        }
        fputc('"', f);
    } else {
        fputs(s, f);
    }
}

static void emit_kv(FILE *sf, policy_t pol, const char *key, const char *val)
{
    fprintf(sf, "%s,", policy_name(pol));
    csv_value(sf, key);
    fputc(',', sf);
    csv_value(sf, val);
    fputc('\n', sf);
}

static void emit_kv_i64(FILE *sf, policy_t pol, const char *key, long long v)
{
    char buf[64];
    snprintf(buf, sizeof buf, "%lld", v);
    emit_kv(sf, pol, key, buf);
}

static void emit_kv_d(FILE *sf, policy_t pol, const char *key, double v, int prec)
{
    char buf[64];
    snprintf(buf, sizeof buf, "%.*f", prec, v);
    emit_kv(sf, pol, key, buf);
}

static void emit_summary(FILE *sf, const char *trace_path, const char *cfg_path,
                         const char *out_path, const sim_cfg_t *scfg,
                         int n_events_total, ua_ms_t fixed_override_ms)
{
    if (!sf || !g_sum.valid) return;
    const stored_summary_t *s = &g_sum;
    policy_t pol = s->pol;
    emit_kv(sf, pol, "trace", trace_path);
    emit_kv(sf, pol, "config", cfg_path);
    emit_kv(sf, pol, "out", out_path ? out_path : "-");
    emit_kv(sf, pol, "workload", scfg->workload);
    emit_kv(sf, pol, "platform", scfg->platform);
    emit_kv_d(sf, pol, "time_scale", s->scale, 6);
    emit_kv_i64(sf, pol, "events", s->events);
    emit_kv_i64(sf, pol, "trace_events_total", n_events_total);
    emit_kv_i64(sf, pol, "kernel_timer_wakeups", (long long)s->kernel_timer_wakeups);
    emit_kv_i64(sf, pol, "event_timer_wakeups", (long long)s->event_timer_wakeups);
    emit_kv_i64(sf, pol, "policy_timer_wakeups", (long long)s->policy_timer_wakeups);
    emit_kv_i64(sf, pol, "suspends", (long long)s->suspends);
    emit_kv_i64(sf, pol, "unprofitable", (long long)s->unprofitable);
    emit_kv_i64(sf, pol, "inhibited_events", (long long)s->inhibited_events);
    emit_kv_i64(sf, pol, "event_jitter_samples", (long long)s->ej.n);
    emit_kv_d(sf, pol, "event_jitter_mean_ns", s->ej.mean, 1);
    emit_kv_i64(sf, pol, "event_jitter_p50_ns", (long long)s->ej.p50);
    emit_kv_i64(sf, pol, "event_jitter_p95_ns", (long long)s->ej.p95);
    emit_kv_i64(sf, pol, "event_jitter_p99_ns", (long long)s->ej.p99);
    emit_kv_i64(sf, pol, "event_jitter_max_ns", (long long)s->ej.max);
    emit_kv_i64(sf, pol, "timer_jitter_samples", (long long)s->tj.n);
    emit_kv_d(sf, pol, "timer_jitter_mean_ns", s->tj.mean, 1);
    emit_kv_i64(sf, pol, "timer_jitter_p50_ns", (long long)s->tj.p50);
    emit_kv_i64(sf, pol, "timer_jitter_p95_ns", (long long)s->tj.p95);
    emit_kv_i64(sf, pol, "timer_jitter_p99_ns", (long long)s->tj.p99);
    emit_kv_i64(sf, pol, "timer_jitter_max_ns", (long long)s->tj.max);
    emit_kv_i64(sf, pol, "wall_total_ns", (long long)s->wall_total);
    emit_kv_i64(sf, pol, "awake_wall_ns", (long long)s->awake_wall);
    emit_kv_i64(sf, pol, "sleep_wall_ns", (long long)s->sleep_wall);
    emit_kv_d(sf, pol, "active_wait_frac", s->awake_frac, 6);
    emit_kv_d(sf, pol, "sleep_state_frac", s->sleep_frac, 6);
    double sleep_virt_ms = (double)s->sleep_wall / (s->scale * (double)NS_PER_MS);
    double idle_virt_ms  = (double)s->wall_total / (s->scale * (double)NS_PER_MS);
    emit_kv_d(sf, pol, "sleep_virtual_ms", sleep_virt_ms, 3);
    emit_kv_d(sf, pol, "idle_virtual_ms", idle_virt_ms, 3);

    double du = s->cpu_after.user_s - s->cpu_before.user_s;
    double ds = s->cpu_after.sys_s - s->cpu_before.sys_s;
    if (du < 0) du = 0;
    if (ds < 0) ds = 0;
    emit_kv_d(sf, pol, "cpu_user_ms", du * 1000.0, 3);
    emit_kv_d(sf, pol, "cpu_sys_ms", ds * 1000.0, 3);
    emit_kv_d(sf, pol, "cpu_total_ms", (du + ds) * 1000.0, 3);
    emit_kv_i64(sf, pol, "rss_kb", s->cpu_after.vm_rss_kb);
    emit_kv_i64(sf, pol, "rss_hwm_kb", s->cpu_after.vm_hwm_kb);
    emit_kv_i64(sf, pol, "maxrss_kb", s->cpu_after.maxrss_kb);
    emit_kv_i64(sf, pol, "voluntary_ctxt_switches",
                (long long)(s->cpu_after.nvcsw - s->cpu_before.nvcsw));
    emit_kv_i64(sf, pol, "involuntary_ctxt_switches",
                (long long)(s->cpu_after.nivcsw - s->cpu_before.nivcsw));
    emit_kv_d(sf, pol, "p_idle_mw", scfg->p_idle_mw, 4);
    emit_kv_d(sf, pol, "p_sleep_mw", scfg->p_sleep_mw, 6);
    emit_kv_d(sf, pol, "e_tr_mj", scfg->e_tr_mj, 4);
    emit_kv_d(sf, pol, "tau_tr_ms", scfg->tau_tr_ms, 2);
    emit_kv_i64(sf, pol, "t_be_ms", (long long)s->t_be);
    emit_kv_i64(sf, pol, "fixed_ms", (long long)(fixed_override_ms > 0 ? fixed_override_ms
                                                : (ua_ms_t)scfg->fixed_ms));
    emit_kv_i64(sf, pol, "amort_k", scfg->amort_k);
    emit_kv_d(sf, pol, "amort_tol", scfg->amort_tol, 3);

    /* RAPL */
    int rapl_ok = s->rapl_before.available && s->rapl_after.available;
    emit_kv_i64(sf, pol, "rapl_available", rapl_ok);
    if (rapl_ok) {
        emit_kv(sf, pol, "rapl_note", "");
        emit_kv_i64(sf, pol, "rapl_zones", s->rapl_after.ndom);
        unsigned long long total_uj = 0;
        for (int i = 0; i < s->rapl_after.ndom && i < MAX_ZONES; i++) {
            char key[64], val[64];
            unsigned long long d = rapl_delta(&s->rapl_before, &s->rapl_after, i);
            snprintf(key, sizeof key, "rapl_zone%d_name", i);
            emit_kv(sf, pol, key, s->rapl_after.name[i]);
            snprintf(key, sizeof key, "rapl_zone%d_delta_uj", i);
            snprintf(val, sizeof val, "%llu", d);
            emit_kv(sf, pol, key, val);
            if (s->rapl_after.top[i]) total_uj += d;
        }
        double wall_s = (double)s->wall_total / (double)NS_PER_S;
        double avg_mw = wall_s > 0 ? ((double)total_uj / 1e3) / wall_s : 0.0;
        char val[64];
        snprintf(val, sizeof val, "%llu", total_uj);
        emit_kv(sf, pol, "rapl_total_uj", val);
        snprintf(val, sizeof val, "%.4f", avg_mw);
        emit_kv(sf, pol, "rapl_avg_power_mw", val);
    } else {
        const char *note = s->rapl_before.note[0] ? s->rapl_before.note
                          : (s->rapl_after.note[0] ? s->rapl_after.note : "unavailable");
        emit_kv(sf, pol, "rapl_note", note);
        emit_kv_i64(sf, pol, "rapl_zones", 0);
        emit_kv_i64(sf, pol, "rapl_total_uj", 0);
        emit_kv_d(sf, pol, "rapl_avg_power_mw", 0.0, 4);
    }

    /* cpuidle */
    int idle_ok = s->idle_before.available && s->idle_after.available;
    emit_kv_i64(sf, pol, "cpuidle_available", idle_ok);
    if (idle_ok) {
        emit_kv(sf, pol, "cpuidle_note", s->idle_after.note);
        emit_kv(sf, pol, "cpuidle_path", s->idle_after.path);
        emit_kv(sf, pol, "cpuidle_governor", s->idle_after.governor);
        emit_kv(sf, pol, "cpuidle_driver", s->idle_after.driver);
        emit_kv_i64(sf, pol, "cpuidle_states", s->idle_after.nstates);
        unsigned long long tot_usage = 0, tot_time = 0;
        for (int i = 0; i < s->idle_after.nstates && i < MAX_CSTATES; i++) {
            char key[64], val[64];
            int found = -1;
            for (int j = 0; j < s->idle_before.nstates; j++)
                if (!strcmp(s->idle_before.st_name[j], s->idle_after.st_name[i])) { found = j; break; }
            snprintf(key, sizeof key, "cpuidle_state%d_name", i);
            emit_kv(sf, pol, key, s->idle_after.st_name[i]);
            unsigned long long ub = (found >= 0 && s->idle_before.has_usage[found]) ? s->idle_before.st_usage[found] : 0;
            unsigned long long ua = s->idle_after.has_usage[i] ? s->idle_after.st_usage[i] : 0;
            unsigned long long tb = (found >= 0 && s->idle_before.has_time[found]) ? s->idle_before.st_time_us[found] : 0;
            unsigned long long ta = s->idle_after.has_time[i] ? s->idle_after.st_time_us[i] : 0;
            unsigned long long du = (s->idle_after.has_usage[i] && ua >= ub) ? ua - ub : 0;
            unsigned long long dt = (s->idle_after.has_time[i] && ta >= tb) ? ta - tb : 0;
            snprintf(key, sizeof key, "cpuidle_state%d_usage_before", i);
            snprintf(val, sizeof val, "%llu", ub);
            emit_kv(sf, pol, key, val);
            snprintf(key, sizeof key, "cpuidle_state%d_usage_after", i);
            snprintf(val, sizeof val, "%llu", ua);
            emit_kv(sf, pol, key, val);
            snprintf(key, sizeof key, "cpuidle_state%d_usage_delta", i);
            snprintf(val, sizeof val, "%llu", du);
            emit_kv(sf, pol, key, val);
            snprintf(key, sizeof key, "cpuidle_state%d_time_us_before", i);
            snprintf(val, sizeof val, "%llu", tb);
            emit_kv(sf, pol, key, val);
            snprintf(key, sizeof key, "cpuidle_state%d_time_us_after", i);
            snprintf(val, sizeof val, "%llu", ta);
            emit_kv(sf, pol, key, val);
            snprintf(key, sizeof key, "cpuidle_state%d_time_us_delta", i);
            snprintf(val, sizeof val, "%llu", dt);
            emit_kv(sf, pol, key, val);
            tot_usage += du;
            tot_time += dt;
        }
        emit_kv_i64(sf, pol, "cpuidle_total_usage_delta", (long long)tot_usage);
        emit_kv_i64(sf, pol, "cpuidle_total_time_us_delta", (long long)tot_time);
    } else {
        const char *note = s->idle_before.note[0] ? s->idle_before.note
                          : (s->idle_after.note[0] ? s->idle_after.note : "unavailable");
        emit_kv(sf, pol, "cpuidle_note", note);
        emit_kv(sf, pol, "cpuidle_path", "");
        emit_kv(sf, pol, "cpuidle_governor", "unknown");
        emit_kv(sf, pol, "cpuidle_driver", "unknown");
        emit_kv_i64(sf, pol, "cpuidle_states", 0);
        emit_kv_i64(sf, pol, "cpuidle_total_usage_delta", 0);
        emit_kv_i64(sf, pol, "cpuidle_total_time_us_delta", 0);
    }
    g_sum.valid = 0;
}

/* ------------------------------------------------------------------------- */
/* main                                                                      */
/* ------------------------------------------------------------------------- */
static void usage(const char *prog)
{
    fprintf(stderr,
        "usage: %s <trace> <config> [options]\n"
        "  --policy NAME     baseline|fixed3|fixed5|fixed|fixed_tbe|lr|uatimer|all (default uatimer)\n"
        "  --time-scale S    wall seconds per trace second (default 1.0; 0.01 = 100x faster)\n"
        "  --fixed-ms N      timeout for --policy fixed (default config fixed_ms)\n"
        "  --max-events N    replay only the first N trace events (default all)\n"
        "  --out FILE        per-event CSV path ('-' = stdout, default)\n"
        "  --summary FILE    summary CSV path (policy,key,value rows)\n"
        "  --quiet           suppress the human-readable summary\n"
        "\n"
        "This is a Linux OS timer testbed (timerfd/epoll, getrusage); it does\n"
        "not measure device power (mW/mJ).\n", prog);
}

int main(int argc, char **argv)
{
    if (argc < 3) { usage(argv[0]); return 2; }
    const char *trace_path = argv[1];
    const char *cfg_path   = argv[2];

    const char *policy_str = "uatimer";
    double scale = 1.0;
    ua_ms_t fixed_override_ms = 0;
    int max_events = 0;
    const char *out_path = "-";
    const char *summary_path = NULL;
    int quiet = 0;

    for (int a = 3; a < argc; a++) {
        if (!strcmp(argv[a], "--policy") && a + 1 < argc) policy_str = argv[++a];
        else if (!strcmp(argv[a], "--time-scale") && a + 1 < argc) scale = atof(argv[++a]);
        else if (!strcmp(argv[a], "--fixed-ms") && a + 1 < argc) fixed_override_ms = (ua_ms_t)atoll(argv[++a]);
        else if (!strcmp(argv[a], "--max-events") && a + 1 < argc) max_events = atoi(argv[++a]);
        else if (!strcmp(argv[a], "--out") && a + 1 < argc) out_path = argv[++a];
        else if (!strcmp(argv[a], "--summary") && a + 1 < argc) summary_path = argv[++a];
        else if (!strcmp(argv[a], "--quiet")) quiet = 1;
        else if (!strcmp(argv[a], "--help") || !strcmp(argv[a], "-h")) { usage(argv[0]); return 0; }
        else { fprintf(stderr, "unknown option: %s\n", argv[a]); usage(argv[0]); return 2; }
    }
    g_quiet = quiet;
    if (!(scale > 0.0) || !isfinite(scale)) {
        fprintf(stderr, "error: --time-scale must be a positive number\n");
        return 2;
    }

    sim_cfg_t scfg;
    cfg_defaults(&scfg);
    if (read_cfg(cfg_path, &scfg) != 0) {
        fprintf(stderr, "error: cannot read config %s: %s\n", cfg_path, strerror(errno));
        return 1;
    }
    ua_config_t ucfg;
    cfg_to_ua(&scfg, &ucfg);

    static trace_t T;
    if (load_trace(trace_path, &T) != 0) return 1;
    if (max_events > 0 && max_events < T.n) T.n = max_events;
    if (T.n <= 0) { fprintf(stderr, "error: empty trace\n"); return 1; }

    policy_t single = P_UATIMER;
    int is_all = 0;
    if (parse_policy(policy_str, &single, &is_all) != 0) {
        fprintf(stderr, "error: unknown policy '%s'\n", policy_str);
        return 2;
    }
    policy_t seq[MAX_POLICIES];
    int nseq = 0;
    if (is_all) {
        seq[nseq++] = P_BASELINE;
        seq[nseq++] = P_FIXED3;
        seq[nseq++] = P_FIXED5;
        seq[nseq++] = P_FIXED_TBE;
        seq[nseq++] = P_LR;
        seq[nseq++] = P_UATIMER;
    } else {
        seq[nseq++] = single;
    }

    FILE *out = stdout;
    if (strcmp(out_path, "-") != 0) {
        out = fopen(out_path, "w");
        if (!out) {
            fprintf(stderr, "error: cannot open --out %s: %s\n", out_path, strerror(errno));
            return 1;
        }
    }
    FILE *sf = NULL;
    if (summary_path) {
        sf = fopen(summary_path, "w");
        if (!sf) {
            fprintf(stderr, "error: cannot open --summary %s: %s\n", summary_path, strerror(errno));
            if (out != stdout) fclose(out);
            return 1;
        }
        fprintf(sf, "policy,key,value\n");
    }

    if (out == stdout) {
        /* keep stdout clean CSV when no file is given */
        fprintf(stdout, "policy,event_idx,scheduled_trace_ms,idle_ms,mode,event_wall_ns,"
                        "event_jitter_ns,t_eff_ms,decision,t_hat_ms,next_t_eff_ms,"
                        "timer_jitter_ns,sleep_wall_ns,awake_wall_ns\n");
    } else {
        fprintf(out, "policy,event_idx,scheduled_trace_ms,idle_ms,mode,event_wall_ns,"
                     "event_jitter_ns,t_eff_ms,decision,t_hat_ms,next_t_eff_ms,"
                     "timer_jitter_ns,sleep_wall_ns,awake_wall_ns\n");
    }

    int rc_all = 0;
    for (int pi = 0; pi < nseq; pi++) {
        policy_t pol = seq[pi];
        /* per-policy telemetry snapshots */
        cpu_snap_t cb, ca;
        rapl_snap_t rb, ra;
        cpuidle_snap_t ib, ia;
        cpu_snapshot(&cb);
        rapl_snapshot(&rb);
        cpuidle_snapshot(&ib);

        int rc;
        if (pol == P_BASELINE) {
            rc = run_baseline(&T, &scfg, scale, fixed_override_ms, out);
        } else if (pol == P_LR) {
            rc = run_lr_policy(&T, &scfg, scale, fixed_override_ms, out);
        } else {
            rc = run_expiry_policy(&T, &scfg, &ucfg, pol, scale,
                                   fixed_override_ms, 0, out);
        }
        cpu_snapshot(&ca);
        rapl_snapshot(&ra);
        cpuidle_snapshot(&ia);

        if (rc != 0) { rc_all = 1; break; }
        g_sum.cpu_before = cb;
        g_sum.cpu_after = ca;
        g_sum.rapl_before = rb;
        g_sum.rapl_after = ra;
        g_sum.idle_before = ib;
        g_sum.idle_after = ia;
        emit_summary(sf, trace_path, cfg_path, out_path, &scfg, T.n, fixed_override_ms);
    }

    if (out != stdout) fclose(out);
    if (sf) fclose(sf);
    return rc_all;
}
