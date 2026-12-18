# Reference verification record (29 references in the submission)

Checked: 2026-12-17 (Asia/Seoul), re-checked 2026-12-18 (Asia/Seoul; 29th entry added and all entries re-sorted into first-citation order). Each DOI in `paper/main.tex` was resolved through the Crossref
REST API (`api.crossref.org/works/<doi>`) and its title, venue, volume, issue, pages, year and
author list were compared with the `\bibitem` entry. The four entries without a DOI were checked
against the publisher's own pages (USENIX proceedings, Linux Symposium proceedings, HotPower).
`paper/references.bib` carries the same data and passes a `bibtex` run without warnings.

**Result: 29 references, 25 resolved by DOI, 4 verified from the publisher page, 0 unresolved.**
Thirty entries were verified in this pass; two of them (`shye2009wild`, `balasubramanian2009energy`,
both mobile-measurement studies that are tangential to the argument) were dropped afterwards to keep
the manuscript within the eight-page limit. The remaining 28 are listed here, together with the 29th entry (the author's preliminary IEEE
Embedded Systems Letters article) added on 2026-12-18.

| # | key | entry (short title) | DOI | verification basis |
|---|---|---|---|---|
| 1 | `benini2000survey` | A survey of design techniques for system-level dynamic power management | `10.1109/92.845896` | Crossref: IEEE Transactions on Very Large Scale Integration (VLSI) Systems; vol.8 no.3 pp.299-316; 2000 |
| 2 | `lu2001comparing` | Comparing system level power management policies | `10.1109/54.914592` | Crossref: IEEE Design & Test of Computers; vol.18 no.2 pp.10-19; 2001 |
| 3 | `srivastava1996predictive` | Predictive system shutdown and other architectural techniques for energy efficient programmable computation | `10.1109/92.486080` | Crossref: IEEE Transactions on Very Large Scale Integration (VLSI) Systems; vol.4 no.1 pp.42-55; 1996 |
| 4 | `hwang2000predictive` | A predictive system shutdown method for energy saving of event-driven computation | `10.1145/335043.335046` | Crossref: ACM Transactions on Design Automation of Electronic Systems; vol.5 no.2 pp.226-241; 2000 |
| 5 | `douglis1995adaptive` | Adaptive disk spin-down policies for mobile computers | — | Publisher page: USENIX 2nd Symp. Mobile and Location-Independent Computing, Ann Arbor, MI, Apr. 1995, pp. 121-137 (USENIX abstract page; author CV) |
| 6 | `helmbold1996dynamic` | A dynamic disk spin-down technique for mobile computing | `10.1145/236387.236423` | Crossref: Proceedings of the 2nd annual international conference on Mobile computing and networking; vol.None no.None pp.130-142; 1996 |
| 7 | `simunic2001event` | Event-driven power management | `10.1109/43.931003` | Crossref: IEEE Transactions on Computer-Aided Design of Integrated Circuits and Systems; vol.20 no.7 pp.840-857; 2001 |
| 8 | `qiu2001stochastic` | Stochastic modeling of a power-managed system---Construction and optimization | `10.1109/43.952737` | Crossref: IEEE Transactions on Computer-Aided Design of Integrated Circuits and Systems; vol.20 no.10 pp.1200-1217; 2001 |
| 9 | `pallipadi2007cpuidle` | cpuidle: Do nothing, efficiently | — | Publisher page: Proc. Linux Symposium 2007, vol. 2, Ottawa, ON, Canada, pp. 119-126 (kernel.org OLS 2007 proceedings PDF) |
| 10 | `raghunathan2002energy` | Energy-aware wireless microsensor networks | `10.1109/79.985679` | Crossref: IEEE Signal Processing Magazine; vol.19 no.2 pp.40-50; 2002 |
| 11 | `sinha2001dynamic` | Dynamic power management in wireless sensor networks | `10.1109/54.914626` | Crossref: IEEE Design & Test of Computers; vol.18 no.2 pp.62-74; 2001 |
| 12 | `rault2014energy` | Energy efficiency in wireless sensor networks: A top-down survey | `10.1016/j.comnet.2014.03.027` | Crossref: Computer Networks; vol.67 no.None pp.104-122; 2014 |
| 13 | `safaei2021elite` | ELITE: An elaborated cross-layer RPL objective function to achieve energy efficiency in Internet-of-Things devices | `10.1109/JIOT.2020.3011968` | Crossref: IEEE Internet of Things Journal; vol.8 no.2 pp.1169-1182; 2021 |
| 14 | `michelinakis2021nbiot` | Dissecting energy consumption of NB-IoT devices empirically | `10.1109/JIOT.2020.3013949` | Crossref: IEEE Internet of Things Journal; vol.8 no.2 pp.1224-1242; 2021 |
| 15 | `eaps2022` | EAPS: Edge-assisted predictive sleep scheduling for 802.11 IoT stations | `10.1109/JSYST.2021.3063922` | Crossref: IEEE Systems Journal; vol.16 no.1 pp.591-602; 2022 |
| 16 | `carroll2010power` | An analysis of power consumption in a smartphone | — | Publisher page: USENIX ATC 2010, pp. 271-284 (USENIX conference page; author BibTeX) |
| 17 | `pathak2011finegrained` | Fine-grained power modeling for smartphones using system call tracing | `10.1145/1966445.1966460` | Crossref: Proceedings of the sixth conference on Computer systems; vol.None no.None pp.153-168; 2011 |
| 18 | `lin2017survey` | A survey on Internet of Things: Architecture, enabling technologies, security and privacy, and applications | `10.1109/JIOT.2017.2683200` | Crossref: IEEE Internet of Things Journal; vol.4 no.5 pp.1125-1142; 2017 |
| 19 | `lee2017cas` | CAS: Context-aware background application scheduling in interactive mobile systems | `10.1109/JSAC.2017.2676918` | Crossref: IEEE Journal on Selected Areas in Communications; vol.35 no.5 pp.1013-1029; 2017 |
| 20 | `ko2025rass` | Restoration-aware sleep scheduling framework in energy harvesting Internet of Things: A deep reinforcement learning approach | `10.1109/TSUSC.2024.3442918` | Crossref: IEEE Transactions on Sustainable Computing; vol.10 no.1 pp.190-198; 2025 |
| 21 | `ruiz2026wakeup` | Energy management and wakeup for IoT networks powered by energy harvesting | `10.1109/JIOT.2026.3664201` | Crossref: IEEE Internet of Things Journal; vol.13 no.9 pp.18574-18591; 2026 |
| 22 | `mohammadi2023rls2` | RLS2: An energy efficient reinforcement learning-based sleep scheduling for energy harvesting WBANs | `10.1016/j.comnet.2023.109781` | Crossref: Computer Networks; vol.229 no.None pp.109781; 2023 |
| 23 | `lim2025uatimer` | User-aware adaptive timer for low-overhead power management in mobile/IoT systems | `10.1109/LES.2025.3643620` | Crossref: IEEE Embedded Systems Letters; vol.18 no.6 pp.646-649; published print Dec. 2026, created (early access) 2025-12-12; author Geunsik Lim, Sungkyunkwan University; title matches |
| 24 | `karlin1994competitive` | Competitive randomized algorithms for nonuniform problems | `10.1007/BF01189993` | Crossref: Algorithmica; vol.11 no.6 pp.542-571; 1994 |
| 25 | `irani2003online` | Online strategies for dynamic power management in systems with multiple power-saving states | `10.1145/860176.860180` | Crossref: ACM Transactions on Embedded Computing Systems; vol.2 no.3 pp.325-346; 2003 |
| 26 | `pefkianakis2014idle` | User-driven idle energy save for 802.11x mobile devices | `10.1109/MASS.2014.50` | Crossref: 2014 IEEE 11th International Conference on Mobile Ad Hoc and Sensor Systems; vol.None no.None pp.282-290; 2014 |
| 27 | `kim2012diapause` | Personalized Diapause: Reducing radio energy consumption of smartphones by network-context aware dormancy predictions | — | Publisher page: USENIX HotPower 2012, Hollywood, CA, Oct. 2012 (USENIX conference page, paper PDF) |
| 28 | `sang2024qos` | QoS-aware power management via scheduling and governing co-optimization on mobile devices | `10.1109/TMC.2024.3438267` | Crossref: IEEE Transactions on Mobile Computing; vol.23 no.12 pp.13654-13669; 2024 |
| 29 | `saha2022tinyml` | Machine learning for microcontroller-class hardware: A review | `10.1109/JSEN.2022.3210773` | Crossref: IEEE Sensors Journal; vol.22 no.22 pp.21362-21390; 2022 |

