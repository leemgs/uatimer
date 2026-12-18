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

.PHONY: all test replay clean demo ablate simulate layout
all: $(BUILD)/uatimer_replay $(BUILD)/uatimer_test $(BUILD)/uatimer_ablate $(BUILD)/uatimer_simulate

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

test: $(BUILD)/uatimer_test
	./$(BUILD)/uatimer_test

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

# Layout gate: page limit, print area and column gutter of the built PDF.
layout:
	python3 tools/check_pdf_layout.py paper/main.pdf

clean:
	rm -rf $(BUILD)
