#!/usr/bin/env python3
"""Machine verification of Theorem 1 and Theorem 2 (symbolic + numeric).

Theorem 1 (competitive ratio and regime boundary) and Theorem 2 (memory-regret
trade-off) are derived in the manuscript.  This script checks every algebraic
step with SymPy and searches numerically for counterexamples:

  T1a  fixed-threshold worst-case competitive ratio rho(T) and its minimiser
  T1b  adversarial lower bound 2 - P_s/P_i for any deterministic causal policy
  T1c  regime-boundary identity  E[e(d,T)-e(d,f)] = q[ Int_f^T S - b(F(T)-F(f)) ]
       on parametric distributions (two-point, exponential, uniform, Pareto)
  T1d  optimality condition S(T*) = b f(T*) and curvature for Pareto
  T2a  finite-state resolution lower bound: curvature floor, spacing argument,
       bound  q b / (2048 S^2)  for S = 2^m states
  T2b  sample-complexity upper side: Hoeffding/union bound constant check
  T1e  identity applied to the actual 20 browsing traces and to the EMWA/
       floor policy difference (matches the simulator's A1 - A0)

Outputs results/theory_verification.json and prints a digest.

SPDX-License-Identifier: Apache-2.0
"""
import csv
import json
import math
import os
import random
import sys

import numpy as np
import sympy as sp

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RES = os.path.join(ROOT, "results")

CHECKS = []


def check(cid, ok, detail):
    CHECKS.append({"id": cid, "status": "pass" if ok else "FAIL", "detail": detail})
    print(f"[{'PASS' if ok else 'FAIL'}] {cid}: {detail}")
    return ok


# --------------------------------------------------------------------------
# symbolic model: q = P_i - P_s, K = 1000 E_tr, b = K / q
# e(d,T) = P_i min(d,T) + 1[d>T] (K + P_s (d-T))        (mW * ms)
# --------------------------------------------------------------------------
P_i, P_s, K, T, d, f, b, q = sp.symbols("P_i P_s K T d f b q", positive=True)
q_expr = P_i - P_s


def t1a_symbolic():
    # ratio on the two supersingular branches
    # branch d>T: (P_i T + K + P_s (d-T)) / (K + P_s d) ; decreasing in d -> sup at d=T+
    r_hi = sp.simplify((P_i * T + K + P_s * (d - T)) / (K + P_s * d))
    r_hi_at_T = sp.simplify(r_hi.subs(d, T))
    expect = sp.simplify((K + P_i * T) / (K + P_s * T))
    ok1 = sp.simplify(r_hi_at_T - expect) == 0
    # d/dd of r_hi is negative for P_s > 0 (constant when P_s = 0)
    dr = sp.factor(sp.diff(r_hi, d))
    ok2 = sp.simplify(dr - sp.simplify(-P_s * T * (P_i - P_s) / (K + P_s * d) ** 2)) == 0
    # branch T<d<=b: (P_i T + K + P_s(d-T))/(P_i d), decreasing in d -> sup at d=T+
    r_lo = sp.simplify((P_i * T + K + P_s * (d - T)) / (P_i * d))
    ok3 = sp.simplify(r_lo.subs(d, T) - (1 + K / (P_i * T))) == 0
    ok4 = sp.simplify(sp.diff(r_lo, d) - sp.simplify(-(K + (P_i - P_s) * T) / (P_i * d ** 2))) == 0
    # monotonicity of rho(T) = (K+P_i T)/(K+P_s T)
    rho = (K + P_i * T) / (K + P_s * T)
    ok5 = sp.simplify(sp.diff(rho, T) - K * (P_i - P_s) / (K + P_s * T) ** 2) == 0
    # value at T = b = K/q
    rho_b = sp.simplify(rho.subs(T, K / q_expr))
    ok6 = sp.simplify(rho_b - (2 - P_s / P_i)) == 0
    ok7 = ok1 and ok2 and ok3 and ok4 and ok5 and ok6
    check("T1a-fixed-threshold-ratio", ok7,
          "rho(T) = (K+P_i T)/(K+P_s T) for T>=b and 1+K/(P_i T) for T<=b, both decreasing/"
          "increasing towards T=b where rho(b) = 2 - P_s/P_i")
    return {"rho_at_b": str(rho_b)}


