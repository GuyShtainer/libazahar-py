"""Linked game files and states without them, without an emulator (phase 34, row B4 and the refusals of the arguments).

The fake client writes the files of a state as the host does: ``.meta`` removed first and written last, the SD folder
copied to ``<path>.sd`` (files with a second link are linked, as the Windows host does)."""
from __future__ import annotations

import ctypes
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path

import pytest

from libazahar import ArgumentError, Emulator, Rewind, StateError, _links
from libazahar.emulator import sd_folder
from libazahar.inputs import Held

GAME = bytes(range(256)) * 16
OTHER = bytes(reversed(range(256))) * 16                   # the same size, other bytes
PLACE = "app/game.bin"


def hash_tree(folder: Path) -> dict:
    return {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.rglob("*")) if p.is_file()}


def host_copy(source: str, dest: str) -> None:
    if os.stat(source).st_nlink > 1:
        os.link(source, dest)
    else:
        shutil.copyfile(source, dest)


class FakeClient:
    closed = False
    final_frame_total = 7

    def __init__(self, sd: Path):
        self.sd, self.loads, self.saves, self.refuse = sd, [], 0, None

    def host_map(self):
        return None

    def annotate(self, exc):
        return exc

    def request(self, op, args, wait, frame_before=0):
        path = Path(args[0])
        if op == "save_state":
            if self.refuse is not None:
                raise self.refuse
            self.saves += 1
            meta = Path(f"{path}.meta")
            if meta.exists():
                meta.unlink()
            path.write_bytes(b"STATE %d" % self.saves)
            shutil.rmtree(f"{path}.sd", ignore_errors=True)
            shutil.copytree(self.sd, f"{path}.sd", copy_function=host_copy)
            meta.write_bytes(f"meta of save {self.saves}\n".encode())
            return "ok", 2
        assert op == "load_state"
        self.loads.append({"path": path, "sd": hash_tree(Path(f"{path}.sd")), "meta": Path(f"{path}.meta").read_text(),
                           "state": path.read_bytes()})
        return "ok", None


def make_emulator(tmp_path: Path) -> Emulator:
    emu = object.__new__(Emulator)
    emu.timeout, emu.boot_timeout = 30.0, 300.0
    emu._workdir, emu._sd = tmp_path / "work", tmp_path / "work" / "sd"
    emu._sd.mkdir(parents=True)
    emu._motion = False
    emu._held, emu._client = Held(), FakeClient(emu._sd)
    return emu


@pytest.fixture
def game(tmp_path) -> Path:
    path = tmp_path / "owned" / "game.bin"
    path.parent.mkdir()
    path.write_bytes(GAME)
    return path


@pytest.fixture
def emu(tmp_path, game) -> Emulator:
    emu = make_emulator(tmp_path)
    (emu._sd / "note.txt").write_text("small")
    emu._place_links([(game, PLACE)])
    return emu


def left_out_state(emu: Emulator, tmp_path: Path) -> Path:
    state = tmp_path / "library" / "a.state"
    state.parent.mkdir(exist_ok=True)
    emu.save_state(state, leave_links_out=True)
    return state


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---- save and load ----
def test_a_left_out_state_loads_through_a_private_copy(emu, tmp_path, game):
    state = left_out_state(emu, tmp_path)
    assert not Path(f"{state}.meta").exists()
    assert sorted(hash_tree(Path(f"{state}.sd"))) == ["note.txt"]
    data = json.loads(Path(f"{state}.links").read_text())
    assert data["version"] == 1 and data["meta"] == "meta of save 1\n" and data["state_size"] == len(b"STATE 1")
    assert [(r["place"], r["source"], r["size"], r["sha256"]) for r in data["files"]] == [
        (PLACE, str(game), len(GAME), sha(GAME))]
    before = hash_tree(state.parent)

    emu.load_state(state)

    (load,) = emu._client.loads
    assert load["path"] != state and load["state"] == b"STATE 1" and load["meta"] == "meta of save 1\n"
    assert load["sd"] == {PLACE: sha(GAME), "note.txt": sha(b"small")}
    assert not load["path"].parent.exists()                       # the private copy is deleted
    assert hash_tree(state.parent) == before                      # the library is not written
    assert [(k.place, k.source) for k in emu._links] == [(PLACE, str(game))]


