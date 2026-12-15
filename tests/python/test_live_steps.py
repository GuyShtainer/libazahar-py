"""The live step language (docs/plans/phase-10.md D7): every table row, masks, limits and error texts."""
import pytest

from libazahar import ArgumentError, Buttons, Circle, CStick, Touch
from libazahar._live_steps import MAX_FRAMES, MAX_SHOTS, MAX_STEPS, compile_steps
from libazahar.inputs import Held

A, B = Buttons.A, Buttons.B


def masks(compiled):
    return [(f, int(i)) for f, i in compiled.items if isinstance(i, Buttons)]


def test_press_uses_n_plus_one_frames_and_releases_at_f_plus_n():
    c = compile_steps("press A 6")
    assert c.frames == 7 and masks(c) == [(1, 1), (7, 0)] and c.trailing == ()


def test_press_default_is_six_frames():
    assert compile_steps("press A").frames == 7


def test_two_presses_give_a_release_frame_between():
    c = compile_steps("press A 6; press A 6")
    assert c.frames == 14 and masks(c) == [(1, 1), (7, 0), (8, 1), (14, 0)]


def test_hold_uses_n_frames_and_releases_at_the_next_step():
    c = compile_steps("hold A 5; wait 1")
    assert c.frames == 6 and masks(c) == [(1, 1), (6, 0)]


def test_trailing_hold_release_is_due_after_the_batch():
    c = compile_steps("hold A 40")
    assert c.frames == 40 and masks(c) == [(1, 1)] and c.trailing == (Buttons(0),)
    assert c.held_after.buttons == 0


def test_down_then_hold_keeps_the_other_key():
    c = compile_steps("down B; hold A 40")
    assert masks(c) == [(1, int(A | B))] and c.trailing == (Buttons(int(B)),)


def test_down_b_hold_a_with_wait_emits_ab_then_b():
    c = compile_steps("down B; hold A 40; wait 1")
    assert masks(c) == [(1, int(A | B)), (41, int(B))]


def test_down_and_up_all_change_at_the_next_frame():
    c = compile_steps("wait 3; down A+B; wait 2; up B; wait 2; up all")
    assert masks(c) == [(4, 3), (6, 1)] and c.frames == 7 and c.trailing == (Buttons(0),)


def test_down_alone_is_a_trailing_change_with_no_frames():
    c = compile_steps("down A")
    assert c.frames == 0 and c.items == () and c.trailing == (Buttons(1),) and c.shots == ()


def test_initial_held_is_respected():
    c = compile_steps("hold A 2; wait 1", held=Held(buttons=int(B)))
    assert masks(c) == [(1, 3), (3, 2)]


def test_touch_lifts_at_f_plus_n():
    c = compile_steps("wait 2; touch 160 120 4; wait 6")
    assert c.items == ((3, Touch(160, 120)), (7, Touch.up)) and c.frames == 13


def test_touch_default_is_four():
    assert compile_steps("touch 1 2").frames == 5


def test_circle_centres_at_f_plus_n():
    c = compile_steps("circle 100 -50 3; wait 1")
    assert c.items == ((1, Circle(100, -50)), (4, Circle(0, 0))) and c.frames == 4


def test_circle_as_last_step_centres_in_trailing():
    c = compile_steps("circle 100 -50 3")
    assert c.trailing == (Circle(0, 0),)


def test_cstick_centres_at_f_plus_n():
    c = compile_steps("cstick 100 -50 3; wait 1")
    assert c.items == ((1, CStick(100, -50)), (4, CStick(0, 0))) and c.frames == 4
    assert compile_steps("cstick 1 2 3").trailing == (CStick(0, 0),)
    assert compile_steps("wait 2; cstick -32767 32767 5").items[0] == (3, CStick(-32767, 32767))


def test_zr_and_zl_masks():
    c = compile_steps("press ZR 6; hold ZL 10")
    assert masks(c) == [(1, int(Buttons.ZR)), (7, 0), (8, int(Buttons.ZL))]
    assert c.frames == 17 and c.trailing == (Buttons(0),)      # the ZL release is due at frame 18, after the batch
    assert int(Buttons.ZR) == 1 << 15 and int(Buttons.ZL) == 1 << 14


def test_wait_has_no_items():
    c = compile_steps("wait 30")
    assert c.items == () and c.frames == 30 and c.shots == (30,)


def test_shot_marks_batch_frames_and_start():
    c = compile_steps("shot; wait 5; shot; wait 2")
    assert c.shot_at_start and c.shots == (5, 7)


def test_auto_shot_skipped_when_last_step_shot_that_frame():
    assert compile_steps("wait 4; shot").shots == (4,)
    assert compile_steps("wait 4; shot", auto_shot=False).shots == (4,)
    assert compile_steps("wait 4", auto_shot=False).shots == ()


def test_parsing_case_plus_separators_and_comments():
    c = compile_steps("PRESS a+b 2 # comment ; ignored\n  Wait 1;;\n# whole line\nhold start 1")
    assert masks(c) == [(1, 3), (3, 0), (5, 8)]
    assert c.steps == ("press a+b 2", "wait 1", "hold start 1")


@pytest.mark.parametrize("text,reason", [
    ("", "no steps"),
    ("# only a comment", "no steps"),
    ("wait 1; jump", "step 2: unknown step 'jump'"),
    ("wait 0", "step 1: frame count 0"),
    ("wait x", "step 1: frame count 'x'"),
    ("press Q", "step 1: unknown key 'Q'"),
    ("wait 1; press", "step 2: press takes"),
    ("touch 320 0", "step 1: touch x 320"),
    ("wait 2; touch 1 240", "step 2: touch y 240"),
    ("circle 40000 0 1", "step 1: circle x 40000"),
    ("cstick 32768 0 1", "step 1: cstick x 32768"),
    ("cstick 0 -32768 1", "step 1: cstick y -32768"),
    ("cstick 1 2", "step 1: cstick takes"),
    ("cstick 1 2 0", "step 1: frame count 0"),
    ("cstick 1 x 3", "step 1: cstick y 'x'"),
    ("shot 3", "step 1: shot takes"),
    ("up", "step 1: up takes"),
])
def test_errors_name_their_step(text, reason):
    with pytest.raises(ArgumentError) as err:
        compile_steps(text)
    assert reason in str(err.value)


def test_frame_limit():
    assert compile_steps(f"wait {MAX_FRAMES}").frames == MAX_FRAMES
    with pytest.raises(ArgumentError, match=r"step 2: .*36000"):
        compile_steps(f"wait {MAX_FRAMES}; wait 1")


def test_step_limit():
    assert compile_steps(";".join(["down A"] * MAX_STEPS)).frames == 0
    with pytest.raises(ArgumentError, match=r"step 4097: more than 4096 steps"):
        compile_steps(";".join(["down A"] * (MAX_STEPS + 1)))


def test_shot_limit_counts_the_automatic_last_shot():
    ok = ";".join(["wait 1; shot"] * (MAX_SHOTS - 1)) + "; wait 1"      # 63 + the automatic one = 64
    assert len(compile_steps(ok).shots) == MAX_SHOTS
    with pytest.raises(ArgumentError, match="shots"):
        compile_steps(ok + "; shot; wait 1")
    with pytest.raises(ArgumentError, match="shots"):
        compile_steps(";".join(["wait 1; shot"] * (MAX_SHOTS + 1)))