def t1b_lower_bound():
    # Any deterministic causal policy chooses T_t as a function of the past.
    # The adversary answers d_t = T_t + eps.  Termwise ratio -> (K + P_i T_t)/(K + P_s T_t),
    # which is >= rho(b) for every T_t >= b (and > rho(b) for T_t < b, by T1a).
    # verify numerically that (K + P_i T)/(K + P_s T) >= 2 - P_s/P_i for T >= b = K/q
    rng = random.Random(7)
    worst = 1e9
    n = 0
    for _ in range(20000):
        pi = rng.uniform(1, 500)
        ps = rng.uniform(0, pi * 0.9)
        e = rng.uniform(0.001, 50)
        k = 1000 * e
        bb = k / (pi - ps)
        tt = bb * math.exp(rng.uniform(0, 6))
        ratio = (k + pi * tt) / (k + ps * tt)
        worst = min(worst, ratio - (2 - ps / pi))
        if tt < bb:
            pass
        n += 1
    ok = worst > -1e-12
    check("T1b-deterministic-lower-bound", ok,
          f"over {n} random (P_i,P_s,E_tr,T>=b) draws, (K+P_i T)/(K+P_s T) - (2-P_s/P_i) >= {worst:.3e}")
    return {"min_margin": worst}


def empirical_boundary_delta(samples, f_, T_):
    """Exact (non-asymptotic) identity on an empirical distribution.
    Left: (1/n) sum [e(d,T)-e(d,f)] / q * 1000?  Work in mW*ms with q = 1.
    We verify with unit q: e_q=1(d,T) = P_i' min(d,T) + 1[d>T](b + P_s'(d-T)) ...
    Simpler: use the distribution-free identity with b only, q factored out:
      Delta/q = Int_f^T S(x) dx - b (F(T) - F(f)).
    Using the empirical survival (1/n) sum 1[d>x], both sides are computed exactly.
    """
    s = np.asarray(samples, float)
    n = len(s)
    # left: (1/n) sum [ e(d,T)-e(d,f) ] / q  where e/q = (P_i/q) min(d,T) + 1[d>T](b + (P_s/q)(d-T))
    # choose P_i/q = 2, P_s/q = 1: then e/q = 2 min(d,T) + 1[d>T](b + (d-T))
    def eq(dd, TT):
        return 2.0 * np.minimum(dd, TT) + (dd > TT) * (b_ + dd - TT)
    left = float(np.mean(eq(s, T_) - eq(s, f_)))
    # right: Int_f^T S(x) dx = mean[(min(d,T)-f)^+ - (d-T)^+] ... exact:
    #   Int_f^T S = (1/n) sum [ (min(d,T)-f)^+ - (d-T)^+ ]
    right = float(np.mean(np.clip(s - f_, 0, T_ - f_)) - 0.0)  # = mean[(min(s,T)-f)^+]
    right = right - b_ * float(np.mean((s > f_) & (s <= T_)))
    return left, right


def t1c_identity():
    global b_
    rng = random.Random(11)
    max_err = 0.0
    b_ = 3.7
    # empirical identity on random samples (covers any distribution shape)
    for trial in range(200):
        n = rng.randint(5, 400)
        kind = trial % 4
        if kind == 0:
            s = np.array([rng.gauss(8, 3) for _ in range(n)]).clip(0.01)
        elif kind == 1:
            s = np.array([rng.expovariate(1 / 5.0) for _ in range(n)])
        elif kind == 2:
            s = np.array([rng.choice([0.5, 12.0]) for _ in range(n)])
        else:
            s = np.array([7.0 * (1.0 - math.sqrt(rng.random())) for _ in range(n)])
        f_ = rng.uniform(0.5, 6.0)
        T_ = f_ + rng.uniform(0.5, 15.0)
        L, R = empirical_boundary_delta(s, f_, T_)
        max_err = max(max_err, abs(L - R))
    # symbolic check for exponential: S=exp(-x/mu), f(x)=exp(-x/mu)/mu
    mu = sp.symbols("mu", positive=True)
    x = sp.symbols("x", positive=True)
    S = sp.exp(-x / mu)
    dens = -sp.diff(S, x)          # positive density
    # choose b = mu/2, f = a mu, T = c mu; F(T)-F(f) = int_f^T dens
    a, c = sp.symbols("a c", positive=True)
    lhs = sp.integrate(S, (x, a * mu, c * mu)) - (mu / 2) * sp.integrate(dens, (x, a * mu, c * mu))
    # direct expectation with b=mu/2
    E1 = sp.integrate(sp.Integer(0) * dens, (x, 0, a * mu))  # d<=f contributes 0
    E2 = sp.integrate((x - (a * mu) - mu / 2) * dens, (x, a * mu, c * mu))
    E3 = sp.integrate(((c * mu) - (a * mu)) * dens, (x, c * mu, sp.oo))
    direct = sp.simplify(E2 + E3)
    sym_ok = sp.simplify(lhs - direct) == 0
    ok = max_err < 1e-9 and bool(sym_ok)
    check("T1c-regime-boundary-identity", ok,
          f"max |left-right| over 200 random empirical distributions = {max_err:.3e}; "
          f"symbolic exponential closed form matches: {bool(sym_ok)}")
    return {"max_abs_err": max_err, "symbolic_exponential": bool(sym_ok)}