@pytest.mark.parametrize("change, words", [
    (lambda game: game.unlink(), "is missing"),
    (lambda game: game.write_bytes(GAME + b"x"), f"is {len(GAME) + 1} bytes, not {len(GAME)}"),
    (lambda game: game.write_bytes(OTHER), "holds other bytes"),
])
def test_a_wrong_source_is_named_and_the_host_is_not_asked(emu, tmp_path, game, change, words):
    state = left_out_state(emu, tmp_path)
    change(game)
    os.utime(game.parent)
    if game.exists():
        os.utime(game, ns=(1, 1))              # a new time, so that the sum is worked out again
    with pytest.raises(StateError, match=words) as refused:
        emu.load_state(state)
    assert str(game) in str(refused.value) and emu._client.loads == []


def test_sd_links_names_another_source_for_the_same_place(emu, tmp_path, game):
    state = left_out_state(emu, tmp_path)
    moved = tmp_path / "moved.bin"
    game.rename(moved)
    emu._overrides = {PLACE: moved}
    emu.load_state(state)
    assert emu._client.loads[0]["sd"][PLACE] == sha(GAME)
    assert [k.source for k in emu._links] == [str(moved)]
    moved.write_bytes(OTHER)
    os.utime(moved, ns=(1, 1))
    with pytest.raises(StateError, match="moved.bin.*holds other bytes"):
        emu.load_state(state)
    assert len(emu._client.loads) == 1


def test_a_plain_save_removes_older_links_and_empties_the_list_at_its_load(emu, tmp_path):
    state = left_out_state(emu, tmp_path)
    old = Path(f"{state}.links").read_text()
    emu.save_state(state)
    assert not Path(f"{state}.links").exists() and Path(f"{state}.meta").exists()
    Path(f"{state}.links").write_text(old)                        # an old version does not remove it: .meta counts
    emu.load_state(state)
    assert emu._client.loads[0]["path"] == state and emu._links == ()


def test_a_state_file_of_another_size_is_refused(emu, tmp_path):
    state = left_out_state(emu, tmp_path)
    state.write_bytes(b"a later save, cut off")
    with pytest.raises(StateError, match="not a complete state.*cut off"):
        emu.load_state(state)
    assert emu._client.loads == []


@pytest.mark.parametrize("text, words", [("{", "damaged"), ('{"version": 2}', "version 2"),
                                         ('{"version": 1, "files": [{"place": "../x"}]}', "damaged")])
def test_a_damaged_or_unknown_links_file_is_refused(emu, tmp_path, text, words):
    state = left_out_state(emu, tmp_path)
    Path(f"{state}.links").write_text(text)
    with pytest.raises(StateError, match=words):
        emu.load_state(state)
    assert emu._client.loads == []


def test_nothing_linked_is_an_argument_error_and_the_old_state_stays(tmp_path):
    emu = make_emulator(tmp_path)
    old = tmp_path / "a.state.links"
    old.write_text("old")
    with pytest.raises(ArgumentError, match="no file is linked"):
        emu.save_state(tmp_path / "a.state", leave_links_out=True)
    assert emu._client.saves == 0 and old.read_text() == "old"


def test_a_save_the_host_refuses_keeps_the_older_left_out_state(emu, tmp_path):
    state = left_out_state(emu, tmp_path)
    emu._client.refuse = StateError("the host refused")
    with pytest.raises(StateError, match="the host refused"):
        emu.save_state(state)
    emu.load_state(state)
    assert emu._client.loads[0]["sd"][PLACE] == sha(GAME)


