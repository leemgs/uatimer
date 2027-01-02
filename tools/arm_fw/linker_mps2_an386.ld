/*
 * linker_mps2_an386.ld - bare-metal image for the QEMU MPS2-AN386 board
 * (Cortex-M4).  Everything (vector table, code, data, bss, stack) is placed in
 * the 4 MiB ZBT SSRAM1 at 0x00000000 so the image runs without a bootloader.
 *
 * SPDX-License-Identifier: Apache-2.0
 */
ENTRY(Reset_Handler)

MEMORY
{
    SSRAM (rwx) : ORIGIN = 0x00000000, LENGTH = 0x00400000
}

_estack = ORIGIN(SSRAM) + LENGTH(SSRAM);
_stack_size = 0x00004000;            /* 16 KiB reserved at the top */

SECTIONS
{
    .vectors :
    {
        KEEP(*(.vectors))
    } > SSRAM

    .text :
    {
        *(.text*)
        *(.rodata*)
    } > SSRAM

    .data :
    {
        *(.data*)
    } > SSRAM

    .bss (NOLOAD) :
    {
        *(.bss*)
        *(COMMON)
    } > SSRAM

    _end = .;
}