## Corrections and additions in this pass (2026-12-17)

1. **Wrong DOI fixed.** `simunic2001event` carried `10.1109/43.875303`, which does not resolve.
   The correct DOI for IEEE TCAD vol. 20, no. 7, pp. 840-857 (Jul. 2001) is `10.1109/43.931003`.
2. **Missing DOIs added** for `benini2000survey`, `lu2001comparing`, `srivastava1996predictive`,
   `helmbold1996dynamic`, `qiu2001stochastic`, `raghunathan2002energy`, `sinha2001dynamic`,
   `rault2014energy`, `pathak2011finegrained`, `lin2017survey`, `mohammadi2023rls2`,
   `saha2022tinyml` and `irani2003online` (13 entries).
3. **Venue details completed.** `douglis1995adaptive` (proceedings pp. 121-137, Ann Arbor, MI,
   Apr. 1995; the journal version in Computing Systems 8(4), 1995 is a revised publication and is
   not the cited item), `pallipadi2007cpuidle` (vol. 2, pp. 119-126), `carroll2010power`
   (pp. 271-284), `kim2012diapause` (Hollywood, CA, Oct. 2012), `helmbold1996dynamic`
   (pp. 130-142).
4. **Nine new references added** in response to the mock review: classical DPM comparison and
   stochastic DPM (`lu2001comparing`, `qiu2001stochastic`), WSN power management
   (`raghunathan2002energy`, `sinha2001dynamic`, `rault2014energy`), mobile power measurement
   (`pathak2011finegrained`), an IoT survey (`lin2017survey`), an RL sleep-scheduling study
   (`mohammadi2023rls2`), and a microcontroller-class ML review (`saha2022tinyml`). The list grew
   from 19 to 30 entries and then to the final 28 after the two drops described above.

