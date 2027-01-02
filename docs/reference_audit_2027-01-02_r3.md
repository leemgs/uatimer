# Reference audit (live) — `leemgs/uatimer` MICPRO manuscript, r4 (2027-01-02)

> Summary: all **35 references** (`paper/references.bib`) were checked live on 2027-01-02 against doi.org handles, Crossref/DataCite metadata and OpenAlex retraction flags (URL-only entries: HTTP GET). **35/35 verified**, 0 retracted, 0 unresolved, 0 title mismatches. Two references were added in r4 (`guess1988meanresiduallife`, `arm2020cortexm4trm`) to support the corrected hazard-rate corollary and the Cortex-M4 ISA/FPU statements.

## Method

- DOI entries: `https://doi.org/api/handles/<doi>` responseCode 1; Crossref (`api.crossref.org/works/<doi>`) or DataCite (`api.datacite.org/dois/<doi>`) metadata; title token overlap ≥0.6; OpenAlex `is_retracted` for Crossref DOIs.
- URL-only entries (4 + ARM TRM): HTTP GET return status 200 on the official publisher URL.
- Script: `tools/reference_live_audit.py`; raw results: `results/reference_live_audit_r4.json` (generated 2027-01-02T08:53:34).

## Summary

| Item | Count |
|---|---:|
| References in `references.bib` | 35 |
| Verified (DOI handle + title + not retracted, or URL HTTP 200) | 35 |
| Needs check | 0 |
| Retracted | 0 |
| Duplicate DOI / uncited / missing in bib | 0 / 0 / 0 (checked by build) |
| Added in r4 | 2 (`guess1988meanresiduallife`, `arm2020cortexm4trm`) |

## Complete verification table

