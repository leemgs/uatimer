# UATimer reference implementation - build file.
# SPDX-License-Identifier: Apache-2.0

CC      ?= cc
CFLAGS  ?= -std=c11 -O2 -Wall -Wextra -Iinclude
LDLIBS  ?= -lm

# Enable the Linux epoll/timerfd backend when building on Linux.
UNAME_S := $(shell uname -s)
ifeq ($(UNAME_S),Linux)
CFLAGS  += -DUA_HAVE_LINUX
endif

CORE    := src/uatimer.c src/lr_baseline.c
BUILD   := build

.PHONY: all test replay clean demo ablate simulate layout realtime hw-test os-testbed verify-os-testbed waveform rtl
all: $(BUILD)/uatimer_replay $(BUILD)/uatimer_test $(BUILD)/uatimer_ablate $(BUILD)/uatimer_simulate $(BUILD)/uatimer_realtime

$(BUILD):
	mkdir -p $(BUILD)

$(BUILD)/uatimer_replay: $(CORE) src/replay.c src/platform_linux.c | $(BUILD)
	$(CC) $(CFLAGS) $^ -o $@ $(LDLIBS)

$(BUILD)/uatimer_test: $(CORE) src/test_uatimer.c src/platform_linux.c | $(BUILD)
	$(CC) $(CFLAGS) $^ -o $@ $(LDLIBS)

$(BUILD)/uatimer_ablate: $(CORE) src/ablate.c | $(BUILD)
	$(CC) $(CFLAGS) $^ -o $@ $(LDLIBS)

# Energy/delay simulator used for the paper's modeled results.
$(BUILD)/uatimer_simulate: $(CORE) src/simulate.c | $(BUILD)
	$(CC) $(CFLAGS) $^ -o $@ $(LDLIBS)

# Real-time Linux OS testbed runner (timerfd/epoll, getrusage; no energy model).
$(BUILD)/uatimer_realtime: $(CORE) src/realtime.c | $(BUILD)
	$(CC) $(CFLAGS) $^ -o $@ $(LDLIBS)

test: $(BUILD)/uatimer_test $(BUILD)/uatimer_replay $(BUILD)/uatimer_ablate $(BUILD)/uatimer_simulate
	./$(BUILD)/uatimer_test
	python3 -m unittest discover -s tests -v

# Regenerate the example traces and replay them.
demo: $(BUILD)/uatimer_replay
	python3 tools/gen_trace.py
	@for w in web video sensing arvr; do \
	  echo "== $$w =="; \
	  ./$(BUILD)/uatimer_replay traces/$$w.trace config/mobile.cfg; \
	done

# Policy-level ablation replay (no energy model); see paper/ABLATION_PROTOCOL.md
ablate: $(BUILD)/uatimer_ablate
	python3 tools/gen_trace.py
	python3 tools/run_ablation.py replay

# Modeled trace-driven campaign behind the paper's tables (synthetic traces +
# modeled power profiles). Writes results/sim_*.csv and results/table_*.tex.
simulate: $(BUILD)/uatimer_simulate
	python3 tools/verify_profiles.py
	python3 tools/build_sim_configs.py
	python3 tools/gen_trace.py --campaign --runs 20 --seed 2026
	python3 tools/sim_campaign.py --runs 20
	python3 tools/verify_tail_delay.py
	python3 tools/amort_jitter_sweep.py
	python3 tools/verify_amort_jitter.py
	python3 tools/battery_projection.py

# Layout gate: page ceiling, print area and (two-column builds) column gutter of the built PDF.
# The Elsevier elsarticle manuscript is a full-width single column preprint; MICPRO states no
# page limit, so the page ceiling is a sanity bound for the full-length single-column preprint.
PAPER_MAX_PAGES ?= 60
layout:
	python3 tools/check_pdf_layout.py paper/main.pdf --single-column --max-pages $(PAPER_MAX_PAGES)

# Real-time wall-clock replay of one trace through every policy (OS testbed).
realtime: $(BUILD)/uatimer_realtime
	./$(BUILD)/uatimer_realtime traces/campaign/sensing_r01.trace config/sim_sensing.cfg \
	  --time-scale 0.05 --policy all \
	  --out results/rt_sensing_events.csv --summary results/rt_sensing_summary.csv