def t1d_optimum():
    alpha = sp.symbols("alpha", positive=True)
    x = sp.symbols("x", positive=True)
    # Pareto survival on [b, inf): S(x) = (b/x)^alpha, f = -dS/dx
    S = (b / T) ** alpha
    dens = sp.simplify(-sp.diff((b / x) ** alpha, x))
    dens_T = sp.simplify(dens.subs(x, T))
    Cp = sp.simplify(S - b * dens_T)          # proportional to C'(T)
    Tstar = alpha * b
    ok1 = sp.simplify(Cp.subs(T, Tstar)) == 0
    # sign: C' < 0 for T < alpha b, > 0 for T > alpha b  (hazard alpha/T decreasing)
    ok2 = sp.simplify(sp.factor(Cp) - sp.simplify(sp.factor(b ** alpha * T ** (-alpha - 1) * (T - alpha * b)))) == 0
    Cpp = sp.simplify(sp.diff(Cp, T))
    curv = sp.simplify(Cpp.subs(T, Tstar))
    ok3 = sp.simplify(curv - 1 / (alpha ** (alpha + 1) * b)) == 0
    check("T1d-pareto-optimum", ok1 and ok2 and ok3,
          "for Pareto arrivals S(T)=(b/T)^alpha the unique static optimum is T* = alpha b and "
          "the curvature of E[e] there is q/(alpha^{alpha+1} b)")
    # check regime-boundary corollary: at f with mean residual life <= b the floor is optimal
    # Pareto mean residual life m(f) = f/(alpha-1) > b whenever f > (alpha-1)b, so a floor
    # below (alpha-1)b is beaten and a floor at/above is not -- verify with alpha=2: m(f)=f
    ok4 = sp.simplify(sp.integrate(((b / x) ** 2), (x, f, sp.oo)) / ((b / f) ** 2) - f) == 0
    check("T1d-mean-residual-life", ok4,
          "Pareto alpha=2: mean residual life at f is f, so the floor f=b is improved iff f>b*1")
    return {"Tstar": str(Tstar), "curvature": str(curv)}


