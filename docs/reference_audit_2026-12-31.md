# Reference audit — `leemgs/uatimer` (2026-12-31)

> **What this page gives you:** the live 100 % check of the **29 references** in the IoT-J version (8-page IEEEtran build) on 2026-12-31 — 0 nonexistent, 0 retracted, 4 entries corrected — plus the full per-reference table.

## At a glance

| Item | Value | Source |
|---|---:|---|
| References checked | **29** | Audit summary |
| Verified by DOI (Crossref + OpenAlex + doi.org + publisher) | 25 | Audit summary |
| Verified from official publisher page (no DOI) | 4 | Audit summary |
| Nonexistent · retracted · unresolved | **0 · 0 · 0** ✅ | Audit summary |
| Entries corrected | **4** (`references.bib` ×3, `main.tex` ×1) | Corrections table |
| Build | 8 pages (limit 8) · 0 errors · 0 undefined · 0 overfull | Build verification |

> [!NOTE]
> This is the **IoT-J-era** record. After the desk reject the bibliography moved to `elsarticle-num` for JSA and was re-audited in [`reference_audit_2027-01-02.md`](reference_audit_2027-01-02.md) (r1, 29 refs) and [`reference_audit_2027-01-02_r2.md`](reference_audit_2027-01-02_r2.md) (r2, 31 refs).

```mermaid
pie showData
  title "29 references by verification route"
  "DOI: Crossref + OpenAlex + doi.org" : 25
  "Official publisher page, no DOI" : 4
```

### The four corrections in one line each

| # | Key | What was wrong | Fixed where |
|---|---|---|---|
| 1 | `qiu2001stochastic` | 2nd author "Q. Wu" → "Q. Qu" | `references.bib` |
| 2 | `mohammadi2023rls2` | article number stored as issue number | `references.bib` |
| 3 | `ruiz2026wakeup` | missing diacritics in three author names | `main.tex` + `references.bib` |
| 4 | 4 non-DOI entries | official URLs added (kept out of `main.tex`: a 9th page) | `references.bib` |

### How each reference was checked

```mermaid
flowchart LR
  R["29 references"] --> Q{"Has DOI?"}
  Q -- "25" --> CR["Crossref REST"] --> OA["OpenAlex<br/>is_retracted"] --> H["doi.org handle<br/>→ publisher page"]
  Q -- "4" --> P["USENIX / kernel.org<br/>official page"]
  H & P --> S["Citation ↔ bibliography sync<br/>first-cite order = bibitem order"]
```

---


Live 100% audit of the 29 references in the IEEE Internet of Things Journal submission
(`paper/main.tex`, manual `thebibliography`; `paper/references.bib`, metadata copy).
Audited against live sources on 2026-12-31 (Asia/Seoul).

## Method

- **Crossref REST API** (`https://api.crossref.org/works/<doi>`) for every DOI (25/29): title,
  author list and order, container title, volume, issue, pages/article number, published year,
  article type, and retraction/update records (`update-to`, `updated-by`, `relation`).
- **OpenAlex** (`https://api.openalex.org/works/doi:<doi>`) as an independent cross-check and
  retraction flag (`is_retracted`) for the same 25 DOIs.
- **DOI handle system** (`https://doi.org/api/handles/<doi>`) to confirm every DOI resolves and
  points at the publisher record (IEEE Xplore / ACM DL / SpringerLink / Elsevier).
- **Publisher pages / official proceedings** for the 4 entries that have no DOI (USENIX, Linux
  Symposium) and for issue dates where IEEE Xplore gives more detail than Crossref
  (e.g. `ko2025rass` "Jan.–Feb. 2025", `ruiz2026wakeup` "01 May 2026").
- **Citation–bibliography sync** checked programmatically: the sequence of first-cited keys
  equals the `\bibitem` order; every `\bibitem` is cited and every `\cite` key resolves;
  no duplicate keys, titles or DOIs; all `\ref`/`\label` targets exist.

## Audit summary

