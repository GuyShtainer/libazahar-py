"""The ctypes layout check against the built host's two layout calls (loads the dylib, calls nothing else of it)."""
import ctypes

import pytest

from libazahar import _abi, _host, _map
from libazahar.errors import HostError


@pytest.fixture(scope="module")
def layout(host_lib):
    lib = ctypes.CDLL(str(host_lib))
    lib.azh_abi_layout_sized.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    out = _abi.Layout()
    assert lib.azh_abi_layout_sized(ctypes.byref(out), ctypes.sizeof(out)) == 0
    return out


def copy(layout):
    return _abi.Layout.from_buffer_copy(layout)


def test_passes(layout):
    _abi.check_layout(layout)
    assert layout.size_layout == ctypes.sizeof(_abi.Layout) and layout.n_fields > 100


V150_LAYOUT_BYTES = 7732                 # sizeof(azh_layout) in v1.5.0: 52 bytes, then 192 rows of 40
HEAD_BYTES = _abi.Layout.fields.offset
FILL = 0xA5


def filled_buffer():
    return (ctypes.c_uint8 * (ctypes.sizeof(_abi.Layout) + 4096))(*([FILL] * (ctypes.sizeof(_abi.Layout) + 4096)))


def test_the_old_call_writes_only_the_head(host_lib):
    """A caller built for v1.5.0 passes a 7732-byte record and learns the real size only from the answer."""
    lib = ctypes.CDLL(str(host_lib))
    lib.azh_abi_layout.argtypes = [ctypes.c_void_p]
    buffer = filled_buffer()
    assert lib.azh_abi_layout(buffer) == 0
    head = _abi.Layout.from_buffer_copy(buffer)
    assert HEAD_BYTES == 52 and head.abi == _abi.AZH_ABI_VERSION and head.size_layout == 10292 and head.n_fields == 0
    assert bytes(buffer)[HEAD_BYTES:] == bytes([FILL]) * (len(buffer) - HEAD_BYTES)


def test_the_sized_call_refuses_another_size_and_writes_nothing(host_lib):
    lib = ctypes.CDLL(str(host_lib))
    lib.azh_abi_layout_sized.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    lib.azh_error.restype = ctypes.c_char_p
    for size in (V150_LAYOUT_BYTES, ctypes.sizeof(_abi.Layout) + 40, 0):
        buffer = filled_buffer()
        assert lib.azh_abi_layout_sized(buffer, size) == _abi.AZH_E_ARG
        assert bytes(buffer) == bytes([FILL]) * len(buffer)
        text = lib.azh_error().decode()
        assert f"{size} bytes given" in text and "azh_layout is 10292 bytes" in text
    assert lib.azh_abi_layout_sized(None, ctypes.sizeof(_abi.Layout)) == _abi.AZH_E_ARG
    assert "out is NULL" in lib.azh_error().decode()


def test_load_says_abi_mismatch_when_the_sizes_differ(host_lib, monkeypatch):
    class Longer(_abi.Layout):
        _fields_ = [("more", ctypes.c_uint32)]

    monkeypatch.setattr(_abi, "Layout", Longer)
    with pytest.raises(HostError, match="ABI mismatch: .*10296 bytes given, this host's azh_layout is 10292 bytes"):
        _host.load(host_lib)


def test_wrong_size_layout_is_caught_before_rows(layout):
    bad = copy(layout)
    bad.size_layout += 8
    bad.fields[0].offset = 999          # a row error that must not be reached first
    with pytest.raises(HostError, match="size_layout"):
        _abi.check_layout(bad)


def test_wrong_abi(layout):
    bad = copy(layout)
    bad.abi = 3                          # the host before thread registers
    with pytest.raises(HostError, match="abi"):
        _abi.check_layout(bad)


@pytest.mark.parametrize("old", [4, 5, 6, 8, 9, 10, 11, 12])
def test_an_older_host_is_refused(layout, old):
    bad = copy(layout)
    bad.abi = old                        # 4: before the audio calls; 5: before exact inputs and the fault stop
    with pytest.raises(HostError, match=f"host abi {old}, Python abi {_abi.AZH_ABI_VERSION}"):
        _abi.check_layout(bad)


def test_host_without_the_audio_calls_is_refused_by_name(monkeypatch, tmp_path):
    """An ABI 4 library has no azh_audio_capture: load names it and says what to do, before any layout check."""
    class Old:
        def __getattr__(self, name):
            if name == "azh_audio_capture":
                raise AttributeError(name)
            return type("Fn", (), {})()

    monkeypatch.setattr(_host.ctypes, "CDLL", lambda path: Old())
    with pytest.raises(HostError) as info:
        _host.load(tmp_path / "libazhost.so")
    text = str(info.value)
    assert "lacks azh_audio_capture" in text and f"needs ABI {_abi.AZH_ABI_VERSION}" in text and "rebuild with make" in text


def test_host_without_the_sized_layout_call_is_refused_by_name(monkeypatch, tmp_path):
    """v1.5.0's library has only azh_abi_layout: refused by name, and no layout call is made on it."""
    class Old:
        def __getattr__(self, name):
            if name == "azh_abi_layout_sized":
                raise AttributeError(name)
            return type("Fn", (), {})()

    monkeypatch.setattr(_host.ctypes, "CDLL", lambda path: Old())
    with pytest.raises(HostError, match="lacks azh_abi_layout_sized: an older libazhost .*rebuild with make"):
        _host.load(tmp_path / "libazhost.so")


def test_moved_batch_field(layout):
    fields = list(_abi.Batch._fields_)
    fields.insert(0, fields.pop([name for name, _ in fields].index("sd_every")))
    moved = type("MovedBatch", (ctypes.Structure,), {"_fields_": fields})
    with pytest.raises(HostError, match="batch"):
        _abi.check_layout(layout, structs={"batch": moved})


def test_changed_map_constant(layout, monkeypatch):
    monkeypatch.setattr(_map, "HEARTBEAT", _map.HEARTBEAT + 1)
    with pytest.raises(HostError, match="map.heartbeat"):
        _abi.check_layout(layout)


def test_changed_abi_constant(layout, monkeypatch):
    monkeypatch.setattr(_abi, "AZH_CIRCLE_MAX", 32766)
    with pytest.raises(HostError, match="const.AZH_CIRCLE_MAX"):
        _abi.check_layout(layout)


def test_row_unknown_to_python(layout):
    bad = copy(layout)
    bad.fields[bad.n_fields - 1].name = b"const.AZH_NOPE"
    with pytest.raises(HostError, match="unknown to _abi.py"):
        _abi.check_layout(bad)