def t2a_memory_lower_bound():
    # family F_alpha: Pareto with support b, shape alpha in [1.25, 2.0]
    # C''(T) = q alpha (1-alpha...) derive: for S=(b/T)^alpha:
    #   C''(T)/q = alpha b^alpha T^{-alpha-2} ((alpha+1) b - T)
    # min over alpha in [1.25,2], T in [b, 2b]
    al = sp.symbols("al", positive=True)
    curv = al * (b / T) ** al * ((al + 1) * b - T) / (b ** 2)   # C''/q in units 1/b
    # numerically find the minimum over the box
    fcurv = sp.lambdify((al, T), curv.subs(b, 1), "numpy")
    al_grid = np.linspace(1.25, 2.0, 301)
    T_grid = np.linspace(1.0, 2.0, 201)
    vals = fcurv(al_grid[:, None], T_grid[None, :])
    cmin = float(vals.min())
    ok1 = cmin >= 1.0 / 32.0
    # spacing: N = 2S+1 targets alpha_j = 1.25 + j*0.75/(2S), j=0..2S, spacing 0.75/(2S)
    # -> in threshold units T*_j = alpha_j b spacing 0.75 b/(2S) = 0.375 b/S
    # nearest-target distance > spacing/2 = 0.1875 b/S ; excess >= 1/2 cmin (dist)^2
    # with cmin>=1/32: excess >= q/(64 b) * (0.1875 b/S)^2 = q b * 0.0005493 / S^2 >= q b/(2048 S^2)
    coeff = 0.5 * (1 / 32.0) * (0.1875) ** 2
    ok2 = coeff >= 1.0 / 2048.0
    check("T2a-curvature-floor", ok1,
          f"min C''(T)/q over alpha in [1.25,2], T in [b,2b] = {cmin:.5f}/b >= 1/32 /b")
    check("T2a-pigeonhole-constant", ok2,
          f"half-curvature * (0.1875 b/S)^2 = {coeff:.6f} q b/S^2 >= q b/(2048 S^2)")
    # explicit counterexample search: for small S, try many output sets Theta (|Theta|=S)
    # and environments F_alpha (N=2S+1); verify max excess >= bound.
    rng = random.Random(23)
    n_test, n_ok = 0, 0
    worst_margin = 1e9
    for m in (1, 2, 3, 4, 5):
        S = 2 ** m
        N = 2 * S + 1
        alphas = [1.25 + (2.0 - 1.25) * j / (2 * S) for j in range(N)]
        # note: j=2S gives alpha=2.0; spacing 0.75/(2S)
        targets = [a for a in alphas]

        def ex(curve_a, th):
            # excess / (q b) at threshold th (in units of b) for environment alpha
            Ts = np.linspace(1.0, 2.0, 2001)
            c = al * 0  # placeholder
            return None
        # curve C_alpha(th)/q b = Int_b^th S + b S(th) ... compute numerically:
        def C(alpha, th):
            # C(T) = P_i Int_0^T S + K S(T) + P_s Int_T^inf S ; /(q b):
            # with b=1,K=q: P_i/q = 1 + P_s/q; normalize P_s=0 for shape only? keep P_s/q=1
            th = np.asarray(th, float)
            # Int_0^th S: S=1 on [0,1], (1/x)^a beyond
            int_0_th = np.where(th <= 1, th, 1.0 + np.where(th > 1, ((1.0) ** (1 - alpha)) * (th ** (1 - alpha) - 1) / (1 - alpha), 0.0))
            S_th = np.where(th <= 1, 1.0, th ** (-alpha))
            return int_0_th + 1.0 * S_th  # q b units, K/q = b =1
        for _ in range(200):
            thetas = sorted(rng.uniform(1.0, 2.0) for _ in range(S))
            worst = 0.0
            for a in targets:
                # nearest theta
                i = int(np.argmin([abs(t - a) for t in thetas]))
                d_ = abs(thetas[i] - a)
                # excess via Taylor with numeric second derivative bound is >= 1/2*(1/32)*d^2
                excess = C(a, thetas[i]) - C(a, a)
                worst = max(worst, excess)
            bound = 1.0 / (2048.0 * S * S)
            n_test += 1
            if worst >= bound - 1e-12:
                n_ok += 1
            worst_margin = min(worst_margin, worst - bound)
    check("T2a-counterexample-search", n_ok == n_test,
          f"{n_ok}/{n_test} random output sets of S states violate the lower bound; "
          f"minimum (worst excess - bound) over S in 2..32: {worst_margin:.3e}")
    return {"cmin": cmin, "coeff": coeff, "tests": n_test, "pass": n_ok}


def t2b_sample_complexity():
    # Hoeffding + union bound: with S candidate thresholds, losses in [0,B], n samples
    # P(R(th_hat) > min R + eps) <= S exp(-2 n eps^2 / B^2) = delta
    # => eps = B sqrt(ln(S/delta) / (2 n)).  Verify the algebra symbolically.
    B, n, S, delta, eps = sp.symbols("B n S delta eps", positive=True)
    eq = sp.Eq(S * sp.exp(-2 * n * eps ** 2 / B ** 2), delta)
    sol = sp.solve(eq, eps)
    ok = any(sp.simplify(s - B * sp.sqrt(sp.log(S / delta) / (2 * n))) == 0 for s in sol)
    check("T2b-union-bound", ok,
          "eps = B sqrt(ln(S/delta)/(2n)) solves S exp(-2 n eps^2/B^2) = delta")
    return {}


def workload_numbers():
    """Numbers for the three modeled platforms: b, T_be, competitive ratio, gap."""
    out = {}
    cfgs = {"web": "sim_web.cfg", "arvr": "sim_arvr.cfg", "sensing": "sim_sensing.cfg",
            "public_esp32": "sim_public_esp32.cfg"}
    for name, fn in cfgs.items():
        kv = {}
        for line in open(os.path.join(ROOT, "config", fn)):
            p = line.split()
            if len(p) == 2 and not p[0].startswith("#"):
                try:
                    kv[p[0]] = float(p[1])
                except ValueError:
                    pass
        pi, ps, e, tau = kv["p_idle_mw"], kv["p_sleep_mw"], kv["e_tr_mj"], kv["tau_tr_ms"]
        b_ = 1000.0 * e / (pi - ps)
        tbe_formula = max(tau, b_ - ps * tau / (pi - ps))
        rho = 2.0 - ps / pi
        out[name] = {"P_i_mW": pi, "P_s_mW": ps, "E_tr_mJ": e, "tau_tr_ms": tau,
                     "b_ms": round(b_, 4), "T_be_EQ1_ms": round(tbe_formula, 4),
                     "T_be_config_ms": kv.get("t_be"),
                     "floor_minus_b_ms": round(kv.get("t_be", 0) - b_, 4),
                     "worst_case_ratio": round(rho, 5)}
    return out