| Item | Count |
|---|---|
| Total references in manuscript | 29 |
| Verified by DOI (Crossref + OpenAlex + doi.org + publisher page) | 25 |
| Verified from official publisher page (no DOI) | 4 |
| Nonexistent / hallucinated | 0 |
| Retracted | 0 |
| Unresolved | 0 |
| Entries corrected in this pass | 4 (`references.bib` ×3, `main.tex` ×1; see below) |
| DOIs added or changed | 0 |
| Verified official URLs added (`references.bib` only) | 4 |
| Warnings from `bibtex` on `references.bib` after edits | 0 |

No DOI, page number, author or venue was guessed; every value below is backed by the cited
record.

## Corrections made in this pass (before → after)

| # | Key | Field | Before | After | Evidence |
|---|---|---|---|---|---|
| 1 | `qiu2001stochastic` | author (2nd) in `references.bib` | `Q. Qiu and Q. Wu and M. Pedram` | `Q. Qiu and Q. Qu and M. Pedram` | Crossref `10.1109/43.952737`: authors "Q. Qiu; Q. Qu; M. Pedram" (OpenAlex W2157155770 agrees). `main.tex` already had `Q. Qu`; only the `.bib` copy was wrong. |
| 2 | `mohammadi2023rls2` | `number` in `references.bib` | `number = {109781}` | field removed | Crossref `10.1016/j.comnet.2023.109781`: `issue` is null, `article-number` 109781, `page` 109781. 109781 is the article number, not an issue; `main.tex` already printed "art. no. 109781". |
| 3 | `ruiz2026wakeup` | author diacritics in `main.tex` and `references.bib` | `D. E. Ruiz-Guirola, S. Montejo-Sanchez, … O. L. A. Lopez` | `D. E.\ Ru\'iz-Guirola, S.\ Montejo-S\'anchez, … O. L. A.\ L\'opez` (bib: `Ru{\'i}z-Guirola`, `Montejo-S{\'a}nchez`, `L{\'o}pez`) | IEEE Xplore document 11395255 and Crossref `10.1109/JIOT.2026.3664201` print "David E. Ruíz-Guirola", "Samuel Montejo-Sánchez", "Onel L. A. López". |
| 4 | `douglis1995adaptive`, `pallipadi2007cpuidle`, `carroll2010power`, `kim2012diapause` | `url` in `references.bib` | (none) | official USENIX / kernel.org URLs added (see table rows 5, 9, 16, 27) | Publisher pages verified 2026-12-31. Not added to `main.tex`: page 8 is full — adding these four URLs pushed the build to 9 pages (tested), violating the 8-page limit. |

No other field of the 29 entries changed. `paper/REFERENCE_VERIFICATION.md` (the 2026-12-17/18
record) was left as the historical record; this file supersedes it for the 2026-12-31 state.

## Complete verification table (all 29 references)

<details><summary>Show all 29 rows (title, venue, identifier, live verification, status)</summary>

