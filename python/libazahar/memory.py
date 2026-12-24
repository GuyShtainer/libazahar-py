"""Guest memory of the running app, by guest virtual address (our patched core only; docs/USING.md "Guest memory").

Reads and writes happen between batches. The guest may be part-way into a frame when a call lands, so a record of
several fields can be torn (some fields from the frame before); the watch list of ``Emulator.run`` has the same
property. Names follow libmgba-py: ``memory.u32(addr)``, ``memory.u32.raw_read(addr)``, ``memory.read(addr, 64)``.
"""
from __future__ import annotations

import struct
from typing import Callable, Dict, Iterator, List, NamedTuple, Optional, Sequence, Tuple, Union

try:                                     # numpy stays optional (pyproject.toml); the search uses it when it is there
    import numpy as _np
except ImportError:                      # pragma: no cover - the no-numpy test sets the module name to None
    _np = None

from . import _abi
from .errors import ArgumentError, GuestMemoryError

__all__ = ["Memory", "Domain", "SearchResults"]

_Bytes = Union[bytes, bytearray, memoryview]
_TOP = 1 << 32
_PAGE = 4096
_CHUNK = _abi.AZH_MEM_MAX_LEN - 4096     # search chunk size; _scan shrinks it so chunk plus overlap fits one read
_MAX_PATTERN = 4096                      # longest bytes pattern a search takes (the overlap must leave room in a read)
_NARROW_GAP = 256                        # narrow() reads one span for addresses closer than this
_MODES = ("changed", "unchanged", "increased", "decreased", "equal")
# (name, first address, end address): the guest windows of src/core/memory.h. The linear heap has two
# windows and the kernel gives an app one of them: 0x30000000 for kernel version 0x22C (system 8.0.0) and later, which
# is every .3dsx, 0x14000000 before. The IPC mapping and the plugin framebuffer are not probed.
_WINDOWS = (("image", 0x00100000, 0x04000000), ("heap", 0x08000000, 0x10000000), ("shared", 0x10000000, 0x14000000),
            ("linear", 0x14000000, 0x1C000000), ("extra", 0x1E800000, 0x1EC00000), ("vram", 0x1F000000, 0x1F600000),
            ("dsp", 0x1FF00000, 0x1FF80000), ("config", 0x1FF80000, 0x1FF81000), ("sharedpage", 0x1FF81000, 0x1FF82000),
            ("tls", 0x1FF82000, 0x20000000), ("linear", 0x30000000, 0x40000000))
_STACK_ADDR = 0x0FFFC000                 # the main thread's stack run sits inside the heap window and is named "stack"
_DEFAULT_WINDOWS = ("image", "heap", "stack", "shared", "linear", "tls")     # VRAM, DSP, config, shared page: IO-like (D3)


class Domain(NamedTuple):
    """One run of mapped guest pages: ``name`` (``heap``, ``heap.2``, ``stack``, ...), first address and byte size."""
    name: str
    base: int
    size: int

    @property
    def end(self) -> int:
        """The first address past the domain."""
        return self.base + self.size


def _runs(bitmap: bytes, pages: int) -> Iterator[Tuple[int, int]]:
    """``(first page, page count)`` of each run of set bits among the first ``pages`` bits of ``bitmap``."""
    start = -1
    for page in range(pages):
        mapped = bitmap[page >> 3] >> (page & 7) & 1
        if mapped and start < 0:
            start = page
        elif not mapped and start >= 0:
            yield start, page - start
            start = -1
    if start >= 0:
        yield start, pages - start


