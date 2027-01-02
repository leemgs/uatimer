# uatimer docs

> **Update 2027-01-02 (r3 → r4, MICPRO)**: after JSA-D-27-00011 was rejected (decision 2 Jan 2027, 15:33 KST), the manuscript was retargeted to Elsevier *Microprocessors and Microsystems* (r3) and then strengthened to **r4**: 60 pages, abstract 245 words, 5 keywords, **35 references (35/35 live-verified)**, corrected hazard-rate boundary corollary + counterexample, floor-alignment proposition/replay, 112-B mode-gated hybrid, 24-build x86-64/Cortex-M4·M3·M0+ static analysis + stack budget. See [`revision_summary_r4_micpro_20270102.md`](revision_summary_r4_micpro_20270102.md) and [`reference_audit_2027-01-02_r3.md`](reference_audit_2027-01-02_r3.md). Sections below describe the earlier JSA r1/r2 snapshot and are kept as history.

> The submission log of the UATimer manuscript: why IEEE IoT-J desk-rejected it, how it was retargeted to Elsevier *JSA* (r1, then r2), and three live reference audits. Read it to see what changed, which numbers are modeled, and what is still open before submitting.

## At a glance

| Item | Value | Source |
|---|---|---|
| Documents | **5** + this hub — 1 rejection analysis · 1 revision summary · 3 reference audits | folder listing |
| Period | **2026-12-31 → 2027-01-02** | file names and headers |
| Target journal now | Elsevier *Journal of Systems Architecture* (after IoT-J desk reject `IoT-81582-2026`) | [rejection analysis](iotj_rejection_analysis_and_jsa_revision_20270102.md) header |
| Latest manuscript state (r2) | 38 pages · abstract 240 words · 6 keywords · 5 highlights · **31 references** | [r2 summary](revision_summary_r2_20270102.md) header |
| Latest reference audit | 31 / 31 verified · 0 hallucinated · 0 retracted | [r2 audit](reference_audit_2027-01-02_r2.md) |
| Submitted to JSA? | ⏳ **No** — prepared, not submitted | r2 summary §4 · rejection analysis §3 |
| Hardware power / radio measured? | ❌ **No** — all energy/delay numbers are modeled | rejection analysis §3 · r2 summary §4 |

> [!IMPORTANT]
> Every energy/delay number in these documents is a **simulation output** over synthetic traces and modeled power profiles. Measured values are limited to host CPU/compiler footprint and the Linux OS timer testbed (no mW/mJ).

## Structure map

```mermaid
flowchart TD
  RA0["reference_audit_2026-12-31.md<br/>IoT-J · 29 refs · 4 fixes"] --> SUB["IoT-J submission<br/>IoT-81582-2026"]
  SUB --> REJ["Desk reject 2027-01-02"]
  REJ --> IOTJ["iotj_rejection_analysis_and_jsa_revision_20270102.md<br/>3 sentences → JSA r1"]
  IOTJ --> RA1["reference_audit_2027-01-02.md<br/>r1 · 29 refs"]
  IOTJ --> REV["revision_summary_r2_20270102.md<br/>$0 review W1–W5 → r2"]
  REV --> RA2["reference_audit_2027-01-02_r2.md<br/>r2 · 31 refs · claim alignment"]
  RA1 --> RA2
  REV -. "manuscript, tables" .-> PAPER[("paper/<br/>main.tex · cover_letter_jsa.md")]
  IOTJ -. "sweeps, verifiers" .-> TOOLS[("tools/ · results/")]
```

## Timeline

```mermaid
timeline
  title From IoT-J to JSA r2
  2026-12-31 : Reference audit of the IoT-J version, 29 refs, 8 pages
  2027-01-02 : IoT-J desk reject at 00:14 KST
             : JSA r1 retarget, 34 pages, 29 refs, reference audit r1
             : JSA r2 revision, 38 pages, 31 refs, reference audit r2
```

## How the manuscript changed

| Version | Journal · class | Pages | Abstract | References | Campaign runs | Source |
|---|---|---:|---:|---:|---:|---|
| IoT-J | IEEE IoT-J · IEEEtran | 8 (limit 8) | — | 29 | — | [audit 2026-12-31](reference_audit_2026-12-31.md) |
| JSA r1 | Elsevier JSA · elsarticle preprint | 34 | 242 | 29 | 780 | [rejection analysis §2, §4](iotj_rejection_analysis_and_jsa_revision_20270102.md) |
| JSA r2 | Elsevier JSA · elsarticle preprint | 38 | 240 | 31 | 960 | [r2 summary](revision_summary_r2_20270102.md) |

