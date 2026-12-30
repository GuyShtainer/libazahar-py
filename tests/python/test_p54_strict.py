"""Phase 54, rows S1 to S4: ``strict=True`` refuses what a console refuses, and nothing changes without it. Real core
lazpy.11 or later (``LAZ_CORE``), four boots of the test app."""
from __future__ import annotations

from pathlib import Path

import pytest

from conftest import need_source_app
from test_p53_core2_events import jump_app
from test_p54_words import boot, words

pytestmark = pytest.mark.slow      # boots a lazpy.11 core

pytestmark = pytest.mark.slow

ASK = "limits=1\ncore1=1\nsvcinfo=1\n"
# Every list of five is in the order threads, events, mutexes, semaphores, timers.
LIMITS = (32, 32, 32, 8, 8)
IN_USE = (3, 1, 0, 0, 0)                            # what the test app holds when it starts to count
FULL = (0xC860180C, 0xC860180F, 0xC860180D, 0xC860180E, 0xC8601810)
BAD_HANDLE = (40, 0xD90007EE, 40, 0xD8E007F5)       # 40 semaphores and 40 threads that cannot be made, last codes
NOT_ALLOWED_YET = 0xE0A01839
NOT_BACK_TO_0 = 0xE0E01BF4
NO_SERVICE = 0xD0406401
OLD_NO_INFO = 0xF8C007F4


def _check_limits(limits: tuple) -> None:
    made = tuple(limit - used for limit, used in zip(LIMITS, IN_USE))
    assert limits[1:6] == LIMITS
    assert limits[6:11] == IN_USE
    assert limits[11:16] == made and limits[16:21] == FULL, "the first count"
    assert limits[21] == 0, "300 rounds of make and close"
    assert limits[22:26] == BAD_HANDLE, "a thread or semaphore that was not made takes no place"
    assert limits[26:31] == made and limits[31:36] == FULL, "the second count"
    assert limits[36:41] == IN_USE


def _check_core1(core1: tuple) -> None:
    assert core1[2] == 0, "no processor limit at the start"
    assert core1[3:5] == (NOT_ALLOWED_YET, 0), "a thread on core 1 before a limit"
    assert core1[5:8] == (0, 0, 2), "after a limit of 30 the thread runs on core 1"
    assert core1[8:10] == (NOT_BACK_TO_0, 30), "0 after another value"


def test_s1_a_new_3ds_refuses_past_its_limits(host_paths, workdir):
    need_source_app()
    with boot(host_paths, workdir, ASK, model="new", strict=True) as emu:
        got = words(emu, "limits", "core1", "svcinfo")
    _check_limits(got["limits"])
    _check_core1(got["core1"])
    info = got["svcinfo"]
    assert info[1:4] == (0, 0, 1), "qtm:u"
    assert info[4:7] == (0, 0, 1), "ac:u"
    assert info[7] == NO_SERVICE and info[8:10] == (0, 0), "laz:none"
    assert info[10:14] == (0, 268, 0, 0), "the clock and the L2 cache"


def test_s2_an_old_3ds_has_no_qtm_and_no_clock_question(host_paths, workdir):
    need_source_app()
    with boot(host_paths, workdir, ASK, model="old", strict=True) as emu:
        got = words(emu, "limits", "core1", "svcinfo")
    _check_limits(got["limits"])
    _check_core1(got["core1"])
    info = got["svcinfo"]
    assert info[1] == NO_SERVICE and info[2:4] == (0, 0), "qtm:u"
    assert info[4:7] == (0, 0, 1), "ac:u"
    assert info[10] == OLD_NO_INFO and info[12] == OLD_NO_INFO


def test_s3_an_installed_title_with_the_fast_mode(host_paths, workdir):
    need_source_app()
    (workdir / "pack").mkdir()
    app = jump_app(workdir / "pack")
    with boot(host_paths, workdir, "core1=1\nsvcinfo=1\n", app=app, model="new", strict=True, speedup=True) as emu:
        got = words(emu, "core1", "svcinfo")
    assert got["core1"][2] == 0, "an installed title starts without a processor limit too"
    assert got["svcinfo"][14:18] == (0, 804, 0, 1), "after osSetSpeedupEnable"


def test_s4_without_the_setting_the_words_are_lazpy_10s(host_paths, workdir):
    """The numbers lazpy.10 gave, run once on it. Two words differ, always and on purpose (plan 5.1: a failed creation
    gives its place back): word 36, threads in use after the failed creations, is 3 (lazpy.10: 43), and word 39,
    semaphores in use after them, is 0 (lazpy.10: 40)."""
    need_source_app()
    with boot(host_paths, workdir, ASK, model="new") as emu:
        got = words(emu, "limits", "core1", "svcinfo")
    made = (64,) * 5
    lazpy10 = (*LIMITS, *IN_USE, *made, *(0,) * 5, 0, *BAD_HANDLE, *made, *(0,) * 5, 43, 1, 0, 40, 0)
    want = list(lazpy10)
    want[36 - 1] = 3        # threads in use after the failed creations (lazpy.10: 43)
    want[39 - 1] = 0        # semaphores in use after them (lazpy.10: 40)
    assert got["limits"][1:] == tuple(want)
    assert got["core1"][1:10] == (0, 0, 0, 2, 0, 0, 2, 0, 0)
    assert got["svcinfo"][1:] == (0, 0, 1, 0, 0, 0, NO_SERVICE, 0, 1, *(0,) * 10)
