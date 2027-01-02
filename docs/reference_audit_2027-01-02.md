# Reference audit — `leemgs/uatimer` JSA submission (2027-01-02)

> **What this page gives you:** the r1 live audit of the **29 references** after the JSA retarget (2027-01-02, `elsarticle-num`) — all 25 DOIs resolve with title overlap 1.0, 4 publisher URLs return HTTP 200, 0 retracted, and 3 brace-protection fixes.

## At a glance

| Item | Value | Source |
|---|---:|---|
| References checked | **29** | Audit summary |
| DOI verified (Crossref + doi.org handle) | 25 · title overlap min/median **1.0 / 1.0** | Audit summary |
| Official publisher page, HTTP 200 | 4 | Audit summary |
| Nonexistent · retracted · unresolved | **0 · 0 · 0** ✅ | Audit summary |
| Entries changed | **3** — `{De Micheli}` brace protection | Audit summary |
| DOIs added or changed | 0 | Audit summary |
| First-citation order = `\bibitem` order | ✅ 29 / 29 | Audit summary |

> [!NOTE]
> Superseded the same day by **r2** ([`reference_audit_2027-01-02_r2.md`](reference_audit_2027-01-02_r2.md)): 31 references (+2) and a claim-by-claim alignment check. The 2026-12-31 fixes ([`reference_audit_2026-12-31.md`](reference_audit_2026-12-31.md)) are carried unchanged.

```mermaid
pie showData
  title "29 references by verification route"
  "DOI, Crossref + doi.org" : 25
  "Publisher URL, HTTP 200" : 4
```

### Where this audit sits

```mermaid
flowchart LR
  A["2026-12-31<br/>IoT-J · 29 refs<br/>4 corrections"] --> B["2027-01-02 r1<br/>JSA · 29 refs<br/>3 brace fixes"] --> C["2027-01-02 r2<br/>JSA · 31 refs<br/>4 claim-wording fixes"]
  style B stroke-width:3px
```

---


Live audit of all 29 references of the Journal of Systems Architecture manuscript
(`paper/main.tex` bibliography via `paper/references.bib` + `elsarticle-num`, BibTeX-generated `main.bbl`).
Audited against live sources on 2027-01-02 (Asia/Seoul).

## Method

- **Crossref REST API** (`https://api.crossref.org/works/<doi>`) for every DOI (25/29):
  the returned title was compared with the bib title by token overlap (all 25 = 1.0), and the publication year,
  author count and container title were recorded.
- **OpenAlex** (`https://api.openalex.org/works/doi:<doi>`) checked `is_retracted` for the same 25 DOIs: 25/25 checked, 0 retracted.
- **DOI handle system** (`https://doi.org/api/handles/<doi>`) confirmed that all 25 DOIs resolve (25/25, responseCode 1).
- **Official publisher pages** for the 4 entries without a DOI (USENIX, Linux Symposium) were fetched with HTTP HEAD: all 4 returned 200.
- **Citation–bibliography sync**: the sequence of first-cited keys in `main.tex` equals the `\bibitem` order of `main.bbl` (29/29), every `\bibitem` is cited and every `\cite` key resolves; no duplicate keys, titles or DOIs.
- **BibTeX**: `bibtex main` with `elsarticle-num.bst` finishes with 0 errors and 1 benign warning (`empty pages in kim2012diapause`, a workshop paper without page numbers).

## Audit summary

| Item | Count |
|---|---|
| Total references in manuscript | 29 |
| Verified by DOI (Crossref + doi.org handle) | 25 |
| Verified from official publisher page (no DOI, HTTP 200) | 4 |
| Title token overlap with Crossref (min / median) | 1.0 / 1.0 |
| Nonexistent / hallucinated | 0 |
| Retracted | 0 (OpenAlex `is_retracted` false for 25/25 DOI references) |
| Unresolved | 0 |
| Entries changed in this pass | 3 (`references.bib`: brace-protect `G. {De Micheli}` in `benini2000survey`, `lu2001comparing`, `simunic2001event` so `elsarticle-num` prints the surname intact) |
| DOIs added or changed | 0 |
| First-citation order == `\bibitem` order | yes (29/29) |

