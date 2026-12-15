/* test_abi6.c: ABI 6 (laz-904): the C-stick record fields, the script's seven fields, the batch flags' core check
 * and the fault accumulator. Pure code only (input.c, watch.c). */
#include <stdint.h>
#include <string.h>

#include "azh_pure.h"
#include "test_main.h"

enum { DEV_JOYPAD = 1, DEV_ANALOG = 5 };

static void test_cstick(void)
{
    int32_t r[AZH_INPUT_INTS];
    azh_held h;
    char err[200];

    check(AZH_INPUT_INTS >= 9 && AZH_IN_CSTICK_X == 7 && AZH_IN_CSTICK_Y == 8 && AZH_STOP_FAULT == 7 &&
          AZH_ABI_VERSION >= 6, "abi 6 constants");
    memset(r, 0, sizeof r);
    r[AZH_IN_FRAME] = 1;
    r[AZH_IN_CIRCLE_X] = 11;
    r[AZH_IN_CIRCLE_Y] = 22;
    r[AZH_IN_CSTICK_X] = 1000;
    r[AZH_IN_CSTICK_Y] = 2000;
    azh__held_from_record(&h, r);
    check(h.cstick_x == 1000 && h.cstick_y == 2000, "held keeps the c-stick");
    check(azh__held_query(&h, 0, DEV_ANALOG, 1, 0) == 1000, "right stick x is the c-stick x");
    check(azh__held_query(&h, 0, DEV_ANALOG, 1, 1) == -2000, "right stick y is the c-stick y, negated like the circle");
    check(azh__held_query(&h, 0, DEV_ANALOG, 0, 0) == 11 && azh__held_query(&h, 0, DEV_ANALOG, 0, 1) == -22,
          "left stick is still the circle pad");
    check(azh__held_query(&h, 0, DEV_ANALOG, 2, 0) == 0, "analog index 2 is nothing");
    check(azh__held_query(&h, 0, DEV_ANALOG, 1, 2) == 0, "analog id 2 is nothing");
    check(azh__input_validate(r, 1, 1, err, sizeof err) == 0, "c-stick 1000/2000 valid");
    r[AZH_IN_CSTICK_X] = 32768;
    check(azh__input_validate(r, 1, 1, err, sizeof err) == AZH_E_ARG && strstr(err, "cstick_x") != NULL,
          "cstick_x 32768 refused");
    r[AZH_IN_CSTICK_X] = -32767;
    r[AZH_IN_CSTICK_Y] = -32768;
    check(azh__input_validate(r, 1, 1, err, sizeof err) == AZH_E_ARG && strstr(err, "cstick_y") != NULL,
          "cstick_y -32768 refused");
}

static void test_script(void)
{
    int32_t rec[AZH_INPUT_INTS];

    memset(rec, 0x55, sizeof rec);
    check(azh__script_line("3 0x8 10 20 1 100 -100", rec) == AZH_SCRIPT_INTS, "script: 7 fields parse");
    check(rec[AZH_IN_FRAME] == 3 && rec[AZH_IN_BUTTONS] == 8 && rec[AZH_IN_CIRCLE_Y] == -100, "script: fields");
    check(rec[AZH_IN_CSTICK_X] == 0 && rec[AZH_IN_CSTICK_Y] == 0, "script: fields 7-8 read as 0");
    check(azh__script_line("3 0 0 0 0 0 0 5 5", rec) == 9, "script: 9 fields parse (ABI 8; the C-stick)");
    check(azh__script_line("3 0 0 0 0 0", rec) == 6, "script: 6 fields count 6 (the caller refuses it)");
}

static void test_flags(void)
{
    azh_batch b;
    char err[200];

    memset(&b, 0, sizeof b);
    check(azh__core_flags_check(&b, 0, 0, 0, err, sizeof err) == 0, "flags off pass on the stock core");
    b.exact_inputs = 1;
    check(azh__core_flags_check(&b, 0, 0, 0, err, sizeof err) == AZH_E_NEEDS_LAZPY_CORE, "exact on stock");
    check(azh__core_flags_check(&b, 1, 0, 1, err, sizeof err) == AZH_E_NEEDS_LAZPY_CORE &&
          strstr(err, "lazpy.3") != NULL, "exact on a lazpy.2 core names lazpy.3");
    check(azh__core_flags_check(&b, 1, 1, 0, err, sizeof err) == 0, "exact on lazpy.3 (fault export irrelevant)");
    b.exact_inputs = 0;
    b.stop_on_fault = 1;
    check(azh__core_flags_check(&b, 0, 0, 0, err, sizeof err) == AZH_E_NEEDS_LAZPY_CORE, "fault on stock");
    check(azh__core_flags_check(&b, 1, 1, 0, err, sizeof err) == AZH_E_NEEDS_LAZPY_CORE, "fault without the export");
    check(azh__core_flags_check(&b, 1, 0, 1, err, sizeof err) == 0, "fault on lazpy.3");
    b.stop_on_fault = 2;
    check(azh__core_flags_check(&b, 1, 1, 1, err, sizeof err) == AZH_E_ARG, "flag 2 is an argument error");
    b.stop_on_fault = 0;
    b.exact_inputs = -1;
    check(azh__core_flags_check(&b, 1, 1, 1, err, sizeof err) == AZH_E_ARG, "flag -1 is an argument error");
}

static void test_fault(void)
{
    azh_fault_acc a;

    memset(&a, 0, sizeof a);
    azh__fault_add(&a, 5, 0x1000u, 0x2000u, AZH_FAULT_STORE, 4u, 0u);
    check(a.count == 0 && a.frame == 0, "fault: count 0 records nothing");
    azh__fault_add(&a, 7, 0xDEAD0000u, 0x00100200u, AZH_FAULT_STORE, 4u, 2u);
    check(a.count == 2 && a.frame == 7 && a.addr == 0xDEAD0000u && a.pc == 0x00100200u && a.kind == AZH_FAULT_STORE &&
          a.size == 4, "fault: the first record");
    azh__fault_add(&a, 9, 0x1u, 0x2u, AZH_FAULT_LOAD, 1u, 3u);
    check(a.count == 5 && a.frame == 7 && a.addr == 0xDEAD0000u && a.kind == AZH_FAULT_STORE,
          "fault: a later fault adds to the count and keeps the first");
    azh__fault_add(&a, 9, 0u, 0u, 1u, 1u, 0xFFFFFFFFu);
    check(a.count == INT32_MAX, "fault: the count saturates");
}

static void test_fault_note(void)
{
    azh_fault_acc a;

    memset(&a, 0, sizeof a);
    check(azh__fault_note(&a, 4, 0, 0u, 0u, 0u, 0u) == 0 && a.count == 0, "note: no fault in a frame");
    check(azh__fault_note(&a, 5, -1, 9u, 9u, 1u, 4u) == 0 && a.count == 0, "note: a negative count is no fault");
    /* the frame whose run failed is polled like any other: its fault is the first and is kept */
    check(azh__fault_note(&a, 6, 1, 0x40u, 0x00100010u, AZH_FAULT_LOAD, 4u) == 1 && a.count == 1 && a.frame == 6 &&
          a.addr == 0x40u && a.kind == AZH_FAULT_LOAD, "note: a fault in a frame that failed is recorded");
    check(azh__fault_note(&a, 7, 2, 0x50u, 0x00100020u, AZH_FAULT_STORE, 4u) == 1 && a.count == 3 && a.frame == 6,
          "note: a later frame adds to the count and keeps the first");
}

void test_abi6(void)
{
    test_cstick();
    test_script();
    test_flags();
    test_fault();
    test_fault_note();
}