| # | Key | Title | Identifier | Verification | Status |
|---:|---|---|---|---|---|
| 1 | `benini2000survey` | A survey of design techniques for system-level dynamic power management | `10.1109/92.845896` | doi.org ✓; Crossref ✓; title 1.0; not retracted | verified |
| 2 | `lu2001comparing` | Comparing system level power management policies | `10.1109/54.914592` | doi.org ✓; Crossref ✓; title 1.0; not retracted | verified |
| 3 | `srivastava1996predictive` | Predictive system shutdown and other architectural techniques for energy efficient programmable computation | `10.1109/92.486080` | doi.org ✓; Crossref ✓; title 1.0; not retracted | verified |
| 4 | `hwang2000predictive` | A predictive system shutdown method for energy saving of event-driven computation | `10.1145/335043.335046` | doi.org ✓; Crossref ✓; title 1.0; not retracted | verified |
| 5 | `douglis1995adaptive` | Adaptive disk spin-down policies for mobile computers | https://www.usenix.org/conference/second-usenix-symposium-mobile-and-location-independent-computing/adaptive-disk-spin-down | HTTP 200 | verified |
| 6 | `helmbold1996dynamic` | A dynamic disk spin-down technique for mobile computing | `10.1145/236387.236423` | doi.org ✓; Crossref ✓; title 1.0; not retracted | verified |
| 7 | `simunic2001event` | Event-driven power management | `10.1109/43.931003` | doi.org ✓; Crossref ✓; title 1.0; not retracted | verified |
| 8 | `qiu2001stochastic` | Stochastic modeling of a power-managed system---Construction and optimization | `10.1109/43.952737` | doi.org ✓; Crossref ✓; title 1.0; not retracted | verified |
| 9 | `pallipadi2007cpuidle` | cpuidle: Do nothing, efficiently | https://www.kernel.org/doc/ols/2007/ols2007v2-pages-119-126.pdf | HTTP 200 | verified |
| 10 | `raghunathan2002energy` | Energy-aware wireless microsensor networks | `10.1109/79.985679` | doi.org ✓; Crossref ✓; title 1.0; not retracted | verified |
| 11 | `sinha2001dynamic` | Dynamic power management in wireless sensor networks | `10.1109/54.914626` | doi.org ✓; Crossref ✓; title 1.0; not retracted | verified |
| 12 | `rault2014energy` | Energy efficiency in wireless sensor networks: A top-down survey | `10.1016/j.comnet.2014.03.027` | doi.org ✓; Crossref ✓; title 1.0; not retracted | verified |
| 13 | `safaei2021elite` | ELITE: An elaborated cross-layer RPL objective function to achieve energy efficiency in Internet-of-Things devices | `10.1109/JIOT.2020.3011968` | doi.org ✓; Crossref ✓; title 1.0; not retracted | verified |
| 14 | `michelinakis2021nbiot` | Dissecting energy consumption of NB-IoT devices empirically | `10.1109/JIOT.2020.3013949` | doi.org ✓; Crossref ✓; title 1.0; not retracted | verified |
| 15 | `eaps2022` | EAPS: Edge-assisted predictive sleep scheduling for 802.11 IoT stations | `10.1109/JSYST.2021.3063922` | doi.org ✓; Crossref ✓; title 1.0; not retracted | verified |
| 16 | `carroll2010power` | An analysis of power consumption in a smartphone | https://www.usenix.org/conference/usenix-atc-10/analysis-power-consumption-smartphone | HTTP 200 | verified |
| 17 | `pathak2011finegrained` | Fine-grained power modeling for smartphones using system call tracing | `10.1145/1966445.1966460` | doi.org ✓; Crossref ✓; title 1.0; not retracted | verified |
| 18 | `lin2017survey` | A survey on Internet of Things: Architecture, enabling technologies, security and privacy, and applications | `10.1109/JIOT.2017.2683200` | doi.org ✓; Crossref ✓; title 1.0; not retracted | verified |
| 19 | `lee2017cas` | CAS: Context-aware background application scheduling in interactive mobile systems | `10.1109/JSAC.2017.2676918` | doi.org ✓; Crossref ✓; title 1.0; not retracted | verified |
| 20 | `ko2025rass` | Restoration-aware sleep scheduling framework in energy harvesting Internet of Things: A deep reinforcement learning approach | `10.1109/TSUSC.2024.3442918` | doi.org ✓; Crossref ✓; title 1.0; not retracted | verified |
| 21 | `ruiz2026wakeup` | Energy management and wakeup for IoT networks powered by energy harvesting | `10.1109/JIOT.2026.3664201` | doi.org ✓; Crossref ✓; title 1.0; not retracted | verified |
| 22 | `mohammadi2023rls2` | RLS2: An energy efficient reinforcement learning-based sleep scheduling for energy harvesting WBANs | `10.1016/j.comnet.2023.109781` | doi.org ✓; Crossref ✓; title 1.0; not retracted | verified |
| 23 | `lim2025uatimer` | User-aware adaptive timer for low-overhead power management in mobile/IoT systems | `10.1109/LES.2025.3643620` | doi.org ✓; Crossref ✓; title 1.0; not retracted | verified |
| 24 | `karlin1994competitive` | Competitive randomized algorithms for nonuniform problems | `10.1007/BF01189993` | doi.org ✓; Crossref ✓; title 1.0; not retracted | verified |
| 25 | `irani2003online` | Online strategies for dynamic power management in systems with multiple power-saving states | `10.1145/860176.860180` | doi.org ✓; Crossref ✓; title 1.0; not retracted | verified |
| 26 | `pefkianakis2014idle` | User-driven idle energy save for 802.11x mobile devices | `10.1109/MASS.2014.50` | doi.org ✓; Crossref ✓; title 1.0; not retracted | verified |
| 27 | `kim2012diapause` | Personalized Diapause: Reducing radio energy consumption of smartphones by network-context aware dormancy predictions | https://www.usenix.org/conference/hotpower12/workshop-program/presentation/kim | HTTP 200 | verified |
| 28 | `sang2024qos` | QoS-aware power management via scheduling and governing co-optimization on mobile devices | `10.1109/TMC.2024.3438267` | doi.org ✓; Crossref ✓; title 1.0; not retracted | verified |
| 29 | `saha2022tinyml` | Machine learning for microcontroller-class hardware: A review | `10.1109/JSEN.2022.3210773` | doi.org ✓; Crossref ✓; title 1.0; not retracted | verified |
| 30 | `narayanan2021variegated` | A variegated look at 5G in the wild: Performance, power, and QoE implications | `10.1145/3452296.3472923` | doi.org ✓; Crossref ✓; title 0.62; not retracted | verified |
| 31 | `neves2026livestock` | Energy measurements of three edge-to-gateway submission strategies for livestock IoT | `10.5281/zenodo.24407093` | doi.org ✓; DataCite ✓; title 1.0 | verified |
| 32 | `ramadan2026milliwatt` | Agentic IoT at the Milliwatt Edge: data, code and measurement materials | `10.5281/zenodo.25514918` | doi.org ✓; DataCite ✓; title 1.0 | verified |
| 33 | `aarif2026lorawan` | Indoor LoRaWAN multi-environment dataset and analysis code (v2.4) | `10.5281/zenodo.25089841` | doi.org ✓; DataCite ✓; title 1.0 | verified |
| 34 | `guess1988meanresiduallife` | Mean residual life: Theory and applications | `10.1016/S0169-7161(88)07014-2` | doi.org ✓; Crossref ✓; title 1.0; not retracted | verified |
| 35 | `arm2020cortexm4trm` | Arm Cortex-M4 Processor Technical Reference Manual | https://developer.arm.com/documentation/100166/latest/ | HTTP 200 | verified |

## New references in r4

- **[30] `guess1988meanresiduallife`** — Guess & Proschan, *Mean residual life: Theory and applications*, Handbook of Statistics 7, Elsevier, 1988, pp. 215–224, doi:10.1016/S0169-7161(88)07014-2. Cited in Corollary 1 to distinguish the inverse hazard `S/f` from the mean residual life, which is the error corrected in r4.
- **[33] `arm2020cortexm4trm`** — Arm Ltd., *Arm Cortex-M4 Processor Technical Reference Manual*, rev. r0p1, doc. 100166_0001_04_en, 2020, https://developer.arm.com/documentation/100166/latest/. Cited where the paper notes that the Cortex-M4 FPU is optional and single-precision, so the soft-float ABI lowers `double` arithmetic to `__aeabi_*` helpers.

## Claim-alignment notes (r4)

- Corollary 1: the hazard-rate statement and the two-point counterexample are internally verified (`tools/theory_verify.py` T1d), and the Guess & Proschan citation supports the MRL/hazard distinction.
- Cortex-M4 soft-float helper statement is consistent with the Arm TRM (optional single-precision FPU).
- All other citations are unchanged from r3 and re-verified live in this audit.
