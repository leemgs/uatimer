# Cover letter — Journal of Systems Architecture (Elsevier)

Dear Editor-in-Chief,

Please consider our manuscript **"UATimer: A break-even-bounded adaptive idle-timeout policy with a deterministic 264-byte C core for embedded and mobile systems"** (Geunsik Lim, Sungkyunkwan University, `leemgs@g.skku.edu`) for publication in the *Journal of Systems Architecture: Embedded Software Design* as an original research paper (regular paper, subscription route).

## Why the journal's scope

The manuscript is a system-software contribution to embedded and mobile operating systems: an idle-timeout control policy and a portable C core that decides when an idle component may enter a low-power state, together with its integration contract for a Linux user-space timer layer (`epoll`/`timerfd`) and an RTOS tickless-idle path (Zephyr/FreeRTOS mapping). It is not an IoT-network or radio-protocol paper: it addresses the device-side policy layer, its deterministic $O(1)$ implementation (264 B of state, no allocation, no clock or random source, loop-free control flow), and its compilation footprint verified across optimization levels on x86-64 and Cortex-M4. We believe this is the exact subject matter of this journal.

## What changed after the prior desk decision

An earlier version was submitted to the IEEE Internet of Things Journal (desk reject, IoT-81582-2026, Associate Editor Dr. Mohamed Abdalzaher). The decision identified three issues. This manuscript is a substantial revision that addresses each of them openly, and `docs/iotj_rejection_analysis_and_jsa_revision_20270102.md` in the repository maps every sentence of that decision to the corresponding change.

1. **Scope (device-level power management).** We accept the editor's characterization and reposition the paper accordingly: the title, abstract, introduction and related work now frame the work as embedded system software / OS idle-timeout control for embedded and mobile systems. IoT-network framing that the evaluation does not support has been removed.
2. **Modeled vs. measured evidence.** No device power was measured and we do not imply otherwise. The manuscript now states in the abstract, introduction, evaluation and threats to validity that all energy and delay numbers are simulator outputs over synthetic traces and modeled power profiles. Rather than fabricating hardware data, the revision adds zero-cost, deterministic modeled sweeps that a reviewer can re-run: break-even parameter misspecification (0.25-4x), wake-latency and modeled per-transition tail-energy sensitivity, a seven-family adversarial trace suite (140 traces), and a compiler-flag/control-flow verification of the C core. In addition, a concrete **physical measurement and radio evaluation protocol** (Section 7.4) specifies the hardware rigs, scalar extraction, radio/RRC-tail measurements and acceptance criteria that would replace the four modeled platform parameters; it is explicitly labelled as not yet executed.
3. **Application-level / system-software contribution.** The revision adds an explicit OS/RTOS integration contract (Table 2), the callback mapping to Linux and RTOS idle paths with a minimal integration snippet (Table 3), the static loop-free instruction bound and code-size verification across compiler flags (Table 10), and an honest analysis of the failure modes found by the adversarial traces (constant-interval/regime-shift streams and $T_{max}$ misconfiguration).

## Originality and prior publication

A preliminary letter-length version of this work appeared as: G. Lim, "User-Aware Adaptive Timer for Low-Overhead Power Management in Mobile/IoT Systems," *IEEE Embedded Systems Letters*, vol. 18, no. 6, pp. 646-649, Dec. 2026 (early access Dec. 12, 2025), doi: 10.1109/LES.2025.3643620; the manuscript cites it and states the delta to it inside the paper itself (Table 1 in Section 1). This manuscript is a substantial extension; the additions over the letter are: (1) the bounded-threshold formulation with the break-even floor and the monotonicity proposition; (2) the duty-cycled mode with its periodicity condition and the period-amortized floor revoked on the first violating interval; (3) the component ablation, including negative results and the browsing ablation; (4) two clairvoyant bounds under the same accounting as every policy; (5) power-state sweeps including suspend power P_s, an analytic (P_i - P_s) sensitivity expression, a hyperparameter sweep and a 0-30% jitter sweep; (6) model-level delay-incidence and sleep-duration distributions; (7) measured policy footprint, a Linux wall-clock timer testbed and a second-compiler static code-size/loop-free verification over 12 builds; (8) the break-even misspecification, wake-latency/tail-energy and adversarial-trace sweeps; (9) fair baselines under the same accounting: a re-armed linear-regression predictor, LR with the break-even floor and adaptive spin-down; (10) the OS/RTOS integration contract and mapping; (11) the physical measurement and radio evaluation protocol with an explicit statement of the evidence boundaries. No text, figure or table of the letter is reused. The earlier letter is not under consideration elsewhere, and this manuscript is not under consideration at any other journal.

## Declarations

The author declares no competing interests and no specific funding. All code, synthetic traces, campaign drivers, verifiers and result CSVs are available at https://github.com/leemgs/uatimer (Apache-2.0); every modeled result is regenerated by the released scripts. The use of OpenAI ChatGPT and Anthropic Claude for drafting/editing and for writing parts of the evaluation tooling is disclosed in the manuscript's generative-AI declaration; all technical claims and reported results remain the author's responsibility. The author can provide suggested reviewers in the Editorial Manager portal.

Thank you for your consideration.

Sincerely,
Geunsik Lim
Department of Electrical and Computer Engineering, Sungkyunkwan University, 2066 Seobu-ro, Jangan-gu, Suwon 16419, Republic of Korea
leemgs@g.skku.edu — ORCID 0000-0003-1845-7132