| # | Key | Reference (title, venue) | Identifier | Live verification | Status |
|---|---|---|---|---|---|
| 1 | `benini2000survey` | A survey of design techniques for system-level dynamic power management, IEEE TVLSI 8(3) 299–316, Jun. 2000 | 10.1109/92.845896 | Crossref works/10.1109/92.845896; OpenAlex W2136244995; doi.org → ieeexplore.ieee.org/document/845896/ | Verified, metadata matches, not retracted |
| 2 | `lu2001comparing` | Comparing system level power management policies, IEEE Design & Test Comput. 18(2) 10–19, 2001 | 10.1109/54.914592 | Crossref; OpenAlex W2000162505; doi.org → ieeexplore.ieee.org/document/914592/ | Verified, not retracted |
| 3 | `srivastava1996predictive` | Predictive system shutdown and other architectural techniques…, IEEE TVLSI 4(1) 42–55, Mar. 1996 | 10.1109/92.486080 | Crossref; OpenAlex W2020142038; doi.org → ieeexplore.ieee.org/document/486080/ | Verified, not retracted |
| 4 | `hwang2000predictive` | A predictive system shutdown method for energy saving of event-driven computation, ACM TODAES 5(2) 226–241, Apr. 2000 | 10.1145/335043.335046 | Crossref; OpenAlex W2053784242; doi.org → dl.acm.org/doi/10.1145/335043.335046 | Verified, not retracted |
| 5 | `douglis1995adaptive` | Adaptive disk spin-down policies for mobile computers, Proc. 2nd USENIX Symp. Mobile and Location-Independent Computing, Ann Arbor, MI, Apr. 1995, 121–137 | no DOI; USENIX page: https://www.usenix.org/conference/second-usenix-symposium-mobile-and-location-independent-computing/adaptive-disk-spin-down | USENIX conference page (authors Fred Douglis, P. Krishnan, Brian Bershad; Ann Arbor, MI, Apr. 1995); the authors' revised version (USENIX Computing Systems 1995 PDF) states the original appeared in the same symposium, pages 121–137, April 1995 | Verified (publisher page) |
| 6 | `helmbold1996dynamic` | A dynamic disk spin-down technique for mobile computing, Proc. MobiCom 1996, 130–142 | 10.1145/236387.236423 | Crossref; OpenAlex W2061193308; doi.org → dl.acm.org/doi/10.1145/236387.236423 | Verified, not retracted |
| 7 | `simunic2001event` | Event-driven power management, IEEE TCAD 20(7) 840–857, Jul. 2001 | 10.1109/43.931003 | Crossref; OpenAlex W2146510091; doi.org → ieeexplore.ieee.org/document/931003/ | Verified, not retracted |
| 8 | `qiu2001stochastic` | Stochastic modeling of a power-managed system—Construction and optimization, IEEE TCAD 20(10) 1200–1217, 2001 | 10.1109/43.952737 | Crossref (authors Q. Qiu, Q. Qu, M. Pedram); OpenAlex W2157155770; doi.org → ieeexplore.ieee.org/document/952737/ | Verified after bib author fix, not retracted |
| 9 | `pallipadi2007cpuidle` | cpuidle: Do nothing, efficiently, Proc. Linux Symp. vol. 2, Ottawa, ON, Canada, Jun. 2007, 119–126 | no DOI; kernel.org proceedings PDF: https://www.kernel.org/doc/ols/2007/ols2007v2-pages-119-126.pdf | kernel.org OLS 2007 proceedings v2 (authors V. Pallipadi, S. Li, A. Belay; paper spans pp. 119–126); linuxsymposium.org archive listing | Verified (publisher PDF) |
| 10 | `raghunathan2002energy` | Energy-aware wireless microsensor networks, IEEE Signal Process. Mag. 19(2) 40–50, Mar. 2002 | 10.1109/79.985679 | Crossref; OpenAlex W2136982937; doi.org → ieeexplore.ieee.org/document/985679/ | Verified, not retracted |
| 11 | `sinha2001dynamic` | Dynamic power management in wireless sensor networks, IEEE Design & Test Comput. 18(2) 62–74, 2001 | 10.1109/54.914626 | Crossref; OpenAlex W2055746889; doi.org → ieeexplore.ieee.org/document/914626/ | Verified, not retracted |
| 12 | `rault2014energy` | Energy efficiency in wireless sensor networks: A top-down survey, Comput. Netw. 67, 104–122, Jul. 2014 | 10.1016/j.comnet.2014.03.027 | Crossref; OpenAlex W2083835467; doi.org → sciencedirect (S1389128614001418) | Verified, not retracted |
| 13 | `safaei2021elite` | ELITE: An elaborated cross-layer RPL objective function…, IEEE IoT-J 8(2) 1169–1182, Jan. 2021 | 10.1109/JIOT.2020.3011968 | Crossref; OpenAlex W3046042204; doi.org → ieeexplore.ieee.org/document/9148607/ | Verified, not retracted |
| 14 | `michelinakis2021nbiot` | Dissecting energy consumption of NB-IoT devices empirically, IEEE IoT-J 8(2) 1224–1242, Jan. 2021 | 10.1109/JIOT.2020.3013949 | Crossref; OpenAlex W3016459522; doi.org → ieeexplore.ieee.org/document/9159902/ | Verified, not retracted |
| 15 | `eaps2022` | EAPS: Edge-assisted predictive sleep scheduling for 802.11 IoT stations, IEEE Syst. J. 16(1) 591–602, Mar. 2022 | 10.1109/JSYST.2021.3063922 | Crossref; OpenAlex W3037985046; doi.org → ieeexplore.ieee.org/document/9393621/ | Verified, not retracted |
| 16 | `carroll2010power` | An analysis of power consumption in a smartphone, Proc. USENIX ATC 2010, 271–284 | no DOI; USENIX page: https://www.usenix.org/conference/usenix-atc-10/analysis-power-consumption-smartphone | USENIX ATC '10 page (Aaron Carroll, Gernot Heiser; Boston, MA, Jun. 2010; USENIX BibTeX); authors' official BibTeX (trustworthy.systems, NICTA/UNSW) gives pages 271–284 | Verified (publisher page) |
| 17 | `pathak2011finegrained` | Fine-grained power modeling for smartphones using system call tracing, Proc. EuroSys 2011, 153–168 | 10.1145/1966445.1966460 | Crossref; OpenAlex W2136334324; doi.org → dl.acm.org/doi/10.1145/1966445.1966460 | Verified, not retracted |
| 18 | `lin2017survey` | A survey on Internet of Things: Architecture, enabling technologies, security and privacy, and applications, IEEE IoT-J 4(5) 1125–1142, Oct. 2017 | 10.1109/JIOT.2017.2683200 | Crossref; OpenAlex W2596636257; doi.org → ieeexplore.ieee.org/document/7879243/ | Verified, not retracted |
| 19 | `lee2017cas` | CAS: Context-aware background application scheduling in interactive mobile systems, IEEE JSAC 35(5) 1013–1029, May 2017 | 10.1109/JSAC.2017.2676918 | Crossref; OpenAlex W2593633624; doi.org → ieeexplore.ieee.org/document/7869347/ | Verified, not retracted |
| 20 | `ko2025rass` | Restoration-aware sleep scheduling framework in energy harvesting IoT: A deep RL approach, IEEE Trans. Sustainable Comput. 10(1) 190–198, Jan./Feb. 2025 | 10.1109/TSUSC.2024.3442918 | Crossref; OpenAlex W4401536948; doi.org → ieeexplore.ieee.org/document/10636070/ (IEEE Xplore: Volume 10, Issue 1, Jan.–Feb. 2025, pp. 190–198) | Verified, not retracted |
| 21 | `ruiz2026wakeup` | Energy management and wakeup for IoT networks powered by energy harvesting, IEEE IoT-J 13(9) 18574–18591, May 2026 | 10.1109/JIOT.2026.3664201 | Crossref; OpenAlex W7128694374; doi.org → ieeexplore.ieee.org/document/11395255 (Vol. 13, Issue 9, 01 May 2026; authors Ruíz-Guirola, Montejo-Sánchez, Leyva-Mayorga, Han, Popovski, López) | Verified after diacritics fix, not retracted |
| 22 | `mohammadi2023rls2` | RLS2: An energy efficient reinforcement learning-based sleep scheduling for energy harvesting WBANs, Comput. Netw. 229, art. no. 109781, Jun. 2023 | 10.1016/j.comnet.2023.109781 | Crossref (authors Razieh Mohammadi, Zahra Shirmohammadi; vol. 229, article 109781); OpenAlex W4366608944; doi.org → sciencedirect (S1389128623002268) | Verified after bib `number` fix, not retracted |
| 23 | `lim2025uatimer` | User-aware adaptive timer for low-overhead power management in mobile/IoT systems, IEEE Embedded Syst. Lett. 18(6) 646–649, Dec. 2026 | 10.1109/LES.2025.3643620 | Crossref (published 2026-12; created 2025-12-12); OpenAlex W7114906860; doi.org → ieeexplore.ieee.org/document/11299084/ | Verified, not retracted |
| 24 | `karlin1994competitive` | Competitive randomized algorithms for nonuniform problems, Algorithmica 11(6) 542–571, Jun. 1994 | 10.1007/BF01189993 | Crossref; OpenAlex W3137684744; doi.org → link.springer.com/10.1007/BF01189993 | Verified, not retracted |
| 25 | `irani2003online` | Online strategies for dynamic power management in systems with multiple power-saving states, ACM TECS 2(3) 325–346, Aug. 2003 | 10.1145/860176.860180 | Crossref; OpenAlex W2156886733; doi.org → dl.acm.org/doi/10.1145/860176.860180 | Verified, not retracted |
| 26 | `pefkianakis2014idle` | User-driven idle energy save for 802.11x mobile devices, Proc. IEEE MASS 2014, 282–290 | 10.1109/MASS.2014.50 | Crossref; OpenAlex W2069943548; doi.org → ieeexplore.ieee.org/document/7035696/ | Verified, not retracted |
| 27 | `kim2012diapause` | Personalized Diapause: Reducing radio energy consumption of smartphones by network-context aware dormancy predictions, Proc. HotPower 2012, Hollywood, CA, USA, Oct. 2012 | no DOI; USENIX page: https://www.usenix.org/conference/hotpower12/workshop-program/presentation/kim | USENIX HotPower '12 program page and paper PDF (Yeseong Kim, Jihong Kim, Seoul National University; Hollywood, CA, Oct. 2012) | Verified (publisher page) |
| 28 | `sang2024qos` | QoS-aware power management via scheduling and governing co-optimization on mobile devices, IEEE Trans. Mobile Comput. 23(12) 13654–13669, Dec. 2024 | 10.1109/TMC.2024.3438267 | Crossref; OpenAlex W4401325834; doi.org → ieeexplore.ieee.org/document/10623412/ | Verified, not retracted |
| 29 | `saha2022tinyml` | Machine learning for microcontroller-class hardware: A review, IEEE Sensors J. 22(22) 21362–21390, Nov. 2022 | 10.1109/JSEN.2022.3210773 | Crossref; OpenAlex W4309287541; doi.org → ieeexplore.ieee.org/document/9912325/ | Verified, not retracted |