@pytest.mark.parametrize("change, words", [
    (lambda emu, game: (emu._sd / PLACE).write_bytes(OTHER), "the app wrote to it"),
    (lambda emu, game: (emu._sd / PLACE).unlink(), "the app deleted it"),
    (lambda emu, game: (game.write_bytes(OTHER), os.utime(game, ns=(1, 1))), "its source .*game.bin changed"),
])
def test_a_file_that_cannot_be_left_out_leaves_a_whole_state(emu, tmp_path, game, change, words):
    change(emu, game)
    state = tmp_path / "a.state"
    with pytest.raises(StateError, match=words) as refused:
        emu.save_state(state, leave_links_out=True)
    assert PLACE in str(refused.value)
    assert Path(f"{state}.meta").exists() and not Path(f"{state}.links").exists()
    assert (Path(f"{state}.sd") / PLACE).exists() == (emu._sd / PLACE).exists()


@pytest.mark.skipif(sys.platform.startswith("linux"), reason="Linux places copies: there is no link to part from")
def test_on_the_link_way_a_state_does_not_share_bytes_with_the_guest(tmp_path, game, monkeypatch):
    monkeypatch.setenv("LAZ_LIVE_SD_MODE", "link")
    monkeypatch.setenv("LAZ_LIVE_TESTING", "1")
    emu = make_emulator(tmp_path)
    emu._place_links([(game, PLACE)])
    assert os.stat(emu._sd / PLACE).st_nlink == 2 and not os.path.samefile(emu._sd / PLACE, game)
    state = tmp_path / "a.state"
    emu.save_state(state)
    with open(emu._sd / PLACE, "r+b") as guest:
        guest.write(b"written by the guest")
    assert (Path(f"{state}.sd") / PLACE).read_bytes() == GAME and game.read_bytes() == GAME
    emu._store.trim()
    assert not (emu._workdir / "libazahar-links").exists()


def test_the_links_folder_keeps_what_is_not_ours(tmp_path, game):
    folder = tmp_path / "libazahar-links"
    (folder / "state-9").mkdir(parents=True)
    (folder / "state-battle").mkdir()
    (folder / "4").write_bytes(b"left over")
    (folder / "mine.txt").write_text("the user's")
    _links.Store(tmp_path).trim()
    assert sorted(p.name for p in folder.iterdir()) == ["mine.txt", "state-battle"]


# ---- a source is never lost ----
@pytest.mark.parametrize("fresh", [False, True])
def test_a_source_on_the_emulators_own_sd_card_is_refused(tmp_path, fresh):
    app, work = tmp_path / "app.3dsx", tmp_path / "work"
    app.write_bytes(b"3DSX")
    source = sd_folder(work) / PLACE
    source.parent.mkdir(parents=True)
    source.write_bytes(GAME)
    with pytest.raises(ArgumentError, match="own SD card"):
        Emulator(app, work, fresh_sd=fresh, sd_links=[(source, PLACE)])
    assert source.read_bytes() == GAME


def test_a_parent_folder_we_may_not_read_does_not_refuse_a_source(tmp_path, game, monkeypatch):
    real = Path.is_dir

    def is_dir(path, **options):                                # what Python up to 3.13 does at the root of a share
        if path == game.resolve().parent:
            raise PermissionError(13, "Permission denied")
        return real(path, **options)

    (tmp_path / "sd").mkdir()
    monkeypatch.setattr(Path, "is_dir", is_dir)
    assert not _links.within(game, tmp_path / "sd")


def test_a_state_whose_source_is_on_the_emulators_own_sd_card_is_refused(emu, tmp_path):
    state = left_out_state(emu, tmp_path)
    source = emu._sd / "kept.bin"
    source.write_bytes(GAME)
    links = Path(f"{state}.links")
    data = json.loads(links.read_text())
    data["files"][0]["source"] = str(source)
    links.write_text(json.dumps(data))
    loads = len(emu._client.loads)
    with pytest.raises(StateError, match="own SD card"):
        emu.load_state(state)
    assert source.read_bytes() == GAME and len(emu._client.loads) == loads


