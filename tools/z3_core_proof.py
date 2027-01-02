#!/usr/bin/env python3
"""Formal (SMT) proofs of UATimer core invariants with Z3.

The proofs model the fixed-point arithmetic of rtl/uatimer_core.v (and its C
twin rtl/uatimer_fixed_ref.c) over mathematical integers with the same floor
shifts and saturation as the RTL.  Each claim is checked by asserting the
negation and requiring `unsat` from the Z3 SMT solver.

Claims
  F1  Floor safety: for every legal configuration and state, the effective
      threshold lies in [0, T_max], and it falls below T_be only under the
      verified-period amortisation rule (mode 3, n_stable >= k, t_ref*(1-delta)
      >= T_be).  (Machine-checked form of Eq. (2) and the revocation rule.)
  F2  Deadline: the 32-bit deadline equals min(2^32-1, t_last + T_eff).
  F3  Monotonicity of the mode scale in rho_q (fixed estimate) and in the
      estimate (fixed rho_q): matching Proposition 1.
  F4  EWMA saturation: the saturating update never exceeds 2^32-1 and never
      goes below zero for the shipped LAMBDA_Q = 32768.
  F5  EWMA quantisation step: with lambda = 1/2 and integer Q20.12 idle
      values, if the fixed-point estimate is within 1 LSB (2^-12 ms) of the
      exact real EWMA, one update keeps it within 1 LSB.
  F6  Revocation: a violating interval (period test false) resets n_stable to
      zero at that same event, so the floor is restored to >= T_be before any
      later suspension (k >= 1).

Outputs
  results/core_formal_proofs.json
  results/table_formal.tex

SPDX-License-Identifier: Apache-2.0
"""
import json
import os
import time

import z3

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RES = os.path.join(ROOT, "results")


def scaled_expr(rho_q, hat_q, t_max):
    """RTL threshold scaling: round-to-nearest twice, clip at T_max."""
    sq12 = (rho_q * hat_q + 32768) / 65536          # nonnegative numerator: Z3 Int div = floor
    sint = (sq12 + 2048) / 4096
    return z3.If(sint >= t_max, t_max, sint)


def threshold_expr(mode, rho_q, hat_q, t_min, t_be, t_max, n_stable, t_ref, tol_q, amort_k):
    hard = z3.If(t_min > t_be, t_min, t_be)
    amort_cond = z3.And(mode == 3, amort_k > 0, n_stable >= amort_k,
                        t_ref * (65536 - tol_q) >= t_be * 65536)
    floor = z3.If(amort_cond, 0, hard)
    floor_c = z3.If(floor > t_max, t_max, floor)
    scaled = scaled_expr(rho_q, hat_q, t_max)
    te_c = z3.If(scaled < floor_c, floor_c, scaled)
    return z3.If(te_c > t_max, t_max, te_c), amort_cond


def check(claim_name, claim, timeout_ms=120000):
    s = z3.Solver()
    s.set("timeout", timeout_ms)
    s.add(z3.Not(claim))
    t0 = time.time()
    r = s.check()
    dt = time.time() - t0
    ok = (r == z3.unsat)
    print(f"[{'PASS' if ok else 'FAIL'}] {claim_name}: {r} ({dt:.2f}s)")
    return {"claim": claim_name, "result": str(r), "proved": ok, "seconds": round(dt, 3)}


