#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "payload_math.h"
#include "t8030_payloads.h"

static void test_layout(void)
{
    uint32_t buf[16] = { 0 };

    /* off = start - addr = 24 -> group 2, no remainder -> slot 2. */
    se2020_set32(buf, 0x2000, 0x2000 - 24, 0x11223344);
    assert(buf[2] == 0x11223344);

    /* off = 28 -> group 2, remainder 4 -> one step into the next group. */
    se2020_set32(buf, 0x2000, 0x2000 - 28, 0xa5a5a5a5);
    assert(buf[7] == 0xa5a5a5a5);

    memset(buf, 0, sizeof(buf));
    se2020_set64(buf, 0x2000, 0x2000 - 24, 0x8877665544332211ULL);
    assert(buf[2] == 0x44332211u);
    assert(buf[3] == 0x88776655u);

    memset(buf, 0, sizeof(buf));
    {
        uint32_t words[2] = { 0x11111111u, 0x22222222u };
        se2020_setmany(buf, 0x2000, 0x2000 - 24, words, sizeof(words));
        assert(buf[2] == words[0]);
        assert(buf[3] == words[1]);
    }
}

static void check_words(const char *name, uint64_t start, uint64_t addr,
                        size_t bytes, size_t capacity_words)
{
    size_t i;

    for (i = 0; i < bytes; i += 4) {
        uint32_t slot = se2020_slot(start, addr + i);

        if (slot >= capacity_words) {
            fprintf(stderr, "%s: slot %u out of %zu words at +%zu\n",
                    name, slot, capacity_words, i);
            assert(0);
        }
    }
}

/* Check that every write t8030_exploit_run() makes fits its fixed array.
 * The buffer sizes here must match t8030_exploit.c. */
static void test_exploit_buffer_bounds(void)
{
    const uint64_t shc_start = 0x19c018808;
    const uint64_t shc_addr = 0x19c018000;
    const uint64_t panic_start = 0x19c02950c;
    const uint64_t bss_start = 0x19c014fbc;
    size_t aligned = (sizeof(handler_t8030) + 15) & ~(size_t)15;
    const uint64_t bss_addrs[] = {
        0x19c010a54, 0x19c010a60, 0x19c010a64, 0x19c010a68,
        0x19c010208, 0x19c010208 + 0x10, 0x19c010208 + 0x4c,
    };
    size_t i;

    /* static u32 shc[0x204] */
    check_words("shc/shellcode", shc_start, shc_addr, sizeof(shellcode_t8030), 0x204);
    check_words("shc/aligned", shc_start, shc_addr + sizeof(shellcode_t8030) - 0x10, 4, 0x204);
    check_words("shc/handler", shc_start, shc_addr + sizeof(shellcode_t8030),
                sizeof(handler_t8030), 0x204);
    assert(aligned <= sizeof(handler_t8030) + 15);

    /* static u32 panicdepth_ow_buffer[0x33] */
    check_words("panic/4f0", panic_start, 0x19c0294f0, 8, 0x33);
    check_words("panic/4f8", panic_start, 0x19c0294f8, 8, 0x33);
    check_words("panic/440", panic_start, 0x19c029440, 8, 0x33);
    check_words("panic/448", panic_start, 0x19c029448, 8, 0x33);
    check_words("panic/450", panic_start, 0x19c029450, 4, 0x33);
    check_words("panic/458", panic_start, 0x19c029458, 4, 0x33);
    check_words("panic/460", panic_start, 0x19c029460, 4, 0x33);
    check_words("panic/468", panic_start, 0x19c029468, 4, 0x33);

    /* static u32 bss_my_beloved[0x1800], and crazy_transfer(..., 0x140c). */
    for (i = 0; i < sizeof(bss_addrs) / sizeof(bss_addrs[0]); i++)
        check_words("bss", bss_start, bss_addrs[i], 8, 0x1800);
    assert(0x140c <= 0x1800);

    /* u32 lockref_smash_buffer[0x82]; crazy_transfer(buf + 1, 0x81). */
    assert(1 + 0x81 <= 0x82);
}

static void test_payload_sizes(void)
{
    fprintf(stderr, "t8030 payload sizes: shellcode=%zu handler=%zu\n",
            sizeof(shellcode_t8030), sizeof(handler_t8030));
    assert(sizeof(shellcode_t8030) == 1136u);
    assert(sizeof(handler_t8030) == 148u);
}

static void test_fnv1a(void)
{
    assert(se2020_payload_fnv1a("", 0) == 2166136261u);
    assert(se2020_payload_fnv1a("a", 1) == 0xe40c292cu);
    assert(se2020_payload_fnv1a("foobar", 6) == 0xbf9cf968u);
}

int main(void)
{
    test_layout();
    test_exploit_buffer_bounds();
    test_payload_sizes();
    test_fnv1a();
    puts("test_t8030: ok");
    return 0;
}