# Regenerate the measured Linux OS testbed CSV (3 workloads x 3 traces x 6 policies).
os-testbed: $(BUILD)/uatimer_realtime $(BUILD)/uatimer_simulate
	python3 tools/hw_bench/run_linux_os_testbed.py --traces-per-workload 3 \
	  --out results/linux_os_testbed.csv --raw-dir results/linux_os_testbed_raw

verify-os-testbed:
	python3 tools/hw_bench/verify_os_testbed.py results/linux_os_testbed.csv

# Journal of Systems Architecture revision extras (all $0, deterministic):
#   robustness      break-even misspecification, tau_tr and modeled tail-energy sweeps
#   adversarial     7 adversarial trace families x 20 seeds
#   core-analysis   code size and loop-free instruction-bound check across -O levels
robustness:
	python3 tools/robustness_sweep.py
	python3 tools/verify_robustness.py

adversarial:
	python3 tools/adversarial_sweep.py
	python3 tools/verify_adversarial.py

core-analysis:
	python3 tools/core_analysis.py
	python3 tools/verify_core_analysis.py

jsa-extras: robustness adversarial core-analysis

# r3 additions (all deterministic, $0): theory checks (SymPy), sanitizer fuzzing of
# the C core, public-trace derivation/evaluation and the memory-regret Pareto study.
theory:
	python3 tools/theory_verify.py

fuzz:
	python3 tools/run_core_fuzz.py 5000000 2000000

public-traces:
	python3 tools/extract_public_traces.py --raw-dir "$(RAW_DIR)"
	python3 tools/public_trace_eval.py

memory:
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -Iinclude src/uatimer.c src/memory_regret.c -o $(BUILD)/uatimer_memory -lm
	python3 tools/memory_pareto.py
	python3 tools/make_memory_table.py

# r4 additions (all $0, deterministic):
#   waveform  measured-current waveform replay of every policy over the archived
#             10 ms ESP32 PPK2 samples (needs the raw npz; see tools/waveform_replay.py)
#   rtl       fixed-point RTL core: iverilog equivalence vs the C twin, fixed-vs-double
#             comparison on all traces, yosys logic synthesis cell counts
$(BUILD)/waveform_decisions: $(CORE) tools/waveform_decisions.c | $(BUILD)
	$(CC) $(CFLAGS) $^ -o $@ $(LDLIBS)

waveform: $(BUILD)/uatimer_simulate $(BUILD)/waveform_decisions
	python3 tools/waveform_replay.py

rtl:
	python3 tools/rtl_verify.py

# r6 additions (all deterministic, $0): pipelined 48 MHz RTL + P&R, post-synthesis
# gate-level simulation, Z3 SMT proofs, exhaustive fixed-point scan, bootstrap
# intervals and figure generation.
pipe:
	python3 tools/rtl_verify_pipe.py
	python3 tools/pnr_verify_pipe.py

formal:
	python3 tools/z3_core_proof.py
	python3 tools/fx_error_scan.py

gatelevel:
	python3 tools/gatelevel_verify.py

bootstrap:
	python3 tools/bootstrap_stats.py

figs:
	python3 tools/make_figs.py

# Hardware/OS experiment harness gate:
#  (1) real-time C runner smoke replay on a short wall-clock slice,
#  (2) unittest suite for tools/hw_bench (extract_scalars, calibrate_and_verify,
#      realtime runner, run_linux_os_baseline.sh, run_android_adb.sh),
#  (3) verifier for the committed Linux OS testbed measurements,
#  (4) verifier for the amortized-floor jitter-robustness sweep re-run,
#  (5) existing C unit tests and the PDF layout gate (print area; single-column elsarticle).
hw-test: $(BUILD)/uatimer_test $(BUILD)/uatimer_realtime $(BUILD)/uatimer_simulate
	./$(BUILD)/uatimer_realtime traces/campaign/sensing_r01.trace config/sim_sensing.cfg \
	  --time-scale 0.01 --max-events 6 --policy all \
	  --out $(BUILD)/hw_smoke_events.csv --summary $(BUILD)/hw_smoke_summary.csv --quiet
	python3 -m unittest discover -s tools/hw_bench/tests -v
	python3 tools/hw_bench/verify_os_testbed.py results/linux_os_testbed.csv
	python3 tools/verify_amort_jitter.py
	./$(BUILD)/uatimer_test
	python3 tools/check_pdf_layout.py paper/main.pdf --single-column --max-pages $(PAPER_MAX_PAGES)

clean:
	rm -rf $(BUILD)
