# UATimer documentation map

> Author-side revision and evidence index (repository snapshot, 2027-01-02). Start with the latest documented revision below. Older documents remain useful as historical records, but their manuscript targets, assumptions, file sizes, and numbers should not be substituted for newer ones.

## At a glance

| Item | Latest documented state | Source |
|---|---|---|
| Documents | 12 revision/audit documents plus this index | [directory listing](./) |
| Period | 2026-12-31 to 2027-01-02 | Document names and headers |
| Latest revision report | MICPRO r6; 47 pages, 25 tables, 4 figures, 36 references (reported) | [r6 summary](revision_summary_r6_micpro_20270102.md) §1 |
| Previous targets | IoT-J, then JSA; historical retargeting records | [IoT-J/JSA analysis](iotj_rejection_analysis_and_jsa_revision_20270102.md), [r3 summary](revision_summary_r3_20270102.md) |
| Most recent standalone reference-audit document in this folder | r4 audit (filename ends in r3): 35/35 verified as reported | [audit](reference_audit_2027-01-02_r3.md) |
| Physical hardware evidence | No new board or device-power measurement claimed in the latest report | [r6 summary](revision_summary_r6_micpro_20270102.md) ethical scope |
| Submission / editorial status | Not inferred from repository revisions; consult the actual journal system | A local PDF or mock review is not a journal receipt or decision |

> [!IMPORTANT]
> This index distinguishes reported simulation, public-trace replay, emulator execution, formal checks, and synthesis/placement timing results from physical-device measurements. Reported test outcomes are not guarantees of real-world power savings or official peer-review results. Values below are transcribed from the linked author-side reports, not newly benchmarked.

## Revision and evidence map

```mermaid
flowchart TD
  I["IoT-J-era audit"] --> J["JSA r1 retarget"]
  J --> R2["JSA r2: stronger baselines, traceability"]
  R2 --> R3["MICPRO r3: theory and reproducibility"]
  R3 --> R4["MICPRO r4: corrections and added verification"]
  R4 --> R5["MICPRO r5: placement/timing and emulator evidence"]
  R5 --> R51["MICPRO r5.1: corrected proof assumptions and notation"]
  R51 --> R6["MICPRO r6: additional formal, RTL and statistical evidence"]
  R6 --> LIMIT["Remaining distinction: model/tool outputs vs physical measurements"]
```

| Reported revision | What to consult | Source |
|---|---|---|
| IoT-J / JSA r1 | Rejection analysis, first retarget and limits | [analysis](iotj_rejection_analysis_and_jsa_revision_20270102.md) |
| JSA r2 | Baseline comparison and traceability | [r2](revision_summary_r2_20270102.md) |
| MICPRO r3 | Theory and verification changes | [r3](revision_summary_r3_20270102.md) |
| MICPRO r4 | Corrections, counterexamples, static verification; separate layout summaries | [r4 MICPRO](revision_summary_r4_micpro_20270102.md), [r4 revision](revision_summary_r4_20270102.md) |
| MICPRO r5 | Placement/timing, emulator and public-trace replay; adverse outcomes retained | [r5](revision_summary_r5_micpro_20270102.md) |
| MICPRO r5.1 | Correction to earlier theoretical bounds and text, not new experiments | [r5.1](revision_summary_r5_1_micpro_20270102.md) |
| MICPRO r6 | Further formal verification, gate-level simulation and interval estimates | [r6](revision_summary_r6_micpro_20270102.md) |

These are repository revision paths, not a chain of formal editorial decisions. The two r4 summaries record different preparation/layout states (60-page and 37-page versions); do not combine their page counts.

### Latest manuscript structure, as reported in r5–r6

```mermaid
xychart-beta
  title "Reported preprint pages (not a quality score)"
  x-axis ["r5", "r5.1", "r6"]
  y-axis "Pages" 0 --> 50
  bar [40, 40, 47]
```

| Version | Pages | Tables | Figures | References | Source |
|---|---:|---:|---:|---:|---|
| r5 | 40 | 21 | 2 | 36 | [r5 §1](revision_summary_r5_micpro_20270102.md) |
| r5.1 | 40 | 21 | 2 | 36 | [r6 §1 baseline](revision_summary_r6_micpro_20270102.md) |
| r6 | 47 | 25 | 4 | 36 | [r6 §1](revision_summary_r6_micpro_20270102.md) |

## Read each type of evidence correctly

| Evidence class | What it supports | What it does not establish | Where to read |
|---|---|---|---|
| Analysis and formal checks | Properties under the specified assumptions | All deployment conditions or unproved properties | [r5.1 corrections](revision_summary_r5_1_micpro_20270102.md), [r6](revision_summary_r6_micpro_20270102.md) |
| Synthetic workloads / trace replay | Policy comparisons for the stated model and input traces | New physical-device energy measurements | [r2](revision_summary_r2_20270102.md), [r5](revision_summary_r5_micpro_20270102.md) |
| Emulator and functional simulation | Reproducible output for the specified test cases | Physical runtime or power | [r5](revision_summary_r5_micpro_20270102.md), [r6](revision_summary_r6_micpro_20270102.md) |
| Tool-based static timing / placement | Timing under a particular tool, design and model | Physical board timing measurements | [r5](revision_summary_r5_micpro_20270102.md), [r6](revision_summary_r6_micpro_20270102.md) |
| Reference audit | Documented bibliographic checks for the audited version | Verification of later additions or research correctness | [r4 audit](reference_audit_2027-01-02_r3.md) |

## Reference audit catalogue

| Document | Version described | References (as reported) |
|---|---|---:|
| [2026-12-31 audit](reference_audit_2026-12-31.md) | IoT-J | 29 |
| [2027-01-02 audit](reference_audit_2027-01-02.md) | JSA r1 | 29 |
| [2027-01-02 r2 audit](reference_audit_2027-01-02_r2.md) | JSA r2 | 31 |
| [2027-01-02 r3 filename audit](reference_audit_2027-01-02_r3.md) | MICPRO r4 (document heading) | 35 |

The earlier audit's verification count does not automatically extend to the 36 references reported in later revision summaries.

## Where to start

1. **Latest documented revision:** read [r6 §1](revision_summary_r6_micpro_20270102.md), then its evidence categories and limitations.
2. **Why a claim changed:** compare the [r4 correction](revision_summary_r4_micpro_20270102.md) and [r5.1 correction](revision_summary_r5_1_micpro_20270102.md); do not use a superseded theorem statement.
3. **Bibliography:** begin with the relevant version in the audit catalogue.
4. **Publication status:** confirm with the actual journal portal; this source tree is a work log rather than proof of submission or acceptance.
5. **Artifacts:** consult [the repository run guide](../RUN_GUIDE.md), [tools](../tools/), and [results](../results/) for exact documented reproduction scope.
