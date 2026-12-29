"""Which code ran (docs/plans/phase-45.md, test R1): names from the marks, the table and its answers, with a made-up
function list, line table and marks. No emulator."""
from __future__ import annotations

from libazahar._code import Function
from libazahar._cover import CODE_START, Cover, full_run, marked, read, reached
from libazahar._cli import main
from libazahar._lines import Lines

BASE = CODE_START
FUNCTIONS = [Function("alpha", BASE, BASE + 0x20, False), Function("beta", BASE + 0x20, BASE + 0x32, True),
             Function("gamma", BASE + 0x32, BASE + 0x40, True), Function("delta", BASE + 0x40, BASE + 0x80, False)]
#        start, end, file: alpha holds code of a.c and of inl.c, beta of b.c, gamma of c.c, delta of d.c
ROWS = [(0x00, 0x08, "a.c"), (0x08, 0x20, "inl.c"), (0x20, 0x32, "b.c"), (0x32, 0x40, "c.c"), (0x40, 0x80, "d.c")]


def _lines() -> Lines:
    lines = Lines.__new__(Lines)
    lines._starts = [BASE + start for start, _, _ in ROWS]
    lines._ranges = [(BASE + end, (("/src/app/source", name), 1)) for _, end, name in ROWS]
    return lines


class _Emulator:
    """What ``Cover`` asks of an emulator; ``words`` are the offsets the core would mark."""

    def __init__(self, app, words):
        self._booted, self._lines, self.words = app, _lines(), words

    def _code_map(self):
        return type("Code", (), {"functions": FUNCTIONS})()

    def _control_alone(self, op, *args):
        if op != "cover_read":
            return None
        bits = bytearray(args[0])
        for offset in self.words:
            bits[offset // 32] |= 1 << (offset // 4 % 8)
        return bytes(bits)


def _record(tmp_path, table, test, app, words):
    path = tmp_path / app
    path.write_bytes(app.encode())
    with Cover(_Emulator(path, words)).record(table, test):
        pass


def _ask(capsys, *words):
    code = main(["reached", *map(str, words)])
    out, err = capsys.readouterr()
    return code, out.split(), err.strip()


def test_names_table_and_answers(tmp_path, capsys):
    # names from bits: a function's first and last word, a word that two Thumb functions share, a word in none
    assert list(marked(b"\x00\x81", 0x1000)) == [0x1020, 0x103C]
    names = lambda *offsets: [f.name for f in reached(FUNCTIONS, [BASE + o for o in offsets])[0]]
    assert (names(0x00), names(0x1C), names(0x30), names(0x7C)) == (["alpha"], ["alpha"], ["beta", "gamma"], ["delta"])
    assert reached(FUNCTIONS, [BASE + 0x80])[1] == [BASE + 0x80]

    table = tmp_path / "tests.json"
    _record(tmp_path, table, "one", "app-old", [0x00, 0x200])
    _record(tmp_path, table, "two", "app-new", [0x20, 0x7C])        # a rebuilt app: entries of two sums
    entries = read(table)["tests"]
    assert entries["one"]["app"] != entries["two"]["app"] and entries["one"]["outside"] == 1
    assert entries["one"]["files"] == ["/src/app/source/a.c", "/src/app/source/inl.c"]
    assert _ask(capsys, table, "--files", "source/a.c")[::2] == (3, "run all: no full run is marked in the table")
    full_run(table)

    assert _ask(capsys, table, "--test", "two")[:2] == (0, ["beta", "delta"])
    assert _ask(capsys, table, "--function", "alpha")[:2] == (0, ["one"])
    assert _ask(capsys, table, "--files", "source/a.c", "source/d.c")[:2] == (0, ["one", "two"])
    assert _ask(capsys, table, "--files", "game/source/inl.c")[:2] == (3, [])     # an absolute stored path: no match
    assert _ask(capsys, table, "--files", "source/inl.c")[:2] == (0, ["one"])
    assert _ask(capsys, table, "--files")[:2] == (0, [])
    assert _ask(capsys, table, "--files", "source/a.h")[::2] == (
        3, "run all: source/a.h is a header, assembly or data")
    assert _ask(capsys, table, "--files", "source/c.c")[::2] == (
        3, "run all: source/c.c is not in the marked full run's list of files")
    table.write_text(table.read_text().replace('"two": {', '"renamed": {'))
    assert _ask(capsys, table, "--files", "source/a.c")[::2] == (
        3, "run all: test 'two' of the marked full run has no entry")
    assert _ask(capsys, table, "--test", "two")[0] == 2
