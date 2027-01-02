#!/usr/bin/env python3
"""Machine verification of Theorem 1 and Theorem 2 (symbolic + numeric).

Theorem 1 (competitive ratio and regime boundary) and Theorem 2 (memory-regret
trade-off) are derived in the manuscript.  This script checks every algebraic
step with SymPy and searches numerically for counterexamples:

  T1a  fixed-threshold worst-case competitive ratio rho(T) and its minimiser
  T1b  adversarial lower bound 2 - P_s/P_i for any deterministic causal policy
  T1c  regime-boundary identity  E[e(d,T)-e(d,f)] = q[ Int_f^T S - b(F(T)-F(f)) ]
       on parametric distributions (two-point, exponential, uniform, Pareto)
  T1d  optimality condition S(T*) = b f(T*) (inverse hazard 1/h(T*) = b) and
       curvature for Pareto; counterexamples to the old mean-residual-life claim
       (Pareto alpha=2 at f=b; two-point distribution) and the sufficient
       inverse-hazard condition
  T2a  finite-state resolution lower bound: curvature floor, spacing argument,
       bound  q b / (512 S^2)  for S = 2^m states, plus a Monte-Carlo check of
       the expected-regret implication on i.i.d. samples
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
    # direction check (corrected Eq. 10): for Pareto alpha=2 with f=b, the band
    # quantity I(T)=int_f^T S - b(F(T)-F(f)) is negative on (b,inf) (raising the
    # floor above b always helps, approaching the limit C(inf)=C(b) from below),
    # is minimised at T*=2b (I=-b/4), and C'(T)=q(S(T)-b f(T)) changes sign there.
    I = lambda TT: (sp.integrate((b / x) ** 2, (x, b, TT))
                    - b * (sp.integrate(sp.diff(-((b / x) ** 2), x), (x, b, TT))))
    cprime_sign = lambda TT: sp.simplify(((b / TT) ** 2) - b * (2 * b ** 2 / TT ** 3))
    I2 = sp.simplify(I(2 * b) / b)          # in units of b
    I3 = sp.simplify(I(3 * b) / b)
    ok_dir = (bool(I(1.5 * b).subs(b, 1) < 0) and sp.simplify(I2 + sp.Rational(1, 4)) == 0
              and bool(I3 < 0) and bool(I3 > I2)
              and bool(cprime_sign(1.5 * b).subs(b, 1) < 0)
              and bool(cprime_sign(3 * b).subs(b, 1) > 0)
              and sp.limit(I(T) / b, T, sp.oo) == 0)
    # T->inf limit: int_f^inf S = S(f) MRL(f), so E[Delta]/q = S(f)(MRL(f)-b)
    # verify symbolically on a parametric residual life: S(x)=exp(-h (x-f)) has MRL=1/h
    h = sp.symbols("h", positive=True)
    fS = sp.symbols("fS", positive=True)
    Sexp = sp.exp(-h * (x - fS))
    mrl_exp = sp.simplify(sp.integrate(Sexp, (x, fS, sp.oo)) / Sexp.subs(x, fS))
    lim_ok = sp.simplify(mrl_exp - 1 / h) == 0
    # and E[Delta] for f->inf equals q S(f)(MRL - b) in that case: S(f)(1/h - b)
    lim_ok2 = sp.simplify(Sexp.subs(x, fS) * (mrl_exp - b) - (sp.exp(0) * (1 / h - b))) == 0
    ok = max_err < 1e-9 and bool(sym_ok) and ok_dir and lim_ok and lim_ok2
    check("T1c-regime-boundary-identity", ok,
          f"max |left-right| over 200 random empirical distributions = {max_err:.3e}; "
          f"symbolic exponential closed form matches: {bool(sym_ok)}; corrected inequality "
          f"direction (Pareto alpha=2: I<0 on (b,inf), I(2b)=-b/4, C' sign change at 2b, I->0): {ok_dir}; "
          f"T->inf limit E[(d-f)^+]=S(f)MRL(f): {lim_ok and lim_ok2}")
    return {"max_abs_err": max_err, "symbolic_exponential": bool(sym_ok), "direction_ok": ok_dir}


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
    # The optimum condition S(T*)/f(T*) = b is the INVERSE HAZARD rate 1/h(T*) = b,
    # not the mean residual life.  Verify r(T) = S/f = T/alpha for Pareto and that
    # r(T) >= b for all T >= f iff f >= alpha b.
    r = sp.simplify(S / dens_T)
    ok4 = sp.simplify(r - T / alpha) == 0
    # Counterexample to the old Corollary 1 (MRL(f) <= b => floor optimal):
    # Pareto alpha=2, f=b: MRL(b)=b<=b but C'(b)<0 and T*=2b minimizes.
    h = sp.symbols("h", positive=True)
    ok5 = sp.simplify(sp.integrate(((b / x) ** 2), (x, f, sp.oo)) / ((b / f) ** 2) - f) == 0
    C2_T = sp.simplify(sp.Integer(2) * (sp.integrate(sp.Integer(1), (x, 0, b)) + sp.integrate((b / x) ** 2, (x, b, T)))
                        + b * (b / T) ** 2 + sp.integrate((b / x) ** 2, (x, T, sp.oo)))
    # with P_i=2, P_s=1, q=1, K=b: C(T) is q*b times a dimensionless shape;
    # evaluate at f=b (T=b) and at T*=2b symbolically with b>0
    diff_sym = sp.simplify(C2_T.subs(T, 2 * b) - C2_T.subs(T, b))
    ok6 = sp.simplify(diff_sym + b / 4) == 0 and bool(diff_sym.is_negative)
    # Sufficient condition: C'(T) = q f_T(T) (r(T) - b); verify the factorisation.
    S_gen, fT = sp.symbols("S_gen fT", positive=True)
    ok7 = sp.simplify((q_expr * (S_gen - b * fT)) - q_expr * fT * (S_gen / fT - b)) == 0
    ok_all = ok1 and ok2 and ok3 and ok4 and ok5 and ok6 and ok7
    check("T1d-inverse-hazard", ok_all,
          "Pareto: r(T)=S/f=T/alpha, optimum r(T*)=b at T*=alpha b; "
          "r(T)>=b on [f,inf) iff f>=alpha b is the sufficient condition. "
          "Counterexample to the old MRL claim: alpha=2, f=b has MRL(b)=b<=b yet "
          f"C(2b)-C(b)={sp.simplify(diff_sym)}<0 (T*=2b is the minimiser) with P_i=2,P_s=1,q=1,K=b")
    # two-point counterexample (discrete): d=f+0.01b w.p. 0.9, d=f+9b w.p. 0.1
    d1, d2 = 1.01, 10.0
    def e2(d, TT):
        return 2.0 * min(d, TT) + ((1.0 + (d - TT)) if d > TT else 0.0)
    def C2(TT):
        return 0.9 * e2(d1, TT) + 0.1 * e2(d2, TT)
    mrl = 0.9 * (d1 - 1.0) + 0.1 * (d2 - 1.0)
    vals = {"C_f": C2(1.0), "C_1.5b": C2(1.5), "C_d1": C2(d1), "C_d2": C2(d2), "C_inf": C2(1e9)}
    ok_tp = (abs(mrl - 0.909) < 1e-12 and abs(vals["C_f"] - 3.909) < 1e-12
             and abs(vals["C_1.5b"] - 3.068) < 1e-12 and abs(vals["C_d1"] - 3.019) < 1e-12
             and vals["C_1.5b"] < vals["C_f"] and vals["C_d2"] < vals["C_f"])
    check("T1d-two-point-counterexample", ok_tp,
          f"two-point law (d=f+0.01b w.p. 0.9, f+9b w.p. 0.1; P_i=2,P_s=1,q=1,K=b): "
          f"MRL(f)={mrl:.3f}b<=b, C(f)={vals['C_f']:.3f}, C(f+1.5b)={vals['C_1.5b']:.3f}, "
          f"C(f+0.01b)={vals['C_d1']:.3f} (atom jump), C(f+9b)={vals['C_d2']:.3f}")
    return {"Tstar": str(Tstar), "curvature": str(curv), "inverse_hazard": str(r),
            "two_point": vals}


def t2a_memory_lower_bound():
    # family F_alpha: Pareto with support b, shape alpha in [1.25, 2.0]
    # C'(T)/q = S(T) - b f(T) = (b/T)^alpha (1 - alpha b/T), and differentiating
    #   C''(T)/q = alpha (b/T)^{alpha+2} ((alpha+1) - T/b) / b, i.e.
    #   C''(T) * b / q = alpha (b/T)^{alpha+2} ((alpha+1) - T/b).
    # The closed form is checked symbolically against d/dT C'(T).  Over
    # alpha in [1.25,2], T in [b,2b] the minimum is attained at alpha=1.25,
    # T=2b and equals (5/16) 2^{-13/4} = 0.0328475 (in earlier drafts the
    # factor (b/T)^2 was missing, giving a spurious 0.13139).
    al = sp.symbols("al", positive=True)
    Cp_q = (b / T) ** al * (1 - al * b / T)          # C'(T)/q for Pareto T>=b
    Cpp_q = sp.diff(Cp_q, T)                         # d/dT C'(T)/q
    curv = al * (b / T) ** (al + 2) * ((al + 1) - T / b) / b   # C''/q, units 1/b
    sym_ok = sp.simplify(Cpp_q - curv) == 0
    fcurv = sp.lambdify((al, T), (curv * b).subs(b, 1), "numpy")
    al_grid = np.linspace(1.25, 2.0, 301)
    T_grid = np.linspace(1.0, 2.0, 201)
    vals = fcurv(al_grid[:, None], T_grid[None, :])
    cmin = float(vals.min())
    exact_min = float(sp.Rational(5, 16) * sp.Integer(2) ** sp.Rational(-13, 4))
    # analytic corner: T=2b minimises T for every alpha (d/dT < 0 on [b,2b] since
    # alpha+2 > 2 >= T/b), then alpha(alpha-1)2^{-(alpha+2)} increases on [1.25,2]
    ok1 = sym_ok and abs(cmin - exact_min) <= 1e-5 and abs(cmin - 0.0328475) < 1e-5
    # spacing: N = S+1 environments alpha_j = 1.25 + 0.75 j / S (j=0..S), so the
    # optimal thresholds T*_j = alpha_j b are spaced Delta = 0.75 b / S.  With at
    # most S outputs (T_be >= b, so all lie in [b,2b]), some T*_j lies at distance
    # >= Delta/2 = 0.375 b/S from every output; Taylor with curvature
    # >= cmin q/b gives excess
    #   >= 1/2 * (cmin q/b) * (0.375 b/S)^2 = 0.002310 q b / S^2 >= q b / (512 S^2).
    coeff = 0.5 * cmin * (0.75 / 2.0) ** 2
    ok2 = coeff >= 1.0 / 512.0
    check("T2a-curvature-floor", ok1,
          f"symbolic d/dT C'(T)/q matches closed form: {sym_ok}; "
          f"min C''(T)b/q over alpha in [1.25,2], T in [b,2b] = {cmin:.6f} "
          f"= (5/16)2^-13/4 at alpha=1.25, T=2b")
    check("T2a-pigeonhole-constant", ok2,
          f"half-curvature * (0.375 b/S)^2 = {coeff:.6f} q b/S^2 >= q b/(512 S^2)")

    # explicit counterexample search: for small S, try many output sets Theta
    # (|Theta|=S) against the N=S+1 environments; the worst-environment excess
    # min_theta C_alpha(theta) - C_alpha(alpha b) must be >= q b/(512 S^2).
    rng = random.Random(23)
    n_test, n_ok = 0, 0
    worst_margin = 1e9

    def C_norm(alpha, th):
        # C_alpha(T)/(q b) with b=1, P_s/q=1 (so P_i/q=2), K=q b:
        # C = P_i int_0^T S + K S(T) + P_s int_T^inf S ; in units qb
        th = np.asarray(th, float)
        if th <= 1.0:
            return 2.0 * th + 1.0 + (1.0 + 1.0 / (alpha - 1.0) - th)
        int0T = 1.0 + (1.0 - th ** (1.0 - alpha)) / (alpha - 1.0)
        intTinf = th ** (1.0 - alpha) / (alpha - 1.0)
        return 2.0 * int0T + th ** (-alpha) + intTinf

    for m in (1, 2, 3, 4, 5):
        S = 2 ** m
        alphas = [1.25 + 0.75 * j / S for j in range(S + 1)]
        bound = 1.0 / (512.0 * S * S)
        for _ in range(200):
            # outputs anywhere in [b, T_max] with T_max/b = 10; values above 2b
            # are clipped to 2b (C_alpha is increasing on [2b, inf))
            raw = sorted(rng.uniform(1.0, 10.0) for _ in range(S))
            thetas = [min(x, 2.0) for x in raw]
            worst = 0.0
            for a in alphas:
                best_theta = min(thetas, key=lambda th: C_norm(a, th))
                excess = C_norm(a, best_theta) - C_norm(a, a)
                worst = max(worst, excess)
            n_test += 1
            if worst >= bound - 1e-12:
                n_ok += 1
            worst_margin = min(worst_margin, worst - bound)
    check("T2a-counterexample-search", n_ok == n_test,
          f"{n_ok}/{n_test} random output sets exceed the lower bound qb/(512 S^2); "
          f"minimum slack over S in 2..32: {worst_margin:.3e} qb")

    # Monte-Carlo check of the regret implication: for one worst-case environment
    # (alpha=2, S=4, random Theta) the empirical expected regret
    # E[e(d,theta) - min_{T'} e(d,T')] on i.i.d. samples is >= min_theta C(theta)-C(T*).
    rng2 = np.random.default_rng(5)
    a, S = 2.0, 4
    thetas = np.array([1.05, 1.4, 1.7, 1.85])
    # i.i.d. Pareto(alpha=2) on [b,inf): d = 1/sqrt(U) in units b
    u = rng2.random(400000)
    d = 1.0 / np.sqrt(u)
    def e_vec(dd, TT):
        return 2.0 * np.minimum(dd, TT) + (dd > TT) * (1.0 + (dd - TT))
    # regret relative to the restricted-domain clairvoyant min over T' >= 1
    # (in units b; e(d,T') is minimised at T'->d- or T'=1; compute min over T')
    # min_{T' in [1,2]} e: for d>2: min(e(d,1), e(d,2)) ; for 1<d<=2: e(d,d-)=2d
    e_min = np.where(d <= 2.0, 2.0 * d, np.minimum(e_vec(d, 1.0), e_vec(d, 2.0)))
    excess_theta = np.min(np.stack([C_norm(a, t) for t in thetas]) - C_norm(a, a))
    reg = []
    for t in thetas:
        reg.append(float(np.mean(e_vec(d, t) - e_min)))
    mc_reg = min(reg)
    ok3 = mc_reg >= excess_theta - 1e-3 and excess_theta > 1.0 / (512.0 * S * S)
    check("T2a-regret-montecarlo", ok3,
          f"alpha=2, S=4: min_theta C(theta)-C(T*)={excess_theta:.4f} qb (bound {1/(512*S*S):.4f}); "
          f"empirical expected regret on 400k i.i.d. samples={mc_reg:.4f} qb >= excess")

    # non-vacuity note: the bound E_tr/(512*4^m) mJ exceeds 1 pJ (1e-9 mJ) only
    # for m <= m_max; with the modeled E_tr=8 mJ compute m_max.
    E_tr_mj = 8.0
    mmax = max(m for m in range(1, 40) if E_tr_mj / (512.0 * 4 ** m) >= 1e-9)
    return {"cmin": cmin, "coeff": coeff, "tests": n_test, "pass": n_ok,
            "monte_carlo_regret_qb": mc_reg, "nonvacuous_m_max_Etr8mJ": mmax}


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
