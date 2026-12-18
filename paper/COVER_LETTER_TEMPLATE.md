# Cover letter template - IEEE Internet of Things Journal

Dear Editor-in-Chief,

Please consider our manuscript, **"UATimer: A Bounded Adaptive Idle-Timeout Policy for Energy--Latency Trade-offs on Mobile and IoT Devices,"** for publication in the IEEE Internet of Things Journal.

The manuscript presents a portable policy layer for mobile and microcontroller IoT endpoints. UATimer adapts the idle threshold from observed inter-event behavior while separating timeout smoothing from context-dependent energy-delay policy weights, bounding the threshold below by the platform break-even time. The implementation is under 400 lines of C with 264~B of policy state, 1{,}084~B of Thumb code at \texttt{-Os}, and 5.6~ns of CPU per event on the reference host, and needs no kernel modification on Linux. The evaluation is an executable trace-driven simulation over synthetic inter-event traces and modeled power profiles for three workload classes --- web browsing, 60-Hz AR/VR gaming and periodic sensing --- reporting modeled idle-state energy and wake-up delay against four policies and two clairvoyant bounds. Section VII states explicitly that no device was measured and which conclusions the model does and does not support.

The manuscript targets the journal's scope in IoT enabling technologies, constrained devices, and IoT trials and experiments. Its contribution is deliberately bounded: the paper does not claim a new idle-interval predictor, and it reports no network-level or radio-protocol evaluation. Section VII states plainly that the reported numbers are trace-driven simulation outputs over synthetic traces and modeled power profiles rather than hardware measurements, and lists the measurements that would extend the claims beyond the evaluated workload classes.

## Originality / prior-work disclosure - SELECT AND EDIT ONE BEFORE SUBMISSION

### Option A - no prior refereed publication
This manuscript is original work and is not under consideration by another journal or conference. No substantially similar refereed version has been published previously.

### Option B - expanded version of a prior paper
An earlier version of this work appeared as: **[INSERT FULL CITATION AND DOI]**. The present manuscript substantially extends that work by **[LIST CONCRETE NEW TECHNICAL CONTENT, NEW EXPERIMENTS, NEW ANALYSIS, AND NEW RESULTS]**. The prior paper is cited in the manuscript, and the relationship and differences are explicitly disclosed here in accordance with IEEE policy.

All authors have approved the manuscript and will provide ORCID identifiers in the IEEE Author Portal. We have no conflicts of interest with the suggested reviewers. The use of OpenAI ChatGPT and Anthropic Claude for drafting/restructuring assistance and for implementing the evaluation tooling is disclosed in the Acknowledgment; all technical claims and reported results remain the responsibility of the author.

Thank you for your consideration.

Sincerely,
Geunsik Lim
[Corresponding-author affiliation]
[Email]
