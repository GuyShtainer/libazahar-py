"""Memory domains and search on a fake guest (no emulator): probe walk, naming, cache, chunk overlap, narrowing, limit."""
import struct

import pytest

import libazahar.memory as memmod
from libazahar.emulator import Emulator
from libazahar.errors import ArgumentError, GuestMemoryError, NeedsLazpyCore
from libazahar.memory import Domain, Memory

PAGE = 4096


class FakeGuest:
    """Mapped runs ``{base: bytearray}``; serves the ``read``/``write`` ops and the page probe."""

    def __init__(self, runs):
        self.runs = runs
        self.probes = 0
        self.reads = []

    def _find(self, addr, length):
        for base, data in self.runs.items():
            if base <= addr and addr + length <= base + len(data):
                return data, addr - base
        raise GuestMemoryError(f"guest memory 0x{addr:08x}: a page is unmapped")

    def send(self, op, args):
        if op == "read":
            self.reads.append(args)
            data, off = self._find(*args)
            return bytes(data[off:off + args[1]])
        if op == "write":
            data, off = self._find(args[0], len(args[1]))
            data[off:off + len(args[1])] = args[1]
            return None
        raise AssertionError(op)

    def probe(self, addr, pages):
        self.probes += 1
        bitmap = bytearray((pages + 7) // 8)
        for base, data in self.runs.items():
            for page in range(len(data) // PAGE):
                index = (base + page * PAGE - addr) // PAGE
                if 0 <= index < pages:
                    bitmap[index >> 3] |= 1 << (index & 7)
        return bytes(bitmap)


def make(runs):
    guest = FakeGuest(runs)
    mem = Memory(guest.send, None, guest.probe)
    mem.guest = guest
    return mem


def standard():
    return make({0x00100000: bytearray(3 * PAGE), 0x08000000: bytearray(4 * PAGE), 0x08010000: bytearray(2 * PAGE),
                 0x0FFFC000: bytearray(0x4000), 0x1F000000: bytearray(PAGE), 0x1FF82000: bytearray(PAGE)})


def test_domains_names_runs_and_stack():
    mem = standard()
    assert mem.domains() == (Domain("image", 0x00100000, 3 * PAGE), Domain("heap", 0x08000000, 4 * PAGE),
                             Domain("heap.2", 0x08010000, 2 * PAGE), Domain("stack", 0x0FFFC000, 0x4000),
                             Domain("vram", 0x1F000000, PAGE), Domain("tls", 0x1FF82000, PAGE))
    assert mem.domain("stack").end == 0x10000000          # the last page of the stack run counts
    assert mem.domain("heap.2").size == 2 * PAGE
    with pytest.raises(ArgumentError):
        mem.domain("nope")


def test_windows_never_overlap():
    spans = sorted((base, end) for _, base, end in memmod._WINDOWS)
    assert all(end <= base for (_, end), (base, _) in zip(spans, spans[1:]))


@pytest.mark.parametrize("base", (0x14000000, 0x30000000))
def test_the_linear_heap_is_found_in_either_window(base):
    mem = make({0x08000000: bytearray(PAGE), base: bytearray(2 * PAGE)})
    mem.guest.runs[base][PAGE + 8:PAGE + 14] = b"needle"
    assert mem.domain("linear") == Domain("linear", base, 2 * PAGE)
    assert list(mem.search(b"needle")) == [base + PAGE + 8]                  # the default search covers it


def test_a_window_name_searches_all_its_runs():
    mem = standard()
    for base in (0x08000000, 0x08010000):
        mem.guest.runs[base][16:22] = b"needle"
    assert list(mem.search(b"needle", domain="heap")) == [0x08000010, 0x08010010]
    assert list(mem.search(b"needle", domain="heap.2")) == [0x08010010]


def test_runs_in_both_linear_windows_get_their_own_names():
    mem = make({0x14000000: bytearray(PAGE), 0x30000000: bytearray(PAGE)})
    assert [d.name for d in mem.domains()] == ["linear", "linear.2"]
    assert len(mem._select("linear")) == 2


def test_domains_cached_then_dropped():
    mem = standard()
    mem.domains()
    mem.domains()
    assert mem.guest.probes == len(memmod._WINDOWS)
    mem.invalidate()
    mem.domains()
    assert mem.guest.probes == 2 * len(memmod._WINDOWS)


def test_cache_dropped_on_run_load_and_reset(monkeypatch):
    emu = Emulator.__new__(Emulator)
    guest = standard().guest
    emu._memory = Memory(guest.send, None, guest.probe)
    emu._memory.domains()
    emu._drop_domains()
    assert emu._memory._domains is None


def test_reset_drops_stale_list():
    emu = Emulator.__new__(Emulator)
    guest = FakeGuest({0x08000000: bytearray(PAGE)})
    emu._memory = Memory(guest.send, None, guest.probe)
    emu._live = lambda: None
    seen = []

    class Client:
        def request(self, op, args, wait):
            guest.runs.clear()                       # the reload maps nothing there any more
            seen.append(op)
            return None, None

    emu._client = Client()
    emu.boot_timeout = 1
    assert [d.name for d in emu._memory.domains()] == ["heap"]
    emu.reset()
    assert emu._memory.domains() == ()


def test_stock_core_refused():
    def probe(addr, pages):
        raise NeedsLazpyCore("needs our core")
    with pytest.raises(NeedsLazpyCore):
        Memory(lambda op, args: None, None, probe).domains()


def test_search_finds_value_across_chunk_edge(monkeypatch):
    monkeypatch.setattr(memmod, "_CHUNK", 64)
    data = bytearray(PAGE)
    data[62:66] = struct.pack("<I", 0x1A2B3C4D)       # crosses the edge at 64 (unaligned on purpose)
    data[128:132] = struct.pack("<I", 0x1A2B3C4D)
    mem = make({0x08000000: data})
    found = mem.search(0x1A2B3C4D, align=1)
    assert list(found) == [0x08000000 + 62, 0x08000000 + 128]
    assert found.bytes_scanned >= PAGE


def test_search_pure_python_path_matches_numpy(monkeypatch):
    data = bytearray(PAGE)
    for at in (8, 100, 4092):
        data[at:at + 4] = struct.pack("<I", 7)
    with_np = list(make({0x08000000: bytearray(data)}).search(7))
    monkeypatch.setattr(memmod, "_np", None)
    assert list(make({0x08000000: bytearray(data)}).search(7)) == with_np == [0x08000000 + a for a in (8, 100, 4092)]


def test_search_default_domains_leave_out_vram():
    mem = standard()
    mem.write(0x1F000000, struct.pack("<I", 0x11223344))
    assert list(mem.search(0x11223344)) == []
    assert list(mem.search(0x11223344, domain="vram")) == [0x1F000000]


def test_narrow_changed_compares_with_the_last_snapshot():
    mem = standard()
    base = 0x08000000
    mem.write_u32(base, 5)
    mem.write_u32(base + 4, 5)
    found = mem.search(5)
    mem.write_u32(base, 6)
    found.narrow("changed")
    assert list(found) == [base]
    mem.write_u32(base, 6)                                # unchanged since the last snapshot (6), changed vs the first (5)
    found.narrow("changed")
    assert list(found) == []


def test_narrow_modes():
    mem = standard()
    base = 0x08000000
    for k in range(4):
        mem.write_u32(base + 4 * k, 10)
    found = mem.search(10)
    for k, value in enumerate((10, 11, 9, 10)):
        mem.write_u32(base + 4 * k, value)
    assert list(make_copy(found).narrow("unchanged")) == [base, base + 12]
    assert list(make_copy(found).narrow("increased")) == [base + 4]
    assert list(make_copy(found).narrow("decreased")) == [base + 8]
    assert list(make_copy(found).narrow("equal", 9)) == [base + 8]
    with pytest.raises(ArgumentError):
        found.narrow("equal")
    with pytest.raises(ArgumentError):
        found.narrow("changed", 1)
    with pytest.raises(ArgumentError):
        found.narrow("sideways")


def make_copy(found):
    from libazahar.memory import SearchResults
    return SearchResults(found._memory, list(found.addresses), list(found._values), found.width, False, 0)


def test_narrow_drops_unmapped():
    mem = make({0x08000000: bytearray(2 * PAGE), 0x08004000: bytearray(PAGE)})
    mem.write_u32(0x08004000, 3)
    mem.write_u32(0x08000000, 3)
    found = mem.search(3)
    del mem.guest.runs[0x08004000]
    assert list(found.narrow("unchanged")) == [0x08000000]


def test_limit_sets_truncated():
    mem = make({0x08000000: bytearray(PAGE)})
    for k in range(5):
        mem.write_u32(0x08000000 + 4 * k, 9)
    full = mem.search(9, limit=5)
    assert len(full) == 5 and not full.truncated
    cut = mem.search(9, limit=3)
    assert len(cut) == 3 and cut.truncated


def test_search_argument_errors():
    mem = standard()
    for bad in (dict(width=3), dict(limit=0), dict(align=0)):
        with pytest.raises(ArgumentError):
            mem.search(1, **bad)
    with pytest.raises(ArgumentError):
        mem.search(1 << 40, width=4)
    with pytest.raises(ArgumentError):
        mem.search(b"")
    with pytest.raises(ArgumentError):
        mem.search(1.5)


def test_bytes_pattern():
    mem = make({0x08000000: bytearray(PAGE)})
    mem.write(0x08000003, b"HELLO")
    assert list(mem.search(b"HELLO")) == [0x08000003]


def test_default_search_covers_the_stack():
    mem = standard()
    mem.write(0x0FFFC010, struct.pack("<I", 0x1A2B3C4D))     # only in the stack run
    assert list(mem.search(0x1A2B3C4D)) == [0x0FFFC010]
    assert list(mem.search(0x1A2B3C4D, domain="stack")) == [0x0FFFC010]


@pytest.mark.parametrize("numpy_on", [True, False])
def test_search_stops_at_the_limit_without_building_every_hit(monkeypatch, numpy_on):
    if not numpy_on:
        monkeypatch.setattr(memmod, "_np", None)
    elif memmod._np is None:
        pytest.skip("numpy is not installed")
    sizes = []
    real = Memory._find

    def counting(data, pattern, step, base, own, room):
        out = real(data, pattern, step, base, own, room)
        sizes.append(len(out))
        return out
    monkeypatch.setattr(Memory, "_find", staticmethod(counting))
    mem = make({0x08000000: bytearray(32 << 20)})            # 8 Mi zero words, every one a hit
    found = mem.search(0, limit=10)
    assert len(found) == 10 and found.truncated
    assert list(found) == [0x08000000 + 4 * k for k in range(10)]
    assert sizes and max(sizes) <= 11                        # never the 8 million hits of the whole chunk


def test_long_pattern_on_a_big_domain_never_reads_over_the_host_cap():
    cap = memmod._abi.AZH_MEM_MAX_LEN
    pattern = bytes(range(1, 65))
    edge = cap - 4096                                       # where the first chunk's own part ends
    data = bytearray(cap + (cap >> 6))                      # a domain of 1.02 chunks (inside the 128 MiB linear window)
    data[edge - 30:edge + 34] = pattern                     # across the chunk edge
    mem = make({0x14000000: data})
    found = mem.search(pattern, domain="linear")
    assert list(found) == [0x14000000 + edge - 30]
    assert mem.guest.reads and max(length for _, length in mem.guest.reads) <= cap


def test_a_pattern_over_the_length_limit_is_refused():
    with pytest.raises(ArgumentError):
        standard().search(bytes(memmod._MAX_PATTERN + 1))