def test_a_save_that_would_delete_the_source_is_refused(tmp_path):
    emu = make_emulator(tmp_path)
    state = tmp_path / "lib" / "whole.state"
    source = Path(f"{state}.sd") / PLACE
    source.parent.mkdir(parents=True)
    source.write_bytes(GAME)
    emu._place_links([(source, PLACE)])
    with pytest.raises(ArgumentError, match="would delete"):
        emu.save_state(state, leave_links_out=True)
    assert source.read_bytes() == GAME and not state.exists()


def test_a_refused_save_does_not_bring_back_links_of_an_older_state(emu, tmp_path, monkeypatch):
    state = left_out_state(emu, tmp_path)
    Path(f"{state}.meta").write_text("saved whole by 1.10.0")

    def request(op, args, wait, *_):
        Path(f"{args[0]}.meta").unlink()             # the host's order: .meta goes first
        raise StateError("drain")

    monkeypatch.setattr(emu._client, "request", request)
    with pytest.raises(StateError, match="drain"):
        emu.save_state(state)
    assert not Path(f"{state}.links").exists()


def test_a_running_rewind_refuses_a_left_out_state_only_where_files_are_hard_links(emu, tmp_path, monkeypatch):
    state = left_out_state(emu, tmp_path)
    monkeypatch.setattr(emu, "_rewind", object(), raising=False)
    monkeypatch.setattr(_links, "way", lambda: "link")
    with pytest.raises(ArgumentError, match="rewind="):
        emu.load_state(state)
    monkeypatch.setattr(_links, "way", lambda: "copy")
    emu.load_state(state)


# ---- the arguments, refused before anything is made ----
@pytest.mark.parametrize("arguments, words", [
    ({"sd_links": [("nothing.bin", PLACE)]}, "is not a file"),
    ({"sd_links": [(".", PLACE)]}, "is not a file"),
    ({"sd_links": [("GAME", "../out")]}, "\\.\\."),
    ({"sd_links": [("GAME", "")]}, "empty|path"),
    ({"sd_links": [("GAME", PLACE), ("GAME", "APP/Game.bin")]}, "given twice"),
    ({"sd_links": [("GAME", "app"), ("GAME", PLACE)]}, "inside another"),
    ({"sd_links": ["GAME"]}, "pairs"),
    ({"sd_links": [("GAME", PLACE)], "rewind": Rewind()}, "rewind="),
    ({"fixed_ids": True, "state": "a.state"}, "fixed_ids.*state="),
    ({"fixed_ids": 1}, "fixed_ids"),
])
def test_the_arguments_are_refused_before_anything_is_made(tmp_path, game, monkeypatch, arguments, words):
    monkeypatch.setattr(_links, "way", lambda: "link")           # where rewind= and linked files do not go together
    app = tmp_path / "app.3dsx"
    app.write_bytes(b"3DSX")
    if "sd_links" in arguments:
        arguments["sd_links"] = [(str(game) if p[0] == "GAME" else p[0], p[1]) if isinstance(p, tuple) else p
                                 for p in arguments["sd_links"]]
    with pytest.raises(ArgumentError, match=words):
        Emulator(app, tmp_path / "work", **arguments)
    assert not (tmp_path / "work").exists()


def test_a_missing_source_of_a_state_is_refused_before_anything_is_made(emu, tmp_path, game):
    state = left_out_state(emu, tmp_path)
    game.unlink()
    app = tmp_path / "app.3dsx"
    app.write_bytes(b"3DSX")
    with pytest.raises(StateError, match="game.bin.*is missing"):
        Emulator(app, tmp_path / "other", state=state)
    assert not (tmp_path / "other").exists()