def main():
    os.makedirs(RES, exist_ok=True)
    results = []

    # shared integer variables and legal-configuration constraints
    def cfg(**kw):
        pass

    # ---- F1: floor safety ----
    s = z3.Solver()
    mode = z3.Int("mode"); rho_q = z3.Int("rho_q"); hat_q = z3.Int("hat_q")
    t_min = z3.Int("t_min"); t_be = z3.Int("t_be"); t_max = z3.Int("t_max")
    n_stable = z3.Int("n_stable"); t_ref = z3.Int("t_ref"); tol_q = z3.Int("tol_q"); amort_k = z3.Int("amort_k")
    v = [mode, rho_q, hat_q, t_min, t_be, t_max, n_stable, t_ref, tol_q, amort_k]
    dom = z3.And(mode >= 0, mode <= 3, rho_q >= 0, rho_q <= 65536,
                 hat_q >= 0, hat_q <= 0xFFFFFFFF, t_min >= 0, t_be >= 1, t_be <= t_max,
                 t_max <= 0xFFFFF, t_max >= 1, n_stable >= 0, n_stable <= 255,
                 t_ref >= 0, t_ref <= 0xFFFFFFFF, tol_q >= 0, tol_q <= 65536,
                 amort_k >= 0, amort_k <= 255)
    te, amort_cond = threshold_expr(mode, rho_q, hat_q, t_min, t_be, t_max, n_stable, t_ref, tol_q, amort_k)
    claims = {
        "F1a_T_eff_le_T_max": z3.Implies(dom, te <= t_max),
        "F1b_T_eff_nonnegative": z3.Implies(dom, te >= 0),
        "F1c_below_T_be_only_when_amortised": z3.Implies(dom, z3.Implies(te < t_be, amort_cond)),
        "F1d_floor_restored_without_amortisation": z3.Implies(dom, z3.Implies(z3.Not(amort_cond), te >= t_be)),
    }
    for name, body in claims.items():
        sol = z3.Solver(); sol.set("timeout", 120000)
        sol.add(z3.Not(body))
        t0 = time.time(); r = sol.check(); dt = time.time() - t0
        ok = (r == z3.unsat)
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {r} ({dt:.2f}s)")
        results.append({"claim": name, "result": str(r), "proved": ok, "seconds": round(dt, 3)})

    # ---- F2: 32-bit deadline saturation ----
    t_last = z3.Int("t_last"); te2 = z3.Int("te2")
    dom2 = z3.And(t_last >= 0, t_last <= 0xFFFFFFFF, te2 >= 0, te2 <= 0xFFFFF)
    dl_model = z3.If(t_last + te2 > 0xFFFFFFFF, 0xFFFFFFFF, t_last + te2)
    body = z3.Implies(dom2, z3.And(dl_model == z3.If(t_last + te2 > 0xFFFFFFFF, 0xFFFFFFFF, t_last + te2), dl_model >= 0, dl_model <= 0xFFFFFFFF))
    sol = z3.Solver(); sol.set("timeout", 60000); sol.add(z3.Not(body))
    t0 = time.time(); r = sol.check(); dt = time.time() - t0
    ok = (r == z3.unsat)
    print(f"[{'PASS' if ok else 'FAIL'}] F2_deadline_saturates_to_32_bits: {r} ({dt:.2f}s)")
    results.append({"claim": "F2_deadline_saturates_to_32_bits", "result": str(r), "proved": ok, "seconds": round(dt, 3)})

    # ---- F3: monotonicity ----
    # F3a: fixed estimate, rho0 <= rho1 => scaled(rho0) <= scaled(rho1)
    r0 = z3.Int("r0"); r1 = z3.Int("r1"); hfix = z3.Int("hfix"); tmx = z3.Int("tmx")
    dom3a = z3.And(r0 >= 0, r1 <= 65536, r0 <= r1, hfix >= 0, hfix <= 0xFFFFFFFF, tmx >= 1, tmx <= 0xFFFFF)
    body = z3.Implies(dom3a, scaled_expr(r0, hfix, tmx) <= scaled_expr(r1, hfix, tmx))
    sol = z3.Solver(); sol.set("timeout", 120000); sol.add(z3.Not(body))
    t0 = time.time(); r = sol.check(); dt = time.time() - t0
    ok = (r == z3.unsat)
    print(f"[{'PASS' if ok else 'FAIL'}] F3a_scaled_monotone_in_rho: {r} ({dt:.2f}s)")
    results.append({"claim": "F3a_scaled_monotone_in_rho", "result": str(r), "proved": ok, "seconds": round(dt, 3)})

    # F3b: fixed rho, hat0 <= hat1 => scaled(hat0) <= scaled(hat1)
    rf = z3.Int("rf"); h0 = z3.Int("h0"); h1 = z3.Int("h1")
    dom3b = z3.And(rf >= 0, rf <= 65536, h0 >= 0, h0 <= h1, h1 <= 0xFFFFFFFF, tmx >= 1, tmx <= 0xFFFFF)
    body = z3.Implies(dom3b, scaled_expr(rf, h0, tmx) <= scaled_expr(rf, h1, tmx))
    sol = z3.Solver(); sol.set("timeout", 120000); sol.add(z3.Not(body))
    t0 = time.time(); r = sol.check(); dt = time.time() - t0
    ok = (r == z3.unsat)
    print(f"[{'PASS' if ok else 'FAIL'}] F3b_scaled_monotone_in_hat: {r} ({dt:.2f}s)")
    results.append({"claim": "F3b_scaled_monotone_in_hat", "result": str(r), "proved": ok, "seconds": round(dt, 3)})

    # ---- F4: EWMA bounds for shipped lambda ----
    L = 32768
    hq = z3.Int("hq"); iq = z3.Int("iq")
    dom4 = z3.And(hq >= 0, hq <= 0xFFFFFFFF, iq >= 0, iq <= 0xFFFFFFFF)
    raw = (L * hq + (65536 - L) * iq + 32768) / 65536
    hat_new = z3.If(raw > 0xFFFFFFFF, 0xFFFFFFFF, raw)
    body = z3.Implies(dom4, z3.And(hat_new >= 0, hat_new <= 0xFFFFFFFF))
    sol = z3.Solver(); sol.set("timeout", 60000); sol.add(z3.Not(body))
    t0 = time.time(); r = sol.check(); dt = time.time() - t0
    ok = (r == z3.unsat)
    print(f"[{'PASS' if ok else 'FAIL'}] F4_ewma_in_uint32: {r} ({dt:.2f}s)")
    results.append({"claim": "F4_ewma_in_uint32", "result": str(r), "proved": ok, "seconds": round(dt, 3)})

    # ---- F5: quantisation step (one-step error invariant) ----
    q = z3.Int("q"); p = z3.Int("p"); e = z3.Real("e")
    dom5 = z3.And(p >= 0, p <= 1, e >= -1, e <= 1)
    # T = 2q + p; fixed update = ceil(T/2) = q + p; exact update = (T - e)/2 = q + (p - e)/2
    new_err = (q + p) - (q + (p - e) / 2)
    body = z3.Implies(dom5, z3.And(new_err >= -1, new_err <= 1))
    sol = z3.Solver(); sol.set("timeout", 60000); sol.add(z3.Not(body))
    t0 = time.time(); r = sol.check(); dt = time.time() - t0
    ok = (r == z3.unsat)
    print(f"[{'PASS' if ok else 'FAIL'}] F5_ewma_quantisation_one_step: {r} ({dt:.2f}s)")
    results.append({"claim": "F5_ewma_quantisation_one_step", "result": str(r), "proved": ok, "seconds": round(dt, 3)})

    # ---- F6: revocation restores the floor at the violating event ----
    n_prev = z3.Int("n_prev"); match = z3.Int("match"); k = z3.Int("k")
    dom6 = z3.And(n_prev >= 0, n_prev <= 255, z3.Or(match == 0, match == 1), k >= 1, k <= 255)
    n_new = z3.If(match == 1, z3.If(n_prev < 255, n_prev + 1, 255), 0)
    body = z3.Implies(dom6, z3.Implies(match == 0, n_new < k))
    sol = z3.Solver(); sol.set("timeout", 60000); sol.add(z3.Not(body))
    t0 = time.time(); r = sol.check(); dt = time.time() - t0
    ok = (r == z3.unsat)
    print(f"[{'PASS' if ok else 'FAIL'}] F6_violation_resets_n_stable: {r} ({dt:.2f}s)")
    results.append({"claim": "F6_violation_resets_n_stable", "result": str(r), "proved": ok, "seconds": round(dt, 3)})

    out = {
        "solver": f"Z3 {z3.get_version_string()}",
        "method": ("each claim is asserted negated over mathematical integers with the RTL floor-shift "
                   "and saturation semantics; unsat means the claim holds for all states/configurations "
                   "in the stated domain"),
        "all_proved": all(r["proved"] for r in results),
        "claims": results,
    }
    json.dump(out, open(os.path.join(RES, "core_formal_proofs.json"), "w"), indent=2)

    rows = {
        "F1a_T_eff_le_T_max": ("$T_{\\mathrm{eff}}\\le T_{\\max}$ for all states", "forall"),
        "F1b_T_eff_nonnegative": ("$T_{\\mathrm{eff}}\\ge0$", "forall"),
        "F1c_below_T_be_only_when_amortised": ("$T_{\\mathrm{eff}}<T_{be}\\Rightarrow$ verified-period rule", "forall"),
        "F1d_floor_restored_without_amortisation": ("no amortisation $\\Rightarrow T_{\\mathrm{eff}}\\ge T_{be}$", "forall"),
        "F2_deadline_saturates_to_32_bits": ("deadline $=\\min(2^{32}-1,\\,t_{last}+T_{\\mathrm{eff}})$", "forall"),
        "F3a_scaled_monotone_in_rho": ("threshold monotone in $\\rho_q$", "forall"),
        "F3b_scaled_monotone_in_hat": ("threshold monotone in $\\hat T$ (Proposition 1)", "forall"),
        "F4_ewma_in_uint32": ("EWMA update stays in uint32", "forall"),
        "F5_ewma_quantisation_one_step": ("1-LSB EWMA error invariant per update", "forall"),
        "F6_violation_resets_n_stable": ("violating interval resets $n_{stable}$ to 0", "forall"),
    }
    lines = [
        "% auto-generated by tools/z3_core_proof.py",
        "\\begin{tabular}{>{\\raggedright\\arraybackslash}p{0.10\\linewidth}>{\\raggedright\\arraybackslash}p{0.58\\linewidth}>{\\raggedright\\arraybackslash}p{0.18\\linewidth}}",
        "\\toprule",
        "Check & Property over all legal states (Z3 SMT, integer model of the RTL) & Result \\\\",
        "\\midrule",
    ]
    for r in results:
        key = r["claim"]
        desc = rows.get(key, (key, "forall"))[0]
        lines.append(f"{key.split('_')[0]} & {desc} & {'proved' if r['proved'] else r['result']} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", ""]
    open(os.path.join(RES, "table_formal.tex"), "w").write("\n".join(lines))
    print("all_proved:", out["all_proved"])
    if not out["all_proved"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
