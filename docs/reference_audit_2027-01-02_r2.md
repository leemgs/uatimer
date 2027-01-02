# Reference audit (live) — `leemgs/uatimer` JSA manuscript, r2 (2027-01-02)

> **What this page gives you:** the r2 live audit of all **31 references** (2027-01-02) — every DOI resolves, 0 hallucinated, 0 retracted, 2 references added ([30] SIGCOMM'21, [31] Zenodo dataset), and a sentence-by-sentence check that each citation says what the cited work reports (4 wording fixes).

## At a glance

| Item | Value | Source |
|---|---:|---|
| References checked | **31** (r1: 29) | Audit summary |
| Crossref DOIs verified field by field | 26 | Audit summary |
| DataCite / Zenodo DOI | 1 | Audit summary |
| Non-DOI official URLs, HTTP 200 | 4 | Audit summary |
| doi.org handles resolving | **27 / 27** ✅ | Method |
| Nonexistent · retracted · unresolved · duplicates | **0 · 0 · 0 · 0** ✅ | Audit summary |
| References added | **2** — [30] `narayanan2021variegated`, [31] `neves2026livestock` | Audit summary |
| Bibliographic field corrections | 0 | Audit summary |
| Citation sites checked for claim alignment | 28 sites · 31 keys → **4 wording fixes** | Method · Claim alignment |

```mermaid
pie showData
  title "31 references by verification route"
  "Crossref DOI" : 26
  "DataCite or Zenodo DOI" : 1
  "Official URL, HTTP 200" : 4
```

### What changed from r1 to r2

```mermaid
flowchart TD
  R1["r1: 29 references<br/>all re-verified, 0 field changes"] --> R2["r2: 31 references"]
  N1["+ [30] SIGCOMM'21 5G power study<br/>prose-only before"] --> R2
  N2["+ [31] Zenodo dataset 24407093<br/>prose-only before"] --> R2
  R2 --> CA["Claim alignment · 4 fixes"]
  CA --> W1["§1 ELITE is routing,<br/>not duty cycling"]
  CA --> W2["§1 'across deployments'<br/>→ 'varies with usage'"]
  CA --> W3["§1 IoT survey moved<br/>to §2.2 context sources"]
  CA --> W4["§7.3 real citations +<br/>not like-for-like caveat"]
```

> [!TIP]
> Printed numbers follow first-citation order, so moving `lin2017survey` shifted the preliminary letter from [23] to [22] — the manuscript always uses `\cite{…}`, never a hard-coded number.

---


Live audit of all **31** references of the Journal of Systems Architecture manuscript
(`paper/main.tex` bibliography via `paper/references.bib` + `elsarticle-num`; `paper/main.bbl` = 31 `\bibitem`s,
numbered in first-citation order). Audited against live sources on **2027-01-02 (Asia/Seoul)**.

## Method

- **Crossref REST API** (`https://api.crossref.org/works/<doi>`) for every Crossref DOI (26/31): the returned
  title was compared with the bib title by token overlap, and the publication year, author count and family names,
  container title, volume, issue and pages were compared field by field with `references.bib`.
- **doi.org handle API** (`https://doi.org/api/handles/<doi>`) confirmed that every DOI resolves
  (27/27: 26 Crossref + 1 Zenodo/DataCite, `responseCode` 1).
- **OpenAlex** (`https://api.openalex.org/works/doi:<doi>`) checked `is_retracted` for the Crossref DOIs:
  none retracted.
- **DataCite + Zenodo API** for the dataset DOI `10.5281/zenodo.24407093` (record 24407093): title, publisher
  (Zenodo), publication date (2026-11-20), creators and resource type (Dataset) matched; record page HTTP 200.
- **HTTP GET** for the four entries without a DOI (official USENIX / kernel.org pages): 4/4 returned 200.
- **GitHub API** for the SIGCOMM'21 artifact repository cited in [30]: repository HTTP 200, latest commit
  `35aaf2857550c7f4c736fe9b01e894253a777e4e` (2021-09-16).
- **Citation–bibliography sync**: 31 unique `\cite` keys, all present in the bib; 31 bib entries, all cited
  at least once; no duplicate DOI, no duplicate title; `bibtex main` finishes with 0 errors and one benign warning
  (`empty pages in kim2012diapause`, a workshop paper without page numbers).
- **Claim-to-reference content alignment**: every in-text sentence that carries a `\cite{...}` (28 citation sites,
  31 keys) was compared with what the cited work actually reports; findings and the four wording fixes are listed
  under "Claim alignment" below.

## Audit summary

| Item | Count |
|---|---|
| Total references in manuscript | 31 |
| Crossref DOIs verified live (title, year, authors, venue, vol/issue/pages) | 26 |
| DataCite/Zenodo DOI verified live | 1 |
| Non-DOI official URLs HTTP 200 | 4 |
| Nonexistent / hallucinated | 0 |
| Retracted (OpenAlex `is_retracted`) | 0 |
| Unresolved DOIs (doi.org handle) | 0 |
| Duplicate DOI / duplicate title / uncited / missing | 0 / 0 / 0 / 0 |
| References added in r2 | 2 ([30] SIGCOMM'21 5G power study; [31] Zenodo dataset 24407093) |
| Bibliographic field corrections needed in r2 | 0 (all 29 r1 entries re-confirmed unchanged) |
| Access dates added | 6 entries (4 URL-only entries + [30] artifact URL + [31] Zenodo record) |
| Claim-alignment wording fixes | 4 (see below) |

## Complete verification table (all 31 references; "printed #" = number in the PDF)

<details><summary>Show all 31 rows (printed number, title, identifier, live verification, status)</summary>

| Printed # | Key | Title (bib) | Identifier | Live verification 2027-01-02 | Status |
|---|---|---|---|---|---|
| 1 | `benini2000survey` | A survey of design techniques for system-level dynamic power management | `10.1109/92.845896` | Crossref: title overlap 1.00, 2000, 3 authors, IEEE Transactions on Very Large Scale Integration (VLSI) Systems 8(3) 299-316; doi.org handle 1; OpenAlex retracted=False | Verified |
| 2 | `lu2001comparing` | Comparing system level power management policies | `10.1109/54.914592` | Crossref: title overlap 1.00, 2001, 2 authors, IEEE Design & Test of Computers 18(2) 10-19; doi.org handle 1; OpenAlex retracted=False | Verified |
| 3 | `srivastava1996predictive` | Predictive system shutdown and other architectural techniques for energy efficient programmable computation | `10.1109/92.486080` | Crossref: title overlap 1.00, 1996, 3 authors, IEEE Transactions on Very Large Scale Integration (VLSI) Systems 4(1) 42-55; doi.org handle 1; OpenAlex retracted=False | Verified |
| 4 | `hwang2000predictive` | A predictive system shutdown method for energy saving of event-driven computation | `10.1145/335043.335046` | Crossref: title overlap 1.00, 2000, 2 authors, ACM Transactions on Design Automation of Electronic Systems 5(2) 226-241; doi.org handle 1; OpenAlex retracted=False | Verified |
| 5 | `douglis1995adaptive` | Adaptive disk spin-down policies for mobile computers | https://www.usenix.org/conference/second-usenix-symposium-mobile-and-location-independent-computing/adaptive-disk-spin-down | Official publisher URL HTTP 200 (GET, 2027-01-02) | Verified |
| 6 | `helmbold1996dynamic` | A dynamic disk spin-down technique for mobile computing | `10.1145/236387.236423` | Crossref: title overlap 1.00, 1996, 3 authors, Proceedings of the 2nd annual international conference on Mobile computing and networking (proceedings) 130-142; doi.org handle 1; OpenAlex retracted=False | Verified |
| 7 | `simunic2001event` | Event-driven power management | `10.1109/43.931003` | Crossref: title overlap 1.00, 2001, 4 authors, IEEE Transactions on Computer-Aided Design of Integrated Circuits and Systems 20(7) 840-857; doi.org handle 1; OpenAlex retracted=False | Verified |
| 8 | `qiu2001stochastic` | Stochastic modeling of a power-managed system—Construction and optimization | `10.1109/43.952737` | Crossref: title overlap 1.00, 2001, 3 authors, IEEE Transactions on Computer-Aided Design of Integrated Circuits and Systems 20(10) 1200-1217; doi.org handle 1; OpenAlex retracted=False | Verified |
| 9 | `pallipadi2007cpuidle` | cpuidle: Do nothing, efficiently | https://www.kernel.org/doc/ols/2007/ols2007v2-pages-119-126.pdf | Official publisher URL HTTP 200 (GET, 2027-01-02) | Verified |
| 10 | `raghunathan2002energy` | Energy-aware wireless microsensor networks | `10.1109/79.985679` | Crossref: title overlap 1.00, 2002, 4 authors, IEEE Signal Processing Magazine 19(2) 40-50; doi.org handle 1; OpenAlex retracted=False | Verified |
| 11 | `sinha2001dynamic` | Dynamic power management in wireless sensor networks | `10.1109/54.914626` | Crossref: title overlap 1.00, 2001, 2 authors, IEEE Design & Test of Computers 18(2) 62-74; doi.org handle 1; OpenAlex retracted=False | Verified |
| 12 | `rault2014energy` | Energy efficiency in wireless sensor networks: A top-down survey | `10.1016/j.comnet.2014.03.027` | Crossref: title overlap 1.00, 2014, 3 authors, Computer Networks 67(None) 104-122; doi.org handle 1; OpenAlex retracted=False | Verified |
| 13 | `safaei2021elite` | ELITE: An elaborated cross-layer RPL objective function to achieve energy efficiency in Internet-of-Things devices | `10.1109/JIOT.2020.3011968` | Crossref: title overlap 1.00, 2021, 3 authors, IEEE Internet of Things Journal 8(2) 1169-1182; doi.org handle 1; OpenAlex retracted=False | Verified |
| 14 | `michelinakis2021nbiot` | Dissecting energy consumption of NB-IoT devices empirically | `10.1109/JIOT.2020.3013949` | Crossref: title overlap 1.00, 2021, 6 authors, IEEE Internet of Things Journal 8(2) 1224-1242; doi.org handle 1; OpenAlex retracted=False | Verified |
| 15 | `eaps2022` | EAPS: Edge-assisted predictive sleep scheduling for 802.11 IoT stations | `10.1109/JSYST.2021.3063922` | Crossref: title overlap 1.00, 2022, 4 authors, IEEE Systems Journal 16(1) 591-602; doi.org handle 1; OpenAlex retracted=False | Verified |
| 16 | `carroll2010power` | An analysis of power consumption in a smartphone | https://www.usenix.org/conference/usenix-atc-10/analysis-power-consumption-smartphone | Official publisher URL HTTP 200 (GET, 2027-01-02) | Verified |
| 17 | `pathak2011finegrained` | Fine-grained power modeling for smartphones using system call tracing | `10.1145/1966445.1966460` | Crossref: title overlap 1.00, 2011, 5 authors, Proceedings of the sixth conference on Computer systems (proceedings) 153-168; doi.org handle 1; OpenAlex retracted=False | Verified |
| 27 | `lin2017survey` | A survey on Internet of Things: Architecture, enabling technologies, security and privacy, and applications | `10.1109/JIOT.2017.2683200` | Crossref: title overlap 1.00, 2017, 6 authors, IEEE Internet of Things Journal 4(5) 1125-1142; doi.org handle 1; OpenAlex retracted=False | Verified |
| 18 | `lee2017cas` | CAS: Context-aware background application scheduling in interactive mobile systems | `10.1109/JSAC.2017.2676918` | Crossref (re-queried after an HTTP 429): title overlap 1.00, 2017, 5 authors, IEEE Journal on Selected Areas in Communications 35(5) 1013-1029; doi.org handle 1; OpenAlex retracted=False | Verified |
| 19 | `ko2025rass` | Restoration-aware sleep scheduling framework in energy harvesting Internet of Things: A deep reinforcement learning approach | `10.1109/TSUSC.2024.3442918` | Crossref: title overlap 1.00, 2025, 3 authors, IEEE Transactions on Sustainable Computing 10(1) 190-198; doi.org handle 1; OpenAlex retracted=False | Verified |
| 20 | `ruiz2026wakeup` | Energy management and wakeup for IoT networks powered by energy harvesting | `10.1109/JIOT.2026.3664201` | Crossref: title overlap 1.00, 2026, 6 authors, IEEE Internet of Things Journal 13(9) 18574-18591; doi.org handle 1; OpenAlex retracted=False | Verified |
| 21 | `mohammadi2023rls2` | RLS2: An energy efficient reinforcement learning-based sleep scheduling for energy harvesting WBANs | `10.1016/j.comnet.2023.109781` | Crossref: title overlap 1.00, 2023, 2 authors, Computer Networks 229(None) 109781; doi.org handle 1; OpenAlex retracted=False | Verified |
| 22 | `lim2025uatimer` | User-aware adaptive timer for low-overhead power management in mobile/IoT systems | `10.1109/LES.2025.3643620` | Crossref: title overlap 1.00, 2026, 1 authors, IEEE Embedded Systems Letters 18(6) 646-649; doi.org handle 1; OpenAlex retracted=False | Verified |
| 23 | `karlin1994competitive` | Competitive randomized algorithms for nonuniform problems | `10.1007/BF01189993` | Crossref: title overlap 1.00, 1994, 4 authors, Algorithmica 11(6) 542-571; doi.org handle 1; OpenAlex retracted=False | Verified |
| 24 | `irani2003online` | Online strategies for dynamic power management in systems with multiple power-saving states | `10.1145/860176.860180` | Crossref: title overlap 1.00, 2003, 3 authors, ACM Transactions on Embedded Computing Systems 2(3) 325-346; doi.org handle 1; OpenAlex retracted=False | Verified |
| 25 | `pefkianakis2014idle` | User-driven idle energy save for 802.11x mobile devices | `10.1109/MASS.2014.50` | Crossref: title overlap 1.00, 2014, 3 authors, 2014 IEEE 11th International Conference on Mobile Ad Hoc and Sensor Systems (proceedings) 282-290; doi.org handle 1; OpenAlex retracted=False | Verified |
| 26 | `kim2012diapause` | Personalized Diapause: Reducing radio energy consumption of smartphones by network-context aware dormancy predictions | https://www.usenix.org/conference/hotpower12/workshop-program/presentation/kim | Official publisher URL HTTP 200 (GET, 2027-01-02) | Verified |
| 28 | `sang2024qos` | QoS-aware power management via scheduling and governing co-optimization on mobile devices | `10.1109/TMC.2024.3438267` | Crossref: title overlap 1.00, 2024, 6 authors, IEEE Transactions on Mobile Computing 23(12) 13654-13669; doi.org handle 1; OpenAlex retracted=False | Verified |
| 29 | `saha2022tinyml` | Machine learning for microcontroller-class hardware: A review | `10.1109/JSEN.2022.3210773` | Crossref: title overlap 1.00, 2022, 3 authors, IEEE Sensors Journal 22(22) 21362-21390; doi.org handle 1; OpenAlex retracted=False | Verified |
| 30 | `narayanan2021variegated` | A variegated look at 5G in the wild: Performance, power, and QoE implications | `10.1145/3452296.3472923` | Crossref: title overlap 0.62 (Crossref stores the shortened title 'A variegated look at 5G in the wild'; the full title is printed on the paper and the ACM DL page), 2021, 12 authors, Proc. ACM SIGCOMM 2021, pp. 610-625; doi.org handle 1; OpenAlex retracted=False; artifact repo github.com/SIGCOMM21-5G/artifact HTTP 200 (pinned commit 35aaf2857550c7f4c736fe9b01e894253a777e4e) | Verified |
| 31 | `neves2026livestock` | Energy measurements of three edge-to-gateway submission strategies for livestock IoT | `10.5281/zenodo.24407093` | DataCite + Zenodo API: dataset, publisher Zenodo, published 2026-11-20, creators R. Neves, J. M. Q. R. Sarmento, F. B. N. dos Santos (INESC TEC); record https://zenodo.org/records/24407093 HTTP 200; doi.org handle 1 | Verified |

</details>

## Claim alignment (every citation sentence checked)

| # | Location | Sentence (before) | Finding | Action in r2 |
|---|---|---|---|---|
| 1 | §1 | "hierarchical sensing, node-level power management and protocol duty cycling reduce active time further [10–13]" | [13] (Safaei et al., ELITE) is a cross-layer RPL *routing objective*, not protocol duty cycling | added "energy-efficient routing" to the list: "hierarchical sensing, node-level power management, energy-efficient routing and protocol duty cycling [10–13]" |
| 2 | §1 | "mobile measurements show that suspended states materially affect device energy and that activity varies widely across deployments [16, 17]" | [17] (Pathak et al., EuroSys'11) is a system-call-tracing power model of one phone family; "across deployments" overstates it | reworded: "mobile measurements show that the idle and suspended states materially affect device energy and that the energy share of each state varies widely with usage [16, 17]" |
| 3 | §1 | "recent context-aware, predictive and learning-based sleep policies~\\cite{lin2017survey,lee2017cas,eaps2022,ko2025rass,ruiz2026wakeup,mohammadi2023rls2} add state, inference or retraining" | `lin2017survey` [27] is a general IoT architecture/technology survey, not a sleep policy | removed from the sleep-policy list (now `lee2017cas,eaps2022,ko2025rass,ruiz2026wakeup,mohammadi2023rls2`); cited instead in §2.2 for the context sources a device-side policy can observe ("IoT surveys catalogue the application and context sources ... [27]"). Printed numbers follow first-citation order: the preliminary letter shifted from [23] to [22], `lin2017survey` is now [27] in §2.2. |
| 4 | §7.3 | "Monsoon segments ... (SIGCOMM'21 artifact) carry 2.3–3.2 W and Nordic PPK2 runs ... (Zenodo 24407093) 41.7 and 138.0 mW, against modeled 60 and 150 mW ... 17–50 times optimistic" | both sources were prose-only (no bibliography entry), and the comparison is not like-for-like (RRC connected loop power vs window-average synthetic profile power) | added [30] and [31] with verified metadata; rewrote as a conditional, non-like-for-like order-of-magnitude check and deferred the like-for-like comparison (screen-off idle current, PPK2 idle/suspend current) to the protocol in §7.4 |

All other citation sentences were confirmed consistent with the cited work, e.g. [1] survey of system-level DPM;
[3] Srivastava et al. regression on previous active and idle periods; [4] Hwang & Wu exponential average with
misprediction correction; [5, 6] adaptive disk spin-down; [7, 8] stochastic/event-driven DPM; [9] Linux
`cpuidle`/`menu` governor (predicted duration + residency constraint per CPU); [10–12] sensor-network power
management; [14, 15] NB-IoT PSM/eDRX and 802.11 predictive sleep; [19] DRL sleep scheduling for energy-harvesting
IoT; [20, 21] energy-harvesting wake-up/sleep scheduling; [23] 2-competitive timeout (Karlin et al.);
[24] multiple sleep states (Irani et al.); [25, 26] user-driven idle energy and network-context dormancy prediction;
[28] QoS-aware scheduling/governor co-optimization; [29] TinyML review; [22] the author's preliminary IEEE ESL letter.

## Notes

- **`lee2017cas`** (`10.1109/JSAC.2017.2676918`): the first overnight Crossref request for this DOI returned HTTP 429
  (rate limit); a direct re-query returned the record (title overlap 1.00, 2017, 5 authors, IEEE JSAC 35(5)
  1013–1029), and doi.org handle (1) and OpenAlex (`is_retracted=False`) were confirmed separately.
- **`narayanan2021variegated` [30]**: Crossref stores the shortened title "A variegated look at 5G in the wild";
  the published paper title (PDF, ACM DL, SIGCOMM'21 artifact repository) carries the subtitle "Performance, power,
  and QoE implications" and 12 authors; pages 610–625; DOI 10.1145/3452296.3472923.
- **`neves2026livestock` [31]**: a Zenodo dataset (not a journal article), so it has no Crossref record; it is
  registered with DataCite (DOI 10.5281/zenodo.24407093), published 2026-11-20, and the DOI resolves.
- **Author-name rendering**: `{De Micheli}` (braces) and the LaTeX escapes in `ruiz2026wakeup`
  (`Ru{\'i}z-Guirola`, `Montejo-S{\'a}nchez`, `L{\'o}pez`) are intentional so `elsarticle-num` prints the
  surnames with the correct diacritics; Crossref family names match once the escapes are resolved.
- **`kim2012diapause`**: USENIX HotPower '12 workshop paper without page numbers; BibTeX's benign
  "empty pages" warning is expected.
- The r1 audit (`docs/reference_audit_2027-01-02.md`) recorded the same 29 entries; every one of them was
  re-verified live in this pass and no bibliographic field had to be changed.
