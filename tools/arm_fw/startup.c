/*
 * startup.c - Cortex-M4 vector table, reset path, semihosting output and a
 * stack high-water-mark painter for the QEMU MPS2-AN386 bare-metal harness.
 *
 * The runtime is freestanding (-nostdlib): no newlib, only libgcc for the
 * soft-float double helpers.  A handful of mem* routines are provided because
 * the compiler is allowed to emit calls to them for struct copies.
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t _estack;
extern int main(void);

/* ---- minimal freestanding memory helpers -------------------------------- */
void *memset(void *d, int c, unsigned long n)
{
    unsigned char *p = (unsigned char *)d;
    while (n--) *p++ = (unsigned char)c;
    return d;
}
void *memcpy(void *d, const void *s, unsigned long n)
{
    unsigned char *p = (unsigned char *)d;
    const unsigned char *q = (const unsigned char *)s;
    while (n--) *p++ = *q++;
    return d;
}
void *memmove(void *d, const void *s, unsigned long n)
{
    unsigned char *p = (unsigned char *)d;
    const unsigned char *q = (const unsigned char *)s;
    if (p < q) { while (n--) *p++ = *q++; }
    else { p += n; q += n; while (n--) *--p = *--q; }
    return d;
}
int memcmp(const void *a, const void *b, unsigned long n)
{
    const unsigned char *p = (const unsigned char *)a, *q = (const unsigned char *)b;
    while (n--) { if (*p != *q) return (int)*p - (int)*q; p++; q++; }
    return 0;
}

/* ---- ARM semihosting (QEMU -semihosting-config enable=on,target=native) -- */
void sh_write0(const char *s)
{
    register uint32_t r0 __asm__("r0") = 0x04;   /* SYS_WRITE0 */
    register const char *r1 __asm__("r1") = s;
    __asm__ volatile("bkpt 0xAB" : "+r"(r0) : "r"(r1) : "memory");
}

static void sh_exit(void)
{
    register uint32_t r0 __asm__("r0") = 0x18;   /* SYS_EXIT */
    register uint32_t r1 __asm__("r1") = 0x20026; /* ADP_Stopped_ApplicationExit */
    __asm__ volatile("bkpt 0xAB" : "+r"(r0) : "r"(r1) : "memory");
    for (;;) {}
}

/* ---- stack high-water-mark painting -------------------------------------- */
#define STACK_PAINT_BYTES 8192u
#define STACK_PATTERN     0xA5A5A5A5u

static uint32_t *g_paint_base;
static uint32_t *g_paint_top;     /* stack pointer at the moment of painting */

static void u32_to_dec(uint32_t v, char *out)
{
    char tmp[12];
    int n = 0;
    if (v == 0) { out[0] = '0'; out[1] = 0; return; }
    while (v) { tmp[n++] = (char)('0' + (v % 10)); v /= 10; }
    for (int i = 0; i < n; i++) out[i] = tmp[n - 1 - i];
    out[n] = 0;
}

int Reset_Handler(void)
{
    uint32_t sp;
    __asm__ volatile("mov %0, sp" : "=r"(sp));
    uintptr_t top = (uintptr_t)sp & ~(uintptr_t)7u;
    uintptr_t base = top - STACK_PAINT_BYTES;
    g_paint_base = (uint32_t *)base;
    g_paint_top = (uint32_t *)top;
    for (uint32_t *p = g_paint_base; p < g_paint_top; p++) *p = STACK_PATTERN;

    int rc = main();

    /* scan from the low end: untouched words keep the pattern, the first
     * changed word marks the deepest stack address reached. */
    uint32_t *p = g_paint_base;
    while (p < g_paint_top && *p == STACK_PATTERN) p++;
    uint32_t used = (uint32_t)((uintptr_t)g_paint_top - (uintptr_t)p);
    uint32_t painted = (uint32_t)((uintptr_t)g_paint_top - (uintptr_t)g_paint_base);
    char line[96];
    const char *pre = "\r\nSTACK_WATERMARK bytes_used=";
    int k = 0;
    while (pre[k]) { line[k] = pre[k]; k++; }
    char num[12];
    u32_to_dec(used, num);
    for (int i = 0; num[i]; i++) line[k++] = num[i];
    const char *mid = " painted=";
    for (int i = 0; mid[i]; i++) line[k++] = mid[i];
    u32_to_dec(painted, num);
    for (int i = 0; num[i]; i++) line[k++] = num[i];
    line[k++] = '\r'; line[k++] = '\n'; line[k] = 0;
    sh_write0(line);
    (void)rc;
    sh_exit();
    return 0;
}

static void Default_Handler(void) { for (;;) {} }

__attribute__((section(".vectors"), used))
const void *vectors[] = {
    (const void *)&_estack,
    (const void *)Reset_Handler,
    (const void *)Default_Handler,   /* NMI */
    (const void *)Default_Handler,   /* HardFault */
    (const void *)Default_Handler,   /* MemManage */
    (const void *)Default_Handler,   /* BusFault */
    (const void *)Default_Handler,   /* UsageFault */
    0, 0, 0, 0,
    (const void *)Default_Handler,   /* SVCall */
    (const void *)Default_Handler,   /* DebugMon */
    0,
    (const void *)Default_Handler,   /* PendSV */
    (const void *)Default_Handler,   /* SysTick */
};
