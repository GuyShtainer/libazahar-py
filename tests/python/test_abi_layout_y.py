"""F15: the layout table carries the accel Y and gyro Y offsets, so a slip of either is refused."""
import ctypes

import pytest

from libazahar import _abi
from libazahar.errors import HostError


@pytest.fixture(scope="module")
def layout(host_lib):
    lib = ctypes.CDLL(str(host_lib))
    lib.azh_abi_layout_sized.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    out = _abi.Layout()
    assert lib.azh_abi_layout_sized(ctypes.byref(out), ctypes.sizeof(out)) == 0
    return out


def _row(layout, name):
    for index in range(layout.n_fields):
        if layout.fields[index].name.decode() == name:
            return layout.fields[index]
    raise KeyError(name)


@pytest.mark.parametrize("name", ["const.AZH_IN_ACCEL_Y", "const.AZH_IN_GYRO_Y"])
def test_y_offset_rows_exist_and_a_slip_is_refused(layout, name):
    assert _row(layout, name).offset in (10, 13)
    _abi.check_layout(layout)
    bad = _abi.Layout.from_buffer_copy(layout)
    _row(bad, name).offset += 1
    with pytest.raises(HostError, match=name):
        _abi.check_layout(bad)
