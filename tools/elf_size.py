#!/usr/bin/env python3
"""Report the bytes a compiled object or executable occupies, by section.

`size` and `readelf` are not installed in every build environment (the one this
repository was validated in has neither), so this small parser reads the ELF
header and the section-header table directly. It reports, for each ELF file
given on the command line, the total size of the allocated sections and the
breakdown a firmware engineer cares about: code (.text), read-only data
(.rodata), initialised data (.data) and zero-initialised data (.bss).

Usage
    python3 tools/elf_size.py FILE [FILE ...]        # CSV on stdout
    python3 tools/elf_size.py --provenance FILE      # one human-readable line

SPDX-License-Identifier: Apache-2.0
"""
import csv
import struct
import sys

# Section types we count as "allocated in the image".
CODE = (".text",)
RODATA = (".rodata", ".rodata.str1.1", ".rodata.cst8", ".rodata.cst16")
DATA = (".data", ".data.rel.ro", ".sdata", ".got")
BSS = (".bss", ".sbss", ".COMMON")


def sections(path):
    with open(path, "rb") as f:
        data = f.read()
    if data[:4] != b"\x7fELF":
        raise SystemExit(f"{path}: not an ELF file")
    ei_class, ei_data = data[4], data[5]
    end = "<" if ei_data == 1 else ">"
    if ei_class == 2:                       # ELF64
        e_shoff, = struct.unpack_from(end + "Q", data, 0x28)
        e_shentsize, e_shnum, e_shstrndx = struct.unpack_from(end + "HHH", data, 0x3A)
        fmt = end + "IIQQQQIIQQ"
    else:                                   # ELF32
        e_shoff, = struct.unpack_from(end + "I", data, 0x20)
        e_shentsize, e_shnum, e_shstrndx = struct.unpack_from(end + "HHH", data, 0x2E)
        fmt = end + "IIIIIIIIII"

    def sh(i):
        off = e_shoff + i * e_shentsize
        name, typ, flags, addr, offset, size = struct.unpack_from(fmt, data, off)[:6]
        return {"name_off": name, "type": typ, "flags": flags, "addr": addr,
                "offset": offset, "size": size}

    strtab_off = sh(e_shstrndx)["offset"]

    def name_at(off):
        start = strtab_off + off
        stop = data.index(b"\0", start)
        return data[start:stop].decode("ascii", "replace")

    out = []
    for i in range(e_shnum):
        s = sh(i)
        s["name"] = name_at(s["name_off"])
        out.append(s)
    return out


def measure(path):
    secs = sections(path)
    total = {"text": 0, "rodata": 0, "data": 0, "bss": 0}
    for s in secs:
        if not (s["flags"] & 0x2):          # SHF_ALLOC only
            continue
        n = s["name"]
        if any(n == k or n.startswith(k + ".") for k in CODE):
            total["text"] += s["size"]
        elif any(n == k or n.startswith(k + ".") for k in RODATA):
            total["rodata"] += s["size"]
        elif any(n == k or n.startswith(k + ".") for k in DATA):
            total["data"] += s["size"]
        elif any(n == k or n.startswith(k + ".") for k in BSS):
            total["bss"] += s["size"]
    total["flash"] = total["text"] + total["rodata"] + total["data"]
    total["ram"] = total["data"] + total["bss"]
    return total, secs


def main(argv):
    if len(argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    if argv[1] == "--provenance":
        files = argv[2:]
        for path in files:
            t, _ = measure(path)
            print(f"{path}: .text {t['text']} B, .rodata {t['rodata']} B, "
                  f".data {t['data']} B, .bss {t['bss']} B "
                  f"(flash {t['flash']} B, ram {t['ram']} B)")
        return 0
    w = csv.writer(sys.stdout)
    w.writerow(["file", "text_B", "rodata_B", "data_B", "bss_B", "flash_B", "ram_B"])
    for path in argv[1:]:
        t, _ = measure(path)
        w.writerow([path, t["text"], t["rodata"], t["data"], t["bss"], t["flash"], t["ram"]])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
