"""The number the leak tests read on macOS (d_helpers.vmmap_held), on a cut-down real ``vmmap --summary``."""
from __future__ import annotations

import pytest

import d_helpers as dh

MIB = 1024 ** 2
SUMMARY = """Physical footprint:         3.1G
REGION TYPE                        SIZE     SIZE     SIZE     SIZE     SIZE     SIZE     SIZE    COUNT (non-coalesced)
IOAccelerator                       64K      64K      64K       0K       0K       0K       0K        2
IOAccelerator (graphics)         613.9M   605.2M     176K   605.0M       0K   605.2M    7632K       96
Malloc Large                     315.1M    6432K    6432K   308.7M       0K       0K       0K        5         see MALLOC ZONE table below
Malloc Large (empty)               1.1G    1584K    1584K   381.3M       0K       0K       0K       15         see MALLOC ZONE table below
TOTAL                            391.0G   831.4M    12.9M     2.3G       0K   605.3M    7632K     3073

MALLOC ZONE                          SIZE       SIZE       SIZE       SIZE      COUNT  ALLOCATED  FRAG SIZE  % FRAG   COUNT
DefaultMallocZone_0x102c00000      436.6M      7088K      7088K     371.8M      37159     356.0M      22.7M      6%      40
"""
TOTAL_ROW = "TOTAL                              436.8M      7088K      7088K     372.0M      38109     357.0M      22.9M      7%      44\n"


def test_allocated_and_graphics_bytes_are_added():
    assert dh.vmmap_held(SUMMARY + TOTAL_ROW) == round(357.0 * MIB) + round(613.9 * MIB)


def test_one_zone_has_no_total_row():
    assert dh.vmmap_held(SUMMARY) == round(356.0 * MIB) + round(613.9 * MIB)


def test_a_summary_without_zones_is_an_error():
    with pytest.raises(ValueError, match="no malloc zone table"):
        dh.vmmap_held(SUMMARY.partition("\nMALLOC ZONE ")[0])