def _pattern(value: Union[int, bytes, bytearray], width: Optional[int]) -> Tuple[bytes, int]:
    """The bytes to look for and the width of the value (1 for a bytes pattern with no width)."""
    if isinstance(value, (bytes, bytearray)):
        if not value:
            raise ArgumentError("search: an empty byte pattern")
        if len(value) > _MAX_PATTERN:
            raise ArgumentError(f"search: a byte pattern of {len(value)} bytes is over the {_MAX_PATTERN} byte limit")
        return bytes(value), 1
    if isinstance(value, bool) or not isinstance(value, int):
        raise ArgumentError(f"search: value {value!r} must be an int or bytes")
    if width is None:
        width = 4 if -(1 << 31) <= value < (1 << 32) else 8
    if width not in (1, 2, 4, 8):
        raise ArgumentError(f"search: width {width!r} must be 1, 2, 4 or 8")
    if not -(1 << (8 * width - 1)) <= value < (1 << (8 * width)):
        raise ArgumentError(f"search: value {value} does not fit in {width} bytes")
    return (value & ((1 << (8 * width)) - 1)).to_bytes(width, "little"), width


class SearchResults:
    """Addresses a search found, with the value each held at the last snapshot (unsigned little-endian, ``width`` bytes).

    ``narrow(mode)`` re-reads only these addresses and keeps those that pass; the snapshot then becomes the new
    values, so the next ``narrow`` compares with the last one. ``truncated`` is True when more matches existed than
    ``limit``; ``bytes_scanned`` is the bytes the search read (the cost measure).
    """

    def __init__(self, memory: "Memory", addresses: List[int], values: List[int], width: int, truncated: bool,
                 bytes_scanned: int) -> None:
        self._memory = memory
        self.addresses = addresses
        self._values = values
        self.width = width
        self.truncated = truncated
        self.bytes_scanned = bytes_scanned

    def __len__(self) -> int:
        return len(self.addresses)

    def __iter__(self) -> Iterator[int]:
        return iter(self.addresses)

    def __getitem__(self, index: int) -> int:
        return self.addresses[index]

    @property
    def values(self) -> List[int]:
        """The value of each address at the last snapshot."""
        return list(self._values)

    def _read_all(self) -> List[Optional[int]]:
        """The current value at each address (None where the page went unmapped); close addresses share one read."""
        out: List[Optional[int]] = [None] * len(self.addresses)
        order = sorted(range(len(self.addresses)), key=self.addresses.__getitem__)
        index = 0
        while index < len(order):
            last = index
            while (last + 1 < len(order) and self.addresses[order[last + 1]] - self.addresses[order[last]] <= _NARROW_GAP
                   and self.addresses[order[last + 1]] + self.width - self.addresses[order[index]] <= _abi.AZH_MEM_MAX_LEN):
                last += 1
            first = self.addresses[order[index]]
            span = self.addresses[order[last]] + self.width - first
            try:
                data = self._memory.read(first, span)
            except GuestMemoryError:
                data = None
            for k in order[index:last + 1]:
                offset = self.addresses[k] - first
                if data is not None:
                    out[k] = int.from_bytes(data[offset:offset + self.width], "little")
                else:
                    out[k] = self._single(self.addresses[k])
            index = last + 1
        return out

    def _single(self, addr: int) -> Optional[int]:
        try:
            return int.from_bytes(self._memory.read(addr, self.width), "little")
        except GuestMemoryError:
            return None

    def narrow(self, mode: str, value: Optional[int] = None) -> "SearchResults":
        """Keep the addresses whose value now is ``changed`` / ``unchanged`` / ``increased`` / ``decreased`` against the
        last snapshot, or ``equal`` to ``value``. An address that went unmapped is dropped. Returns self (chainable)."""
        if mode not in _MODES:
            raise ArgumentError(f"narrow: mode {mode!r} must be one of {', '.join(_MODES)}")
        if (mode == "equal") != (value is not None):
            raise ArgumentError("narrow: 'equal' needs a value and the other modes take none")
        if value is not None and (isinstance(value, bool) or not isinstance(value, int)):
            raise ArgumentError(f"narrow: value {value!r} must be an int")
        if value is not None:
            if not -(1 << (8 * self.width - 1)) <= value < (1 << (8 * self.width)):
                raise ArgumentError(f"narrow: value {value} does not fit in {self.width} bytes")
            value &= (1 << (8 * self.width)) - 1
        now = self._read_all()
        keep_addr: List[int] = []
        keep_val: List[int] = []
        for addr, old, new in zip(self.addresses, self._values, now):
            if new is None:
                continue
            ok = {"changed": new != old, "unchanged": new == old, "increased": new > old, "decreased": new < old,
                  "equal": new == value}[mode]
            if ok:
                keep_addr.append(addr)
                keep_val.append(new)
        self.addresses, self._values = keep_addr, keep_val
        return self


