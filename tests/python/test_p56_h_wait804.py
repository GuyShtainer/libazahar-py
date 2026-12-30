"""Phase 56, row T5 at 804 MHz: as test_p56_g_wait268.py, a New console with the speed-up."""
from __future__ import annotations

import pytest

from test_p56_g_wait268 import check

pytestmark = pytest.mark.slow


def test_t5_the_programs_own_wait_at_804(host_paths, workdir):
    # console rows; lazpy.11's clean at this clock
    check(host_paths, workdir, 804, 0.535, 181537, 82844, 12521, control="fast=1\n", speedup=True)