# ---- run --leave-links-out ----
@pytest.mark.parametrize("extra, words", [
    (["--leave-links-out", "--sd-link", "GAME=app/game.bin"], "needs --save"),
    (["--leave-links-out", "--save", "a.state"], "needs --sd-link"),
    (["--leave-links-out", "--save", "a.state", "--state", "PLAIN"], "left no file out"),
    (["--leave-links-out", "--save", "a.state", "--sd-link", "GAME=app/game.bin", "--sd-file", "GAME=App/game.bin"],
     "both"),
])
def test_run_refuses_leave_links_out(tmp_path, game, capsys, extra, words):
    from test_cli import run_cli

    plain = tmp_path / "plain.state"
    plain.write_bytes(b"S")
    Path(f"{plain}.meta").write_text("m")
    extra = [item.replace("GAME", str(game)).replace("PLAIN", str(plain)) for item in extra]
    code, _, err = run_cli(capsys, "run", "app.3dsx", "--frames", "1", "--workdir", str(tmp_path / "work"), *extra)
    assert code == 2 and words in err and not (tmp_path / "work").exists()


def test_run_refuses_a_source_on_its_own_sd_card_before_it_writes_there(tmp_path, game, capsys):
    from test_cli import run_cli

    app, work = tmp_path / "app.3dsx", tmp_path / "work"
    app.write_bytes(b"3DSX")
    source = sd_folder(work) / PLACE
    source.parent.mkdir(parents=True)
    source.write_bytes(GAME)
    other = tmp_path / "other.bin"
    other.write_bytes(OTHER)
    code, _, err = run_cli(capsys, "run", str(app), "--frames", "1", "--workdir", str(work), "--leave-links-out",
                           "--save", str(tmp_path / "a.state"), "--sd-link", f"{source}=app/copy.bin",
                           "--sd-file", f"{other}={PLACE}")
    assert code == 2 and "own SD card" in err and source.read_bytes() == GAME


def test_run_puts_the_link_back_over_a_seed_after_a_plain_state(tmp_path, game, monkeypatch, capsys):
    from libazahar import _cli
    from test_cli import FakeEmu, run_cli

    calls = []

    class Emu(FakeEmu):
        def _replace_shadowed(self, seed, skip=()):
            calls.append(Path(seed).name)

        def save_state(self, path, **kwargs):
            return super().save_state(path)

    FakeEmu.outcome = FakeEmu.last = None
    monkeypatch.setattr(_cli, "Emulator", Emu)
    state, seed = tmp_path / "plain.state", tmp_path / "seed"
    state.write_bytes(b"S")
    Path(f"{state}.meta").write_text("m")
    (seed / PLACE).parent.mkdir(parents=True)
    (seed / PLACE).write_bytes(OTHER)
    code, _, err = run_cli(capsys, "run", "app.3dsx", "--frames", "1", "--workdir", str(tmp_path / "work"), "--state",
                           str(state), "--sd-seed", str(seed), "--sd-link", f"{game}={PLACE}", "--leave-links-out",
                           "--save", str(tmp_path / "b.state"))
    assert code == 0 and calls == ["seed"], err


def test_run_tells_that_the_app_wrote_into_the_original_of_a_hard_link(tmp_path, monkeypatch, capsys):
    from libazahar import _cli, _live_sd
    from test_cli import FakeEmu, run_cli

    FakeEmu.outcome = FakeEmu.last = None
    monkeypatch.setattr(_cli, "Emulator", FakeEmu)
    monkeypatch.setattr(_live_sd, "guard", lambda report: [PLACE])
    big = tmp_path / "big.bin"
    big.write_bytes(GAME)
    code, _, err = run_cli(capsys, "run", "app.3dsx", "--frames", "1", "--workdir", str(tmp_path / "work"),
                           "--sd-link", f"{big}={PLACE}")
    assert code == 0 and f"sd-link: the source of {PLACE} changed during the run" in err


