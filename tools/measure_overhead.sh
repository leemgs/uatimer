#!/bin/sh
# measure_overhead.sh - reproduce the policy-overhead numbers of the manuscript.
#
# Produces
#   results/overhead.csv        sizeof() of the policy state and the per-event
#                               cost measured on the build host, plus the size of
#                               the compiled policy core (host x86-64 object and
#                               Cortex-M4 objects, which is what a firmware
#                               engineer budgets in flash).
#   results/overhead_env.txt    the environment the numbers came from: compiler
#                               version, target, CPU, kernel, date, commands.
#
# No device and no power meter is involved. `size` and `readelf` are not
# available in every environment, so tools/elf_size.py reads the ELF headers.
#
# Usage
#   tools/measure_overhead.sh [CC]
#     CC defaults to "python3 -m ziglang cc" when no system cc exists.
#
# SPDX-License-Identifier: Apache-2.0
set -eu

ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT"
OUT=results/overhead.csv
ENV=results/overhead_env.txt
mkdir -p results build

if [ $# -ge 1 ]; then
    CC="$1"
elif command -v cc >/dev/null 2>&1; then
    CC=cc
else
    CC="python3 -m ziglang cc"
fi

CFLAGS="-std=c11 -O2 -Wall -Wextra -Iinclude"

{
    echo "# Policy overhead measurement"
    echo "date: $(date -u '+%Y-%m-%dT%H:%M:%SZ') (UTC)"
    echo "host: $(uname -srm)"
    echo "compiler: $CC"
    $CC --version 2>&1 | head -2
    echo "cpu: $(awk -F': ' '/model name/{print $2; exit}' /proc/cpuinfo 2>/dev/null || echo unknown)"
    echo "nproc: $(nproc 2>/dev/null || echo unknown)"
    echo "commands:"
    echo "  $CC $CFLAGS src/uatimer.c src/lr_baseline.c tools/overhead.c -o build/uatimer_overhead -lm"
    echo "  ./build/uatimer_overhead 9 2000000"
    echo "  $CC $CFLAGS -c src/uatimer.c -o build/uatimer_host.o"
    echo "  $CC $CFLAGS -c src/lr_baseline.c -o build/lr_baseline_host.o"
    echo "  $CC --target=thumb-freestanding-eabi -mcpu=cortex_m4 $CFLAGS -ffreestanding -c src/uatimer.c -o build/uatimer_m4_O2.o"
    echo "  $CC --target=thumb-freestanding-eabi -mcpu=cortex_m4 -std=c11 -Os -Iinclude -ffreestanding -c src/uatimer.c -o build/uatimer_m4_Os.o"
    echo "  python3 tools/elf_size.py --provenance build/*.o"
} > "$ENV"

echo "== state size and per-event cost" >&2
$CC $CFLAGS src/uatimer.c src/lr_baseline.c tools/overhead.c -o build/uatimer_overhead -lm
./build/uatimer_overhead 9 2000000 > build/overhead_raw.csv

echo "== object sizes (host x86-64, Cortex-M4 thumb)" >&2
$CC $CFLAGS -c src/uatimer.c -o build/uatimer_host.o
$CC $CFLAGS -c src/lr_baseline.c -o build/lr_baseline_host.o
$CC --target=thumb-freestanding-eabi -mcpu=cortex_m4 $CFLAGS -ffreestanding \
    -c src/uatimer.c -o build/uatimer_m4_O2.o
$CC --target=thumb-freestanding-eabi -mcpu=cortex_m4 -std=c11 -Os -Iinclude -ffreestanding \
    -c src/uatimer.c -o build/uatimer_m4_Os.o
# The LR baseline needs <string.h> (memset), which a freestanding target does not
# provide, so its object size is reported for the host only.

{
    echo "name,value,unit"
    # everything the host program measured, minus its header row and any
    # one-off sink line
    tail -n +2 build/overhead_raw.csv | grep -v '^sink,' | grep -v '^sizeof_double,' \
        | grep -v '^sizeof_ua_ms_t,'
    echo "sizeof_double,8,B"
    echo "sizeof_ua_ms_t,8,B"
    # object sizes
    python3 tools/elf_size.py build/uatimer_host.o build/lr_baseline_host.o \
        build/uatimer_m4_O2.o build/uatimer_m4_Os.o \
        | tail -n +2 | while IFS=, read -r file text rodata data bss flash ram; do
            base=$(basename "$file" .o)
            echo "text_${base},${text},B"
            echo "rodata_${base},${rodata},B"
            echo "data_${base},${data},B"
            echo "bss_${base},${bss},B"
            echo "flash_${base},${flash},B"
        done
} > "$OUT"

# keep the provenance file inside the recorded measurements, and append the
# object-size table in human-readable form
python3 tools/elf_size.py --provenance build/uatimer_host.o build/lr_baseline_host.o \
    build/uatimer_m4_O2.o build/uatimer_m4_Os.o >> "$ENV"
cp "$ENV" build/overhead_env.txt

echo "wrote $OUT and $ENV" >&2
cat "$OUT" >&2
