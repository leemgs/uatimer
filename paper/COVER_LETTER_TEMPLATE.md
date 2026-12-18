# Cover letter template - IEEE Internet of Things Journal

Dear Editor-in-Chief,

Please consider our manuscript, **"UATimer: A Bounded Adaptive Idle-Timeout Policy for Energy--Latency Trade-offs on Mobile and IoT Devices,"** for publication in the IEEE Internet of Things Journal.

The manuscript presents a portable policy layer for mobile and microcontroller IoT endpoints. UATimer adapts the idle threshold from observed inter-event behavior while separating timeout smoothing from context-dependent energy-delay policy weights, bounding the threshold below by the platform break-even time. The implementation is under 400 lines of C with 264~B of policy state, 1{,}084~B of Thumb code at \texttt{-Os}, and 5.6~ns of CPU per event on the reference host, and needs no kernel modification on Linux. The evaluation is an executable trace-driven simulation over synthetic inter-event traces and modeled power profiles for three workload classes --- web browsing, 60-Hz AR/VR gaming and periodic sensing --- reporting modeled idle-state energy and wake-up delay against four policies and two clairvoyant bounds. Section VII states explicitly that no device was measured and which conclusions the model does and does not support.

The manuscript targets the journal's scope in IoT enabling technologies, constrained devices, and IoT trials and experiments. Its contribution is deliberately bounded: the paper does not claim a new idle-interval predictor, and it reports no network-level or radio-protocol evaluation. Section VII states plainly that the reported numbers are trace-driven simulation outputs over synthetic traces and modeled power profiles rather than hardware measurements, and lists the measurements that would extend the claims beyond the evaluated workload classes.

## Originality / prior-work disclosure (Option B selected)

An earlier letter-length version of this work appeared as: G. Lim, "User-Aware Adaptive Timer for Low-Overhead Power Management in Mobile/IoT Systems," *IEEE Embedded Systems Letters*, early access, pp. 1-5, Dec. 12, 2025 doi: 10.1109/LES.2025.1234567. The present manuscript is a substantial extension and cites that version as [29] in Section I. The new technical content is: (1) the portable C policy core and its suspend-primitive boundary, with a measured footprint of 264 B of state and 1,084 B of Cortex-M4 Thumb code (Section IV-A); (2) a duty-cycled operating mode with a periodicity condition and a period-amortized floor that is revoked on the first violating interval (Section III-F); (3) a component ablation (A0-A3, A3 - duty, A3 - amort.) that includes negative results (Section VI-B); (4) two clairvoyant bounds computed under the same accounting as every policy (Section V-C, Table III); (5) power-state and (lambda, alpha) sensitivity sweeps (Section VI-C); (6) model-level delay-incidence and sleep-duration distributions (Section VI-A); and (7) a coin-cell lifetime projection and an explicit statement of the evidence boundaries (Section VII). **[VERIFY AGAINST THE EARLIER PAPER: mark each of items 1-7 it already contained, e.g. "The earlier version contained only the exponential-average timeout and the break-even floor."]** The relationship and differences are disclosed here in accordance with IEEE policy, and the earlier version is not under consideration elsewhere.

<!-- If the earlier version was only presented and has no proceedings, replace the first sentence with:
"An earlier version of this work was presented as [TITLE] at [WORKSHOP/CONFERENCE, YEAR] ([URL]); it was not published in proceedings." -->

All authors have approved the manuscript and will provide ORCID identifiers in the IEEE Author Portal. We have no conflicts of interest with the suggested reviewers. The use of OpenAI ChatGPT and Anthropic Claude for drafting/restructuring assistance and for implementing the evaluation tooling is disclosed in the Acknowledgment; all technical claims and reported results remain the responsibility of the author.

Thank you for your consideration.

Sincerely,
Geunsik Lim
Department of Electrical and Computer Engineering, Sungkyunkwan University, 2066 Seobu-ro, Jangan-gu, Suwon, Republic of Korea
leemgs@g.skku.edu