</details>

## Citation / bibliography consistency

- `\cite` keys: 29 unique, all present as `\bibitem`s; `\bibitem`s: 29, all cited at least once.
- `\bibitem` order equals first-citation order (programmatic check).
- `references.bib`: 29 entries, same keys and order as `main.tex`; no duplicate DOIs or titles;
  `bibtex` (ieeetr.bst) runs with 0 warnings and 29 rendered entries.
- All `\ref`/`\eqref` targets resolve to an existing `\label`.

## Build verification

- Build command (from `paper/README.md`): `cd paper && pdflatex -interaction=nonstopmode main.tex`
  (run twice), TinyTeX `pdflatex` with `IEEEtran.cls` (V1.8b) and `pgfplots` (pgfplots was
  installed into the local TinyTeX tree for this build; source unchanged by it).
- Result: **8 pages** (limit 8), 0 LaTeX errors, 0 undefined references/citations, 0 overfull
  boxes, 0 `??` in the PDF; `python3 tools/check_pdf_layout.py paper/main.pdf` → "layout ok".
- Text diff of the rebuilt PDF against the pre-edit PDF (built from the previous commit with the
  same toolchain): only the three accented author names on page 8 changed; all other pages are
  text-identical.
- Adding the four verified URLs to the printed bibliography in `main.tex` was tested and produces
  a 9-page PDF, so they were kept out of `main.tex` and added only to `references.bib`.