# ---- run and the live holder: who places a --sd-link pair ----
class Booted(Exception):
    pass


def left_out_json(state: Path, place: str) -> None:
    state.write_bytes(b"S")
    row = {"place": place, "source": "/nowhere", "size": 1, "mtime_ns": 1, "sha256": "0"}
    Path(f"{state}.links").write_text(json.dumps({"version": 1, "state_size": 1, "meta": "m", "files": [row]}))


@pytest.mark.parametrize("flag", [False, True])
def test_run_hands_the_pairs_of_the_state_to_the_emulator(tmp_path, game, monkeypatch, capsys, flag):
    from libazahar import _cli
    from test_cli import FakeEmu, run_cli

    seen = {}

    class Emu(FakeEmu):
        def _replace_shadowed(self, seed, skip=()):
            seen["replaced"] = True

        def save_state(self, path, **kwargs):
            seen["save"] = kwargs
            return super().save_state(path)

    FakeEmu.outcome = FakeEmu.last = None
    monkeypatch.setattr(_cli, "Emulator", Emu)
    state, work = tmp_path / "a.state", tmp_path / "work"
    left_out_json(state, PLACE)
    extra = ["--leave-links-out", "--save", str(tmp_path / "b.state")] if flag else []
    code, _, err = run_cli(capsys, "run", "app.3dsx", "--frames", "1", "--workdir", str(work), "--state", str(state),
                           "--sd-link", f"{game}=App/Game.bin", "--sd-link", f"{game}=other.bin", *extra)
    assert code == 0, err
    placed = [rel for _, rel in Emu.last.kwargs["sd_links"]]
    on_sd = sorted(hash_tree(work / "sys" / "Azahar" / "sdmc"))
    assert placed == (["App/Game.bin", "other.bin"] if flag else ["App/Game.bin"])
    assert on_sd == ([] if flag else ["other.bin"]) and seen["replaced"] and Emu.last.kwargs["sd_seed"] is None
    assert seen.get("save") == ({"leave_links_out": True} if flag else None)


def test_the_live_holder_hands_the_pairs_of_the_state_to_the_emulator(tmp_path, game, monkeypatch):
    from libazahar import _live_holder

    state = tmp_path / "a.state"
    left_out_json(state, PLACE)
    holder_class = next(v for v in vars(_live_holder).values() if isinstance(v, type) and "_take_live_slot" in vars(v))
    holder = object.__new__(holder_class)
    holder.dir, seen = tmp_path / "session", {}
    holder.session = {"slot_wait": 1, "sd_seed": None, "sd_files": [], "link_min": 1 << 30, "state": str(state),
                      "sd_links": [(str(game), PLACE), (str(game), "other.bin")], "app": "app.3dsx",
                      "boot_timeout": 1}

    def factory(app, workdir, **kwargs):
        seen.update(kwargs)
        raise Booted

    holder.factory = factory
    monkeypatch.setattr(holder_class, "_take_live_slot", lambda self: None)
    monkeypatch.setenv("LAZ_SLOT_TIMEOUT", "1")
    if sys.platform == "win32":                                   # a holder has no console; the test's own process may
        monkeypatch.setattr(ctypes.windll.kernel32, "GetConsoleWindow", lambda: 0)
    with pytest.raises(Booted):
        holder._boot()
    assert [rel for _, rel in seen["sd_links"]] == [PLACE]


def test_a_sum_is_kept_only_for_a_file_that_had_settled(tmp_path):
    store, file = _links.Store(tmp_path / "store"), tmp_path / "app"

    def write(data: bytes, when: int) -> str:
        file.write_bytes(data)
        os.utime(file, ns=(when, when))
        return store.sha(file)

    now = time.time_ns()
    assert write(b"app one", now) != write(b"app two", now)            # same size, same tick: read again
    old = now - 60_000_000_000
    assert write(b"app one", old) == write(b"app two", old)            # settled: known by size and time, not read