def trace_identity():
    """Apply the boundary identity to the 20 browsing traces and check that the
    EWMA-only (A0) vs floor-clamped EWMA (A1) energy difference of the simulator
    equals the identity evaluated at the EWMA thresholds."""
    traces = []
    for r in range(1, 21):
        p = os.path.join(ROOT, "traces", "campaign", f"web_r{r:02d}.trace")
        gaps = []
        for line in open(p):
            if line.startswith("#") or not line.strip():
                continue
            gaps.append(int(line.split()[0]))
        traces.append(gaps)
    kv = {}
    for line in open(os.path.join(ROOT, "config", "sim_web.cfg")):
        p = line.split()
        if len(p) == 2 and not p[0].startswith("#"):
            try:
                kv[p[0]] = float(p[1])
            except ValueError:
                pass
    pi, ps, e_tr, tbe, tmax = kv["p_idle_mw"], kv["p_sleep_mw"], kv["e_tr_mj"], int(kv["t_be"]), kv["t_max"]
    lam = kv["lambda"]
    floor = max(50.0, tbe)
    b_ = 1000.0 * e_tr / (pi - ps)
    q = pi - ps
    total_a1_minus_a0 = 0.0
    total_identity = 0.0
    bind_steps = 0
    max_err = 0.0
    for gaps in traces:
        hat = 1000.0
        e_a0 = 0.0
        e_a1 = 0.0
        id_sum = 0.0
        for d in gaps:
            T0 = min(max(hat, 1.0), tmax)
            T1 = min(max(hat, floor), tmax)
            def en(T):
                if d <= T:
                    return pi * d / 1000.0
                return pi * T / 1000.0 + e_tr + ps * (d - T) / 1000.0
            e_a0 += en(T0)
            e_a1 += en(T1)
            if min(max(hat, 1.0), tmax) < floor - 1e-9:
                bind_steps += 1
                # identity between f=floor and T=T0 (both >= 1)
                # empirical single-interval: e(d,f)-e(d,T0) == q*[int_T0^f S - b(F(f)-F(T0))] for a point mass at d
                # point-mass integral: if d > T0: int_{T0}^{min(f,d)} 1 dx = max(0, min(f,d)-T0)
                integral = max(0.0, min(floor, float(d)) - T0)
                band = 1.0 if (T0 < d <= floor) else 0.0
                rhs = q * (integral - b_ * band) / 1000.0
                lhs = en(floor) - en(T0)
                id_sum += rhs
                max_err = max(max_err, abs(lhs - rhs))
            hat = lam * hat + (1.0 - lam) * d
        total_a1_minus_a0 += e_a1 - e_a0
        total_identity += id_sum
    mean_diff = total_a1_minus_a0 / 20.0
    check("T1e-trace-identity", max_err < 1e-9,
          f"pointwise identity on {bind_steps} floor-binding steps of the 20 web traces: "
          f"max |lhs-rhs| = {max_err:.3e} mJ; mean(A1-A0) from identity = {total_identity/20:.3f} mJ "
          f"vs direct replay {mean_diff:.3f} mJ")
    return {"floor_binding_steps": bind_steps, "mean_A1_minus_A0_mJ": round(mean_diff, 4),
            "identity_mean_mJ": round(total_identity / 20.0, 4), "max_pointwise_err": max_err}


def main():
    os.makedirs(RES, exist_ok=True)
    t1a_symbolic()
    t1b_lower_bound()
    t1c_identity()
    t1d_optimum()
    t2a_memory_lower_bound()
    t2b_sample_complexity()
    nums = workload_numbers()
    ident = trace_identity()
    fails = [c for c in CHECKS if c["status"] != "pass"]
    out = {"sympy_version": sp.__version__, "checks": CHECKS,
           "platform_numbers": nums, "web_trace_identity": ident,
           "all_pass": len(fails) == 0}
    with open(os.path.join(RES, "theory_verification.json"), "w") as f:
        json.dump(out, f, indent=2)
    print("\nplatform numbers:")
    for k, v in nums.items():
        print(" ", k, v)
    print("checks:", len(CHECKS) - len(fails), "/", len(CHECKS), "passed")
    if fails:
        sys.exit(1)


if __name__ == "__main__":
    main()