The 2026-12-31 audit (`docs/reference_audit_2026-12-31.md`) is the record of the earlier live pass that fixed the Qiu author name, the Mohammadi article number and the Ruiz-Guirola diacritics; those fixes are carried in the current `references.bib` unchanged.

## Complete verification table (all 29 references)

<details><summary>Show all 29 rows (title, identifier, live verification, status)</summary>

| # | Key | Title (bib) | Identifier | Live verification 2027-01-02 | Status |
|---|---|---|---|---|---|
| 1 | `benini2000survey` | A survey of design techniques for system-level dynamic power management | 10.1109/92.845896 | Crossref: title overlap 1.0, year 2000, 3 authors; doi.org handle OK (responseCode 1) | Verified |
| 2 | `lu2001comparing` | Comparing system level power management policies | 10.1109/54.914592 | Crossref: title overlap 1.0, year 2001, 2 authors; doi.org handle OK (responseCode 1) | Verified |
| 3 | `srivastava1996predictive` | Predictive system shutdown and other architectural techniques for energy efficient programmable computation | 10.1109/92.486080 | Crossref: title overlap 1.0, year 1996, 3 authors; doi.org handle OK (responseCode 1) | Verified |
| 4 | `hwang2000predictive` | A predictive system shutdown method for energy saving of event-driven computation | 10.1145/335043.335046 | Crossref: title overlap 1.0, year 2000, 2 authors; doi.org handle OK (responseCode 1) | Verified |
| 5 | `douglis1995adaptive` | Adaptive disk spin-down policies for mobile computers | https://www.usenix.org/conference/second-usenix-symposium-mobile-and-location-independent-computing/adaptive-disk-spin-down | official publisher URL HTTP 200 | Verified |
| 6 | `helmbold1996dynamic` | A dynamic disk spin-down technique for mobile computing | 10.1145/236387.236423 | Crossref: title overlap 1.0, year 1996, 3 authors; doi.org handle OK (responseCode 1) | Verified |
| 7 | `simunic2001event` | Event-driven power management | 10.1109/43.931003 | Crossref: title overlap 1.0, year 2001, 4 authors; doi.org handle OK (responseCode 1) | Verified |
| 8 | `qiu2001stochastic` | Stochastic modeling of a power-managed system---Construction and optimization | 10.1109/43.952737 | Crossref: title overlap 1.0, year 2001, 3 authors; doi.org handle OK (responseCode 1) | Verified |
| 9 | `pallipadi2007cpuidle` | cpuidle: Do nothing, efficiently | https://www.kernel.org/doc/ols/2007/ols2007v2-pages-119-126.pdf | official publisher URL HTTP 200 | Verified |
| 10 | `raghunathan2002energy` | Energy-aware wireless microsensor networks | 10.1109/79.985679 | Crossref: title overlap 1.0, year 2002, 4 authors; doi.org handle OK (responseCode 1) | Verified |
| 11 | `sinha2001dynamic` | Dynamic power management in wireless sensor networks | 10.1109/54.914626 | Crossref: title overlap 1.0, year 2001, 2 authors; doi.org handle OK (responseCode 1) | Verified |
| 12 | `rault2014energy` | Energy efficiency in wireless sensor networks: A top-down survey | 10.1016/j.comnet.2014.03.027 | Crossref: title overlap 1.0, year 2014, 3 authors; doi.org handle OK (responseCode 1) | Verified |
| 13 | `safaei2021elite` | ELITE: An elaborated cross-layer RPL objective function to achieve energy efficiency in Internet-of-Things devices | 10.1109/JIOT.2020.3011968 | Crossref: title overlap 1.0, year 2021, 3 authors; doi.org handle OK (responseCode 1) | Verified |
| 14 | `michelinakis2021nbiot` | Dissecting energy consumption of NB-IoT devices empirically | 10.1109/JIOT.2020.3013949 | Crossref: title overlap 1.0, year 2021, 6 authors; doi.org handle OK (responseCode 1) | Verified |
| 15 | `eaps2022` | EAPS: Edge-assisted predictive sleep scheduling for 802.11 IoT stations | 10.1109/JSYST.2021.3063922 | Crossref: title overlap 1.0, year 2022, 4 authors; doi.org handle OK (responseCode 1) | Verified |
| 16 | `carroll2010power` | An analysis of power consumption in a smartphone | https://www.usenix.org/conference/usenix-atc-10/analysis-power-consumption-smartphone | official publisher URL HTTP 200 | Verified |
| 17 | `pathak2011finegrained` | Fine-grained power modeling for smartphones using system call tracing | 10.1145/1966445.1966460 | Crossref: title overlap 1.0, year 2011, 5 authors; doi.org handle OK (responseCode 1) | Verified |
| 18 | `lin2017survey` | A survey on Internet of Things: Architecture, enabling technologies, security and privacy, and applications | 10.1109/JIOT.2017.2683200 | Crossref: title overlap 1.0, year 2017, 6 authors; doi.org handle OK (responseCode 1) | Verified |
| 19 | `lee2017cas` | CAS: Context-aware background application scheduling in interactive mobile systems | 10.1109/JSAC.2017.2676918 | Crossref: title overlap 1.0, year 2017, 5 authors; doi.org handle OK (responseCode 1) | Verified |
| 20 | `ko2025rass` | Restoration-aware sleep scheduling framework in energy harvesting Internet of Things: A deep reinforcement learning approach | 10.1109/TSUSC.2024.3442918 | Crossref: title overlap 1.0, year 2025, 3 authors; doi.org handle OK (responseCode 1) | Verified |
| 21 | `ruiz2026wakeup` | Energy management and wakeup for IoT networks powered by energy harvesting | 10.1109/JIOT.2026.3664201 | Crossref: title overlap 1.0, year 2026, 6 authors; doi.org handle OK (responseCode 1) | Verified |
| 22 | `mohammadi2023rls2` | RLS2: An energy efficient reinforcement learning-based sleep scheduling for energy harvesting WBANs | 10.1016/j.comnet.2023.109781 | Crossref: title overlap 1.0, year 2023, 2 authors; doi.org handle OK (responseCode 1) | Verified |
| 23 | `lim2025uatimer` | User-aware adaptive timer for low-overhead power management in mobile/IoT systems | 10.1109/LES.2025.3643620 | Crossref: title overlap 1.0, year 2026, 1 authors; doi.org handle OK (responseCode 1) | Verified |
| 24 | `karlin1994competitive` | Competitive randomized algorithms for nonuniform problems | 10.1007/BF01189993 | Crossref: title overlap 1.0, year 1994, 4 authors; doi.org handle OK (responseCode 1) | Verified |
| 25 | `irani2003online` | Online strategies for dynamic power management in systems with multiple power-saving states | 10.1145/860176.860180 | Crossref: title overlap 1.0, year 2003, 3 authors; doi.org handle OK (responseCode 1) | Verified |
| 26 | `pefkianakis2014idle` | User-driven idle energy save for 802.11x mobile devices | 10.1109/MASS.2014.50 | Crossref: title overlap 1.0, year 2014, 3 authors; doi.org handle OK (responseCode 1) | Verified |
| 27 | `kim2012diapause` | Personalized Diapause: Reducing radio energy consumption of smartphones by network-context aware dormancy predictions | https://www.usenix.org/conference/hotpower12/workshop-program/presentation/kim | official publisher URL HTTP 200 | Verified |
| 28 | `sang2024qos` | QoS-aware power management via scheduling and governing co-optimization on mobile devices | 10.1109/TMC.2024.3438267 | Crossref: title overlap 1.0, year 2024, 6 authors; doi.org handle OK (responseCode 1) | Verified |
| 29 | `saha2022tinyml` | Machine learning for microcontroller-class hardware: A review | 10.1109/JSEN.2022.3210773 | Crossref: title overlap 1.0, year 2022, 3 authors; doi.org handle OK (responseCode 1) | Verified |

</details>

No DOI, page number, author or venue was guessed; every field in `references.bib` matches the cited record.