```mermaid
xychart-beta
  title "Manuscript pages by version"
  x-axis [ "IoT-J", "JSA r1", "JSA r2" ]
  y-axis "pages" 0 --> 40
  bar [8, 34, 38]
```

"—" means the documents do not state that value for the version. The 780-run figure is the r1 campaign (rejection analysis §1 row 2; r2 summary W3 "was 780 = 13 conditions").

## Reference audits side by side

| Audit | Refs | DOI verified | Non-DOI pages | Retracted | Fixes | Link |
|---|---:|---:|---:|---:|---|---|
| 2026-12-31 (IoT-J) | 29 | 25 | 4 | 0 | 4 bibliographic | [open](reference_audit_2026-12-31.md) |
| 2027-01-02 r1 (JSA) | 29 | 25 | 4 | 0 | 3 brace protections | [open](reference_audit_2027-01-02.md) |
| 2027-01-02 r2 (JSA) | 31 | 27 (26 Crossref + 1 DataCite) | 4 | 0 | 0 bibliographic · 4 claim wording | [open](reference_audit_2027-01-02_r2.md) |

## Document catalogue

| Document | What it holds (one line) | Date | Read it when |
|---|---|---|---|
| [`iotj_rejection_analysis_and_jsa_revision_20270102.md`](iotj_rejection_analysis_and_jsa_revision_20270102.md) | The 3 desk-reject sentences, root cause and fix for each; new modeled sweeps; JSA guideline compliance; reproduce commands | 2027-01-02 | you need the story behind the retarget |
| [`revision_summary_r2_20270102.md`](revision_summary_r2_20270102.md) | r2 response to the $0 review: delta table, W1–W5, fair baselines (960 runs), $P_s$ sweep, 13 checks | 2027-01-02 | checking the latest numbers before submission |
| [`reference_audit_2027-01-02_r2.md`](reference_audit_2027-01-02_r2.md) | Live audit of 31 refs + claim-to-reference alignment (4 wording fixes) | 2027-01-02 | a reviewer questions a citation |
| [`reference_audit_2027-01-02.md`](reference_audit_2027-01-02.md) | r1 live audit of 29 refs under `elsarticle-num`; 3 brace fixes | 2027-01-02 | comparing r1 with r2 |
| [`reference_audit_2026-12-31.md`](reference_audit_2026-12-31.md) | IoT-J-era live audit of 29 refs; 4 corrections; 8-page build | 2026-12-31 | tracing an older bibliography fix |
| [`revision_summary_r3_20270102.md`](revision_summary_r3_20270102.md) | r3 retarget to MICPRO: Theorems 1–2, 14M fuzzing, public traces, memory–regret Pareto | 2027-01-02 | tracing the r3 baseline (commit `109c0d3`) |
| [`revision_summary_r4_micpro_20270102.md`](revision_summary_r4_micpro_20270102.md) | r4 after strict R1: corrected Theorem 1(c) direction, hazard-rate Corollary + MRL counterexample, floor-alignment replay, 112-B hybrid, 24-build stack analysis, 35 refs live | 2027-01-02 | latest revision (commit after `109c0d3`) |
| [`reference_audit_2027-01-02_r3.md`](reference_audit_2027-01-02_r3.md) | Live audit of 35 refs (35/35 verified) incl. 2 new r4 refs | 2027-01-02 | a reviewer questions a citation |

## Where to start

1. **Submitting to JSA?** Read [`revision_summary_r2_20270102.md`](revision_summary_r2_20270102.md) (state, §2 checks, §4 limits), then the cover letter in `paper/cover_letter_jsa.md`.
2. **Answering "why not IoT-J?"** Read the flowchart and table at the top of [`iotj_rejection_analysis_and_jsa_revision_20270102.md`](iotj_rejection_analysis_and_jsa_revision_20270102.md).
3. **Checking a citation?** Start with [`reference_audit_2027-01-02_r2.md`](reference_audit_2027-01-02_r2.md); older fixes are in the two earlier audits.
4. **Reproducing a number?** Use the *Reproduce every check* block of the rejection analysis (§5) and the r2 §2 table.
5. **Planning hardware work?** The open items are the measurement and radio protocol in the manuscript's §7.4 (rejection analysis §3).