## Addendum (2026-12-18)

- **29th entry added and its DOI corrected.** `lim2025uatimer` is the author's preliminary letter:
  G. Lim, "User-Aware Adaptive Timer for Low-Overhead Power Management in Mobile/IoT Systems,"
  *IEEE Embedded Systems Letters*, vol. 18, no. 6, pp. 646-649, Dec. 2026 (early access
  Dec. 12, 2025). The DOI written in the 2026-12-18 morning commit was the placeholder
  `10.1109/LES.2025.1234567`; Crossref resolves the article at `10.1109/LES.2025.3643620`
  (title, author, volume 18, issue 6, pages 646-649, published 2026-12). The placeholder was
  replaced everywhere (`main.tex`, `COVER_LETTER_TEMPLATE.md`, `references.bib`).
- **Reference list re-sorted into first-citation order.** The 29 `\bibitem` entries are now in
  the order in which their keys are first cited in the text (programmatic check: the sequence of
  first `\cite` keys equals the `\bibitem` sequence). Earlier passes had placed `safaei2021elite`
  and the letter out of order.
- `references.bib` was regenerated in the same order with the new entry.

## Notes

- Programmatic citation audit: every `\bibitem` is cited at least once and every `\cite` key has an
  entry, so no orphan or missing reference remains. The list is ordered by first citation.
- Author lists were compared with the Crossref record for the 13 entries whose DOI was added or
  corrected, and every remaining DOI entry matched its record field by field.
- No bibliographic fact was invented: for the four USENIX and Linux Symposium items, only data
  printed on the publisher's page were used (no page numbers were guessed).