class _Width:
    """One integer width: callable like ``memory.u32(addr)``, with ``raw_read`` and ``raw_write``."""

    def __init__(self, memory: "Memory", name: str, fmt: str) -> None:
        self._memory = memory
        self.name = name
        self.fmt = "<" + fmt
        self.size = struct.calcsize(self.fmt)
        bits = 8 * self.size
        self.low, self.high = ((-(1 << (bits - 1)), (1 << (bits - 1)) - 1) if name[0] == "s" else (0, (1 << bits) - 1))

    def raw_read(self, addr: Union[int, str]) -> int:
        """The little-endian value at guest address ``addr``."""
        return int(struct.unpack(self.fmt, self._memory.read(addr, self.size))[0])

    def raw_write(self, addr: Union[int, str], value: int) -> None:
        """Write ``value`` (range-checked for the width) at ``addr``."""
        if isinstance(value, bool) or not isinstance(value, int) or not self.low <= value <= self.high:
            raise ArgumentError(f"{self.name}: value {value!r} is outside {self.low}..{self.high}")
        self._memory.write(addr, struct.pack(self.fmt, value))

    __call__ = raw_read


class Memory:
    """Guest memory of one Emulator (``emu.memory``). ``send`` is the Emulator's request function."""

    def __init__(self, send: Callable[[str, tuple], object],
                 resolve: Optional[Callable[[Union[int, str]], int]] = None,
                 probe: Optional[Callable[[int, int], bytes]] = None) -> None:
        self._send = send
        self._resolve = resolve
        self._probe = probe
        self._domains: Optional[Tuple[Domain, ...]] = None
        self.widths: Dict[str, _Width] = {}
        for name, fmt in (("u8", "B"), ("u16", "H"), ("u32", "I"), ("u64", "Q"),
                          ("s8", "b"), ("s16", "h"), ("s32", "i"), ("s64", "q")):
            width = _Width(self, name, fmt)
            self.widths[name] = width
            setattr(self, name, width)

    @staticmethod
    def _check_range(addr: int, length: int) -> None:
        if isinstance(addr, bool) or not isinstance(addr, int) or not 0 <= addr < _TOP:
            raise ArgumentError(f"addr {addr!r} must be an integer 0..0xFFFFFFFF")
        if isinstance(length, bool) or not isinstance(length, int) or not 1 <= length <= _abi.AZH_MEM_MAX_LEN:
            raise ArgumentError(f"length {length!r} must be an integer 1..{_abi.AZH_MEM_MAX_LEN}")
        if addr + length > _TOP:
            raise ArgumentError(f"0x{addr:08x}+{length} passes the end of the 4 GiB address space")

    def _call(self, op: str, args: tuple, addr: int, length: int) -> object:
        try:
            return self._send(op, args)
        except GuestMemoryError as exc:
            exc.addr, exc.length = addr, length
            raise

    def _address(self, addr: Union[int, str]) -> Union[int, str]:
        """``addr`` as an int: a ``str`` is a symbol ``NAME[+OFFSET]`` (or a number) resolved through the Emulator's ELF."""
        if isinstance(addr, str) and self._resolve is not None:
            return self._resolve(addr)
        return addr

    def read(self, addr: Union[int, str], length: int) -> bytes:
        """``length`` bytes at ``addr`` (an int, or an ELF symbol name with ``Emulator(elf=...)``). Raises GuestMemoryError when a page of the range is unmapped (nothing is
        returned then), NeedsLazpyCore on the stock core, ArgumentError for a bad range."""
        addr = self._address(addr)
        self._check_range(addr, length)
        data = self._call("read", (addr, length), addr, length)
        assert isinstance(data, bytes) and len(data) == length
        return data

    def write(self, addr: Union[int, str], data: _Bytes) -> None:
        """Write ``data`` at ``addr``. All or nothing: a range with an unmapped page raises GuestMemoryError and changes
        nothing."""
        if not isinstance(data, (bytes, bytearray, memoryview)):
            raise TypeError("data must be bytes, bytearray or memoryview")
        payload = bytes(data)
        addr = self._address(addr)
        self._check_range(addr, len(payload) if payload else 0)
        self._call("write", (addr, payload), addr, len(payload))

    def write_u8(self, addr: Union[int, str], value: int) -> None:
        """Write one byte."""
        self.u8.raw_write(addr, value)

    def write_u16(self, addr: Union[int, str], value: int) -> None:
        """Write a little-endian u16."""
        self.u16.raw_write(addr, value)

    def write_u32(self, addr: Union[int, str], value: int) -> None:
        """Write a little-endian u32."""
        self.u32.raw_write(addr, value)

    def write_u64(self, addr: Union[int, str], value: int) -> None:
        """Write a little-endian u64."""
        self.u64.raw_write(addr, value)

    # ---- domains and search ----
    def invalidate(self) -> None:
        """Drop the cached domain list (the Emulator calls this on run, load_state and reset)."""
        self._domains = None

    def domains(self) -> Tuple[Domain, ...]:
        """The mapped guest memory as runs of pages, by address: ``Domain(name, base, size)``. Windows are named
        (``image``, ``heap``, ``stack``, ``shared``, ``linear``, ``extra``, ``vram``, ``dsp``, ``config``, ``sharedpage``,
        ``tls``); a window with several runs gets ``name.2``, ``name.3``. The list is cached until the guest runs, a state
        loads or the guest resets. Raises NeedsLazpyCore on the stock core."""
        if self._domains is None:
            if self._probe is None:
                raise ArgumentError("this Memory has no probe: domains need an Emulator")
            found: List[Domain] = []
            counts: Dict[str, int] = {}                  # by name, not by window: "linear" has two windows
            for name, base, end in _WINDOWS:
                pages = (end - base) // _PAGE
                bitmap = self._probe(base, pages)
                for first, length in _runs(bitmap, pages):
                    addr = base + first * _PAGE
                    size = length * _PAGE
                    if name == "heap" and addr <= _STACK_ADDR < addr + size and addr + size == end:
                        found.append(Domain("stack", addr, size))
                        continue
                    count = counts[name] = counts.get(name, 0) + 1
                    found.append(Domain(name if count == 1 else f"{name}.{count}", addr, size))
            self._domains = tuple(found)
        return self._domains

    def domain(self, name: str) -> Domain:
        """The domain called ``name`` (``"heap"``, ``"heap.2"``, ``"stack"``). Raises ArgumentError when there is none."""
        for entry in self.domains():
            if entry.name == name:
                return entry
        raise ArgumentError(f"no domain {name!r}; have {', '.join(d.name for d in self.domains()) or 'none'}")

    def _select(self, domain: Union[None, str, Domain, Sequence[Union[str, Domain]]]) -> List[Domain]:
        """The domains a search covers: the default set, or those named (a window name covers all its runs)."""
        every = self.domains()
        if domain is None:
            return [d for d in every if d.name.split(".")[0] in _DEFAULT_WINDOWS]
        wanted = [domain] if isinstance(domain, (str, Domain)) else list(domain)
        chosen: List[Domain] = []
        for item in wanted:
            if isinstance(item, Domain):
                chosen.append(item)
                continue
            hits = [d for d in every if item in (d.name, d.name.split(".")[0])]
            if not hits:
                raise ArgumentError(f"no domain {item!r}; have {', '.join(d.name for d in every) or 'none'}")
            chosen.extend(hits)
        return chosen

    def search(self, value: Union[int, bytes, bytearray], *, width: Optional[int] = None,
               domain: Union[None, str, Domain, Sequence[Union[str, Domain]]] = None, limit: int = 10000,
               align: Optional[int] = None) -> SearchResults:
        """Find ``value`` in guest memory: an int (``width`` 1, 2, 4 or 8 bytes, little-endian; default 4) or a bytes
        pattern of at most 4096 bytes (ArgumentError beyond). ``domain`` is a name, a ``Domain`` or a list of them; the default is image, heap, stack, shared,
        linear and TLS (VRAM, DSP, config and the shared page only when named). ``align`` is the address step a match
        must have: the width for an int, 1 for bytes. At most ``limit`` addresses come back; ``truncated`` says there
        were more. Reads run in chunks that overlap by the pattern length minus one, so a match across a chunk edge is
        found once. Returns SearchResults (``bytes_scanned`` is the cost)."""
        pattern, size = _pattern(value, width)
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            raise ArgumentError(f"search: limit {limit!r} must be an int of at least 1")
        step = align if align is not None else size
        if isinstance(step, bool) or not isinstance(step, int) or step < 1:
            raise ArgumentError(f"search: align {align!r} must be an int of at least 1")
        found: List[int] = []
        scanned = 0
        truncated = False
        for dom in self._select(domain):
            hits, read = self._scan(dom, pattern, step, limit + 1 - len(found))
            scanned += read
            found.extend(hits)
            if len(found) > limit:
                truncated = True
                del found[limit:]
                break
        number = int.from_bytes(pattern, "little")
        return SearchResults(self, found, [number] * len(found), len(pattern), truncated, scanned)

    def _scan(self, dom: Domain, pattern: bytes, step: int, room: int) -> Tuple[List[int], int]:
        """Matches of ``pattern`` in one domain, at most ``room`` of them, and the bytes read."""
        overlap = len(pattern) - 1
        hits: List[int] = []
        read = 0
        offset = 0
        chunk = min(_CHUNK, _abi.AZH_MEM_MAX_LEN - overlap)     # chunk plus overlap never passes the host read cap
        while offset < dom.size and len(hits) < room:
            length = min(chunk + overlap, dom.size - offset)
            if length < len(pattern):
                break
            data = self.read(dom.base + offset, length)
            read += length
            own = min(chunk, dom.size - offset)           # a match must start in this chunk's own part
            for rel in self._find(data, pattern, step, dom.base + offset, own, room - len(hits)):
                hits.append(dom.base + offset + rel)
            offset += chunk
        return hits, read

    @staticmethod
    def _find(data: bytes, pattern: bytes, step: int, base: int, own: int, room: int) -> List[int]:
        """The first ``room`` offsets in ``data`` below ``own`` where ``pattern`` starts at an address that is a
        multiple of ``step``; the scan stops there, so a huge match count is never built."""
        width = len(pattern)
        if _np is not None and width in (1, 2, 4, 8) and step == width and base % width == 0:
            count = len(data) // width
            words = _np.frombuffer(data, dtype=f"<u{width}", count=count)
            want = int.from_bytes(pattern, "little")
            starts = _np.flatnonzero(words[:(own + width - 1) // width] == want)[:room]
            return [int(i) * width for i in starts if int(i) * width < own]
        out: List[int] = []
        at = data.find(pattern)
        while 0 <= at < own and len(out) < room:
            if (base + at) % step == 0:
                out.append(at)
            at = data.find(pattern, at + 1)
        return out
