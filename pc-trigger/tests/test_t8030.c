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
    test_payload_sizes();
    test_fnv1a();
    puts("test_t8030: ok");
    return 0;
}
