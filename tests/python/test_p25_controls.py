"""Row P1 of docs/plans/phase-25.md: each control sends the right request (a fake request function, no emulator)."""
from libazahar import _controls, _worker


def test_each_call_sends_its_request():
    sent, told = [], []
    replies = {"lid_get": 0, "battery_get": (3, 1, 0), "cycles": 7, "voice_table": b"", "tex_list": (b"", 0),
               "read_phys": b"\0\0\0\0", "cheat_count": 1, "cheat_get": (b"inf", 1)}

    def request(op, *args):
        sent.append((op, *args))
        return replies.get(op)

    def changed(kind, args):
        told.append((kind, *args))

    _controls.set_lid(request, changed, False)
    _controls.lid(request)
    _controls.set_battery(request, changed, 3)                            # None means leave: -1, never 0
    _controls.set_battery(request, changed, charging=False, adapter=True)
    _controls.battery(request)
    _controls.press_power(request, changed)
    _controls.set_slider(request, changed, 0.25)
    _controls.set_slider(request, changed, None)
    _controls.set_steps(request, changed, 900)
    _controls.set_steps(request, changed, 900, per_hour=None)
    _controls.cycles(request)
    voices = _controls.Voices(request, changed)
    voices.mute(0, 2)
    voices.unmute(2)
    voices.solo(1)
    voices.unmute()
    voices.table()
    gpu = _controls.Gpu(request, changed)
    gpu.watch()
    gpu.textures()
    gpu.read(0x18000000, 4)
    _controls.Cheats(request, changed)["inf"].enabled = False

    changes = [("lid_set", 0), ("battery_set", 3, -1, -1), ("battery_set", -1, 0, 1), ("power_press",),
               ("slider", 25), ("slider", -1), ("steps", 900, 0), ("steps", 900, -1),
               ("voice_mask", 0b101), ("voice_mask", 0b001), ("voice_mask", 0xFFFFFD), ("voice_mask", 0),
               ("tex_watch", 1), ("cheat_set", 0, 0)]
    assert told == changes
    assert sent == [changes[0], ("lid_get",), *changes[1:3], ("battery_get",), *changes[3:8], ("cycles",),
                    *changes[8:12], ("voice_table",), changes[12], ("tex_list",), ("read_phys", 0x18000000, 4),
                    ("cheat_count",), ("cheat_get", 0), changes[13]]
    assert {call[0] for call in sent} <= set(_worker._OPS)
