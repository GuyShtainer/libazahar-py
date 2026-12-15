/* test_motion.c: ABI 8 motion (laz-1105): the 15-int record, the neutral accel, the libretro sensor values the host
 * answers (accel in g, gyro in radians per second: the core converts to degrees itself) and the script reader's
 * 7, 9 or 15 fields. The sensor callbacks' wiring and the poll-time copy are gated against the emulator. */
#include <math.h>
#include <stdint.h>
#include <string.h>

#include "azh_pure.h"
#include "test_main.h"

enum { SENS_AX = 0, SENS_AY = 1, SENS_AZ = 2, SENS_GX = 3, SENS_GY = 4, SENS_GZ = 5 };

static int near(float a, float b)
{
    return fabsf(a - b) < 1e-5f * (1.0f + fabsf(b));
}

static void test_layout(void)
{
    check(AZH_ABI_VERSION == 9, "abi 9 number (the motion record is ABI 8, unchanged)");
    check(AZH_INPUT_INTS == 15 && AZH_IN_ACCEL_X == 9 && AZH_IN_ACCEL_Z == 11 && AZH_IN_GYRO_X == 12 &&
          AZH_IN_GYRO_Z == 14, "record layout: accel 9-11, gyro 12-14");
    check(AZH_ACCEL_NEUTRAL_Z == -1000, "neutral accel z");
}

static void test_neutral(void)
{
    azh_held h;

    memset(&h, 0x55, sizeof h);
    azh__held_neutral(&h);
    check(near(azh__held_sensor(&h, SENS_AX), 0.0f) && near(azh__held_sensor(&h, SENS_AY), 0.0f), "neutral accel x, y 0");
    check(near(azh__held_sensor(&h, SENS_AZ), -1.0f), "neutral accel z is -1 g (the initial held record)");
    check(azh__held_sensor(&h, SENS_GX) == 0.0f && azh__held_sensor(&h, SENS_GY) == 0.0f &&
          azh__held_sensor(&h, SENS_GZ) == 0.0f, "neutral gyro is 0");
    check(h.buttons == 0u && h.retro_mask == 0u && h.touch_down == 0, "neutral holds nothing");
}

static void test_values(void)
{
    int32_t r[AZH_INPUT_INTS];
    azh_held h;
    const float pi = 3.14159265358979f;

    memset(r, 0, sizeof r);
    r[AZH_IN_FRAME] = 1;
    r[AZH_IN_ACCEL_X] = 250;
    r[AZH_IN_ACCEL_Y] = -500;
    r[AZH_IN_ACCEL_Z] = -750;
    r[AZH_IN_GYRO_X] = 90000;       /* 90 deg/s */
    r[AZH_IN_GYRO_Y] = -180000;
    r[AZH_IN_GYRO_Z] = 1000;
    azh__held_from_record(&h, r);
    check(near(azh__held_sensor(&h, SENS_AX), 0.25f), "accel x 250 mg is 0.25 g");
    check(near(azh__held_sensor(&h, SENS_AY), -0.5f), "accel y is not x (a swap shows)");
    check(near(azh__held_sensor(&h, SENS_AZ), -0.75f), "accel z");
    check(near(azh__held_sensor(&h, SENS_GX), pi / 2.0f), "gyro x 90 deg/s is pi/2 rad/s (not degrees)");
    check(near(azh__held_sensor(&h, SENS_GY), -pi), "gyro y -180 deg/s is -pi rad/s: the sign is kept");
    check(near(azh__held_sensor(&h, SENS_GZ), pi / 180.0f), "gyro z 1 deg/s");
    check(azh__held_sensor(&h, 6u) == 0.0f && azh__held_sensor(&h, 99u) == 0.0f, "an unknown sensor id is 0");
}

static void test_validate(void)
{
    int32_t r[AZH_INPUT_INTS];
    char err[160];

    memset(r, 0, sizeof r);
    r[AZH_IN_FRAME] = 1;
    check(azh__input_validate(r, 1, 1, err, sizeof err) == AZH_OK, "a zero record validates");
    r[AZH_IN_ACCEL_Z] = AZH_ACCEL_MAX;
    r[AZH_IN_GYRO_Y] = -AZH_GYRO_MAX;
    check(azh__input_validate(r, 1, 1, err, sizeof err) == AZH_OK, "the limits validate");
    r[AZH_IN_ACCEL_Y] = AZH_ACCEL_MAX + 1;
    check(azh__input_validate(r, 1, 1, err, sizeof err) == AZH_E_ARG && strstr(err, "accel") != NULL, "accel over the limit");
    r[AZH_IN_ACCEL_Y] = 0;
    r[AZH_IN_GYRO_Z] = AZH_GYRO_MAX + 1;
    check(azh__input_validate(r, 1, 1, err, sizeof err) == AZH_E_ARG && strstr(err, "gyro") != NULL, "gyro over the limit");
}

static void test_script(void)
{
    int32_t rec[AZH_INPUT_INTS];
    int k;

    memset(rec, 0x55, sizeof rec);
    k = azh__script_line("3 0x8 10 20 1 100 -100", rec);
    check(k == 7 && azh__script_count_ok(k) == 1, "script: 7 fields");
    check(rec[AZH_IN_ACCEL_X] == 0 && rec[AZH_IN_ACCEL_Y] == 0 && rec[AZH_IN_ACCEL_Z] == -1000 &&
          rec[AZH_IN_GYRO_X] == 0 && rec[AZH_IN_GYRO_Z] == 0, "script: 7 fields leave accel neutral (0, 0, -1000), gyro 0");
    memset(rec, 0x55, sizeof rec);
    k = azh__script_line("3 0 0 0 0 0 0 5 -5", rec);
    check(k == 9 && azh__script_count_ok(k) == 1 && rec[AZH_IN_CSTICK_X] == 5 && rec[AZH_IN_CSTICK_Y] == -5 &&
          rec[AZH_IN_ACCEL_Z] == -1000, "script: 9 fields, the C-stick read, accel neutral");
    memset(rec, 0x55, sizeof rec);
    k = azh__script_line("3 0 0 0 0 0 0 5 -5 100 200 -300 4000 -5000 6000", rec);
    check(k == 15 && azh__script_count_ok(k) == 1, "script: 15 fields");
    check(rec[AZH_IN_ACCEL_X] == 100 && rec[AZH_IN_ACCEL_Y] == 200 && rec[AZH_IN_ACCEL_Z] == -300 &&
          rec[AZH_IN_GYRO_X] == 4000 && rec[AZH_IN_GYRO_Y] == -5000 && rec[AZH_IN_GYRO_Z] == 6000,
          "script: 15 fields land in accel x y z and gyro x y z");
    k = azh__script_line("3 0 0 0 0 0 0 5 -5 100 200 -300 4000 -5000", rec);
    check(k == 14 && azh__script_count_ok(k) == 0, "script: a 14-field line is parsed as 14 and refused");
    check(azh__script_line("3 0 0 0 0 0 0 5 -5 1 2 3 4 5 6 7", rec) == -1, "script: 16 fields are trailing junk");
    check(azh__script_count_ok(8) == 0 && azh__script_count_ok(10) == 0 && azh__script_count_ok(6) == 0 &&
          azh__script_count_ok(0) == 0, "only 7, 9 and 15 fields are records");
}

void test_motion(void)
{
    test_layout();
    test_neutral();
    test_values();
    test_validate();
    test_script();
}