## Notes / author-decision items

- **`lim2025uatimer`** is the author's own preliminary IEEE Embedded Systems Letters article
  (G. Lim, vol. 18, no. 6, pp. 646–649, Dec. 2026, published online 2025-12-12). Crossref and
  IEEE Xplore confirm the DOI `10.1109/LES.2025.3643620` and the details.
- **`ko2025rass`** issue date "Jan./Feb. 2025" was checked against IEEE Xplore (Vol. 10, Issue 1,
  Jan.–Feb. 2025) — correct as printed (Crossref only records 2025-01).
- **In-text identifiers outside the bibliography** (not altered; checked for information only):
  "Zenodo 24407093" resolves to record *Energy Measurements of Three Edge-to-Gateway Submission
  Strategies for Livestock IoT* (published 2026-11-20, DOI 10.5281/zenodo.24407093); the
  "SIGCOMM'21 artifact" mention on the same page is prose only and has no bibliography entry
  (adding one would exceed the 8-page limit).
- **Months in `references.bib`**: the `.bib` metadata copy does not carry `month` fields for the
  DOI entries (the printed `main.tex` bibliography does, matching the publisher issue dates).
  This is cosmetic and was left unchanged to keep the diff scoped to verified errors.
- No conflicts between sources were found; no author decision is pending from this audit.
