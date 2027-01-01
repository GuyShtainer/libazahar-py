"""Phase 67: the picture count's library side without an emulator: ``speed``'s numbers, saved scenes, ``play`` and the
refusals of ``count_pictures()``."""
from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any, List

import pytest

from libazahar import _scene, _shown, _speed
from libazahar.errors import ArgumentError, HostError, NeedsLazpyCore, StateError

SCENE = _scene.Scene(app="a", app_sha256="s", core_sha256="c", system="x", model=None, frames=241, wait=0, looks=(),
                     counts=None, text_frame=None, ended="")


def test_new_pictures_are_numbers_of_a_scene() -> None:
    found = _speed.numbers(dataclasses.replace(SCENE, pictures=(240, 60, 30, 4, 8)))
    assert (found["new_top"], found["new_bottom"], found["still_top"], found["still_bottom"]) == (15, 7.5, 4, 8)
    for none in (None, (0, 0, 0, 0, 0)):                        # no comparison is no figure, not 0
        bare = _speed.numbers(dataclasses.replace(SCENE, pictures=none))
        assert all(bare[key] is None for key in ("new_top", "new_bottom", "still_top", "still_bottom"))


def test_fewer_new_pictures_is_more_work_and_an_old_file_is_not_judged() -> None:
    old = _speed.numbers(dataclasses.replace(SCENE, pictures=(240, 60, 30, 4, 8)))
    new = _speed.numbers(dataclasses.replace(SCENE, pictures=(240, 30, 30, 90, 8)))
    assert _speed.more(old, new, {}, {}) == ["new_top"]         # the longest still one is shown, never judged
    assert _speed.more(new, old, {}, {}) == []
    lacking = {key: value for key, value in old.items() if not key.startswith(("new_", "still_"))}
    assert _speed.more(lacking, new, {}, {}) == []
    assert [key for key in _speed.not_judged(lacking, new) if key.startswith("new_")] == ["new_top", "new_bottom"]


def test_a_saved_scene_keeps_its_pictures_and_an_older_one_has_none() -> None:
    kept = dataclasses.replace(SCENE, pictures=(240, 60, 30, 4, 8))
    assert _scene.Scene.from_json(kept.to_json()) == kept
    older = json.loads(kept.to_json())
    del older["pictures"]
    assert _scene.Scene.from_json(json.dumps(older)).pictures is None


class _Rows(list):
    dropped = 0


class _Gpu:
    def watch(self, **what: Any) -> None:
        pass

    def draws(self) -> _Rows:
        return _Rows()

    def load(self) -> None:
        raise NeedsLazpyCore("no load here")


class _Fake:
    """As much of an Emulator as ``play`` uses; ``log`` has the runs and the count's start and stop."""

    model = None
    busy = (0, 0, 0, 0)
    gpu = _Gpu()

    @property
    def card_work(self) -> Any:
        raise NeedsLazpyCore("no card counts here")

    def __init__(self, app: Path) -> None:
        self.app, self.log = app, []                            # type: ignore[var-annotated]

    def set_input(self, **held: Any) -> None:
        pass

    def load_state(self, state: Any) -> None:
        pass

    def run(self, frames: int, **how: Any) -> Any:
        self.log.append("run")
        return SimpleNamespace(stopped_by="frames")

    def screens(self) -> Any:
        return bytes(400 * 240 * 4), bytes(320 * 240 * 4)

    def count_pictures(self) -> Any:
        self.log.append("start")
        return SimpleNamespace(frames=2, top=1, bottom=0, longest_top=(2, 5), longest_bottom=(3, 5),
                               stop=lambda: self.log.append("stop"))


def _played(tmp_path: Path, **how: Any) -> Any:
    app = tmp_path / "app"
    app.write_bytes(b"app")
    emu = _Fake(app)
    return _scene.play(emu, "state", frames=3, look_every=3, window=1, core=app, **how), emu.log


def test_play_counts_from_the_end_of_the_first_frame_of_the_piece(tmp_path: Path) -> None:
    scene, log = _played(tmp_path, wait=2)
    assert log == ["run", "run", "run", "start", "run", "run", "stop"]
    assert scene.pictures == (2, 1, 0, 2, 3)


def test_play_without_counters_starts_no_count(tmp_path: Path) -> None:
    scene, log = _played(tmp_path, count=False)
    assert "start" not in log and scene.pictures is None


def _emu(**differs: Any) -> Any:
    sent: List[tuple] = []
    given = dict(_live=lambda: None, _in_group=False, _in_callback=False, _option_pairs=(), _counting=None,
                 _client=SimpleNamespace(annotate=lambda error: error), _control=lambda *a: sent.append(a), sent=sent)
    return SimpleNamespace(**{**given, **differs})


@pytest.mark.parametrize("differs, error", [
    ({"_in_group": True}, StateError),
    ({"_in_callback": True}, StateError),
    ({"_option_pairs": (("citra_resolution_factor", "2"),)}, ArgumentError),
    ({"_counting": object()}, StateError),
])
def test_count_pictures_refuses_before_anything_is_sent(differs: Any, error: type) -> None:
    emu = _emu(**differs)
    with pytest.raises(error):
        _shown.start(emu)
    assert emu.sent == []


def test_a_count_of_an_earlier_boot_is_refused_and_zero_comparisons_read_as_zero() -> None:
    row = (0, 0, 0, 1, 7, 1, 7, 1, 0)
    emu = _emu(closed=False, _control_alone=lambda *a: row)
    counted = _shown.start(emu)
    assert (counted.frames, counted.top, counted.longest_top, counted.cuts) == (0, 0, (1, 7), 0)
    emu._counting = None                                        # what a new boot does
    with pytest.raises(StateError, match="booted again"):
        counted.frames


def test_a_count_that_stop_could_not_read_does_not_block_the_next() -> None:
    broken = [True]

    def alone(what: str, *args: Any) -> Any:
        if what == "pictures_read" and broken:
            broken.pop()
            raise HostError("the picture size changed")
        return (2, 1, 0, 1, 3, 2, 3, 1, 0)

    emu = _emu(closed=False, _control_alone=alone)
    emu._client.closed = emu._client.reply_pending = False
    first = _shown.start(emu)
    with pytest.raises(HostError):
        first.stop()
    with pytest.raises(StateError, match=r"stop\(\) failed"):
        first.frames
    second = _shown.start(emu)
    second.stop()
    assert second.frames == 2
