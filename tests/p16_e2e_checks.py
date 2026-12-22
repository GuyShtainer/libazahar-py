"""Phase 16 end-to-end checks 33 to 38 (docs/briefs/p16-e.md): camera pictures and NFC tags, each as a user meets them.

tests/p11_e2e.py imports this module and appends ``PHASE16_CHECKS`` to its list. A check takes the shared ``Context`` (as in
tests/p13_e2e_checks.py; ``ctx.p16`` collects the values that must repeat, tests/data/p16-golden.json) and returns the
numbers for the PASS line or raises ``CheckFailed``. The guest is ``testapp-camnfc``, taken from beside ``--app``. Tags are
made up here by ``make_test_tag``; a tag's bytes hold a date in the computer's time zone, so they never go into the golden.
Plain Python 3.10, pathlib only.
"""
from __future__ import annotations

import functools
import hashlib
import json
import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path
from typing import Any, Callable, Dict, List, NamedTuple, Optional, Tuple

import gate_p16_a
import gate_p16_c
from p13_e2e_checks import CheckFailed, inner, need

CAMERA_CONTROL = "mode=camera\ncam=0\nsize=ctr\nfmt=rgb565\n"
NFC_CONTROL = "mode=nfc\nwrite=1\n"
WIDTH, HEIGHT = 400, 240                        # size=ctr: the core has nothing to fit or cut
CAP_FRAMES = 900                                # no wait takes longer; the app needs well under 100 frames
CHANGE_FRAME, CHANGE_RUN = 120, 300
FRAMES_AFTER_LOAD = 400                         # longer than the 3 s after which the stock core takes a tag off
TAG_CALLS = ("load", "taginfo", "settings", "config", "initapp", "openapp", "readapp", "writeapp", "update")
WORK_DONE = "appcrc"                            # the last log line of the app's work on a tag
FIRST_ID_BYTES, APP_AREA = 0x1D4, slice(0xDC, 0xDC + 0xD8)
APP_BYTES = b"\xD8" * 0xD8                      # what the app writes into the tag's app area
TAG_FOLDER, TAG_FILE = "shelf-q7w4", "q7w4.bin"  # short enough for a tag's name field (10 characters), so a leak there fits
LENS_NAMES = ["outer_right", "inner", "outer_left"]
STATUS_CODE = ("import json,sys;sys.path.insert(0,%r);from libazahar import live;"
               "print(json.dumps(live.attach(sys.argv[1]).call('status')))")


# ---- the app, its log and its waits ----
def camnfc(ctx) -> Tuple[Path, Path]:
    """The camera and NFC test app and its ELF, beside ``--app``."""
    app = ctx.app.with_name("testapp-camnfc.3dsx")
    for path in (app, app.with_suffix(".elf")):
        need(path.is_file(), f"{path.name} is not beside {ctx.app.name}: run `make testapp-camnfc`")
    return app, app.with_suffix(".elf")


def boot(ctx, name: str, control: Optional[str], **kwargs: Any):
    """An Emulator on the camera and NFC test app in a fresh folder out/<name>; ``control`` None: no SD seed (a state)."""
    from libazahar import Emulator
    app, elf = camnfc(ctx)
    workdir = ctx.out / name
    shutil.rmtree(workdir, ignore_errors=True)
    seed = gate_p16_a.seed(ctx.out, name, control) if control is not None else None
    return Emulator(app, workdir, sd_seed=seed, core=ctx.core, elf=elf, **kwargs)


def run_until(emu, ready: Callable[[], bool], what: str) -> None:
    """Run frame by frame until ``ready()``; CheckFailed with the app's last log line after CAP_FRAMES frames."""
    for _ in range(CAP_FRAMES):
        emu.run(1)
        if ready():
            return
    lines = gate_p16_a.log_text(emu).splitlines() or ["(the log is empty)"]
    raise CheckFailed(f"{what} did not happen in {CAP_FRAMES} frames; the app's last log line: {lines[-1]}")


def guest_nfc_state(emu) -> int:
    """The reader's state as the guest last read it, from its memory (after a load the log file may be the saver's)."""
    return gate_p16_a.read_state(emu)["nfc_state"]


# ---- 33, 34 the camera ----
def picture(first: int) -> Tuple[int, int, bytes]:
    """A 400x240 picture whose pixels all differ: ``first``, ``first`` + 1, ... times an odd number, modulo 2**24."""
    pixels = (((first + index) * 0x9E3779 & 0xFFFFFF).to_bytes(3, "big") for index in range(WIDTH * HEIGHT))
    return WIDTH, HEIGHT, b"".join(pixels)


PICTURE_A, PICTURE_B = 1, 1 + WIDTH * HEIGHT    # the two pictures share no pixel value


def picture_crc(first: int) -> int:
    """The guest's CRC for ``picture(first)``, from this side's own RGB565 conversion."""
    return gate_p16_c.crc(gate_p16_c.rgb565_bytes(*picture(first)))


def write_png(path: Path, image: Tuple[int, int, bytes]) -> Path:
    """An 8-bit RGB PNG file of ``(width, height, rgb bytes)``."""
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    width, height, rgb = image
    rows = b"".join(b"\0" + rgb[y * width * 3:(y + 1) * width * 3] for y in range(height))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))
    return path


def crcs_in_order(log: str) -> List[int]:
    """The CRCs of the log's captures, in order, a CRC equal to the one before it left out."""
    crcs = [row["crc"] for row in gate_p16_c.full_caps(log)]
    return [crc for index, crc in enumerate(crcs) if index == 0 or crc != crcs[index - 1]]


def check_camera_picture(ctx) -> str:
    """33. a PNG file as camera=: every capture's CRC is that of our own RGB565 conversion of it."""
    want = picture_crc(PICTURE_A)
    png = write_png(ctx.out / "picture-a.png", picture(PICTURE_A))
    with boot(ctx, "camera", CAMERA_CONTROL, camera=png) as emu:
        run_until(emu, lambda: len(gate_p16_c.full_caps(gate_p16_a.log_text(emu))) >= 3, "the third capture")
        rows = gate_p16_c.full_caps(gate_p16_a.log_text(emu))
    got = sorted({row["crc"] for row in rows})
    need(got == [want], f"guest crc {[f'{crc:08X}' for crc in got]}, want {want:08X}")
    ctx.p16["camera_crc"] = f"{want:08X}"
    return f"guest crc {want:08X} = our conversion's on {len(rows)} captures, first one included"


def check_camera_change(ctx) -> str:
    """34. run(300, camera=[(120, B)]) in two fresh boots: equal logs, picture A and then picture B."""
    want = [picture_crc(PICTURE_A), picture_crc(PICTURE_B)]
    logs = []
    for name in ("change-1", "change-2"):
        with boot(ctx, name, CAMERA_CONTROL, camera=picture(PICTURE_A)) as emu:
            emu.run(CHANGE_RUN, camera=[(CHANGE_FRAME, picture(PICTURE_B))])
            logs.append(gate_p16_a.log_text(emu))
    need(logs[0] == logs[1], f"the two logs differ: {len(logs[0].splitlines())} and {len(logs[1].splitlines())} lines")
    seen = crcs_in_order(logs[0])
    shown = [f"{crc:08X}" for crc in seen]
    need(seen == want, f"captures show {shown}, want {[f'{crc:08X}' for crc in want]}")
    ctx.p16["camera_change_crcs"] = shown
    return f"two equal logs of {len(logs[0].splitlines())} lines, captures show {' then '.join(shown)}"


# ---- 35, 36, 37 a tag ----
def tag_results(log: str) -> Dict[str, List[int]]:
    """The result codes the app logged for each call of its work on a tag (lines ``name N RESULT``)."""
    return {name: gate_p16_c.log_words(log, name) for name in TAG_CALLS}


def check_tag(ctx) -> str:
    """35. a tag file on the reader at boot: found, read and written by the guest, taken off, and the file is untouched."""
    from libazahar import make_test_tag
    path = ctx.out / "plain-tag.bin"
    tag = make_test_tag(path, serial=0x35000007)
    with boot(ctx, "tag", NFC_CONTROL, nfc=path) as emu:
        run_until(emu, lambda: WORK_DONE in gate_p16_a.log_text(emu), "the app's work on the tag")
        emu.run(5)
        after = emu.nfc_remove()
        run_until(emu, lambda: guest_nfc_state(emu) == gate_p16_c.REMOVED, "the guest seeing the tag leave")
        log = gate_p16_a.log_text(emu)
    results = tag_results(log)
    need(all(codes == [0] for codes in results.values()), f"result codes {results}, want one 0 each")
    serial = struct.unpack_from(">I", tag, FIRST_ID_BYTES)[0]
    need(gate_p16_c.log_words(log, "serial") == [serial], f"serial {gate_p16_c.log_words(log, 'serial')}, want {serial}")
    need(len(gate_p16_c.log_words(log, "flags")) == 1, "no flags line in the app's log")
    app_crcs = [int(line.split()[1]) for line in log.splitlines() if line.startswith(WORK_DONE + " ")]
    need(app_crcs == [zlib.crc32(APP_BYTES)], f"appcrc {app_crcs}, want {zlib.crc32(APP_BYTES)}")
    need(after != tag and after[APP_AREA] == APP_BYTES, "the returned tag does not carry the app's 0xD8 bytes")
    need(path.read_bytes() == tag, "the tag file was written")
    ctx.p16["nfc_results"] = {name: codes[0] for name, codes in results.items()}
    ctx.p16["nfc_appcrc"] = app_crcs[0]
    return f"serial {serial:08X} found, {len(results)} calls gave 0, appcrc {app_crcs[0]}, the file is unchanged"


class TagState(NamedTuple):
    """A state saved with a tag on the reader, after the app's work on it."""

    path: Path
    tag: bytes                  # the tag's bytes at the save
    tag_file: Path              # in a folder of its own, outside the work folder


@functools.lru_cache(maxsize=1)
def tag_state(ctx) -> TagState:
    """The state of checks 36 and 37, made once per run by whichever of them comes first."""
    from libazahar import make_test_tag
    folder = ctx.out / TAG_FOLDER
    folder.mkdir(exist_ok=True)
    tag_file = folder / TAG_FILE
    make_test_tag(tag_file, serial=0x36000007)
    path = ctx.out / "tag-on.state"
    with boot(ctx, "tag-saver", NFC_CONTROL, nfc=tag_file) as emu:
        run_until(emu, lambda: WORK_DONE in gate_p16_a.log_text(emu), "the app's work on the tag")
        emu.run(5)
        emu.save_state(path)
        return TagState(path, emu.nfc_read(), tag_file)


def check_tag_state(ctx) -> str:
    """36. a state with a tag on, loaded in a new folder: 400 frames later the guest still has it, then sees it leave."""
    saved = tag_state(ctx)
    with boot(ctx, "tag-loader", None, state=saved.path) as emu:
        emu.run(FRAMES_AFTER_LOAD)
        state, guest = emu.nfc_state(), guest_nfc_state(emu)
        need(state.tag_on and state.state == "mounted" and guest == gate_p16_c.MOUNTED,
             f"{FRAMES_AFTER_LOAD} frames after the load: {state}, the guest's state {guest}")
        need(emu.nfc_remove() == saved.tag, "the tag's bytes are not those at the save")
        run_until(emu, lambda: guest_nfc_state(emu) == gate_p16_c.REMOVED, "the guest seeing the tag leave")
    return f"mounted and byte-equal {FRAMES_AFTER_LOAD} frames after the load, then the guest saw it leave"


def check_state_has_no_path(ctx) -> str:
    """37. the unpacked state of check 36 holds the tag, but neither the tag file's name nor its folder's."""
    saved = tag_state(ctx)
    unpacked = inner(saved.path.read_bytes())
    need(b"lazpy-tag:" in unpacked, f"no lazpy-tag: in the {len(unpacked)} unpacked bytes")
    for secret in (saved.tag_file.name, saved.tag_file.parent.name):
        for coding in ("utf-8", "utf-16-le", "utf-16-be"):
            need(secret.encode(coding) not in unpacked, f"the state holds {secret!r} as {coding}")
    return f"lazpy-tag: is in the {len(unpacked)} unpacked bytes, {TAG_FILE!r} and {TAG_FOLDER!r} are not"


# ---- 38 the command line, in a live session ----
def live_status(live, name: str) -> Dict[str, Any]:
    """The session's ``status`` reply. The command line has no such verb, so a small process of its own asks for it."""
    done = subprocess.run([sys.executable, "-I", "-c", STATUS_CODE % str(live.ctx.base.REPO / "python"), name],
                          capture_output=True, text=True, timeout=120, env=live.env)
    need(done.returncode == 0, f"status exit {done.returncode}: {done.stderr[-400:]}")
    return json.loads(done.stdout)


def check_live_devices(ctx) -> str:
    """38. live start --camera, do, nfc place, status, nfc remove --out, stop: the guest shows the picture, the tag comes back."""
    from libazahar import make_test_tag
    app, elf = camnfc(ctx)
    live = ctx.base.Live(ctx)
    shutil.rmtree(live.root, ignore_errors=True)
    name, want = "e38", picture_crc(PICTURE_A)
    png = write_png(ctx.out / "live-picture.png", picture(PICTURE_A))
    tag_file, tag_out, log_copy = ctx.out / "live-tag.bin", ctx.out / "live-tag-out.bin", ctx.out / "live-log.txt"
    tag = make_test_tag(tag_file, serial=0x38000007)
    tag_out.unlink(missing_ok=True)

    def verb(*args: object) -> Dict[str, Any]:
        code, reply = live.run("live", *args)
        need(code == 0, f"live {args[0]} exit {code}: {reply}")
        return reply

    verb("start", name, app, "--elf", elf, "--sd-seed", gate_p16_a.seed(ctx.out, "live-camera", CAMERA_CONTROL),
         "--camera", png)
    running = True
    try:
        live.do(name, "wait 60")
        verb("nfc", name, "place", tag_file)
        status = live_status(live, name)
        verb("nfc", name, "remove", "--out", tag_out)
        verb("copy-sd", name, "camnfc/log.txt", log_copy)
        running = False
        verb("stop", name)
    finally:
        if running:                             # a failed step: end the session, but let that step's error out
            live.run("live", "stop", name)
    need(status["camera"] == LENS_NAMES, f"status camera {status['camera']}, want {LENS_NAMES}")
    need(bool(status["nfc"]) and status["nfc"]["tag_on"] is True, f"status nfc {status['nfc']}, want tag_on")
    seen = crcs_in_order(log_copy.read_text(encoding="utf-8"))
    need(seen == [want], f"captures show {[f'{crc:08X}' for crc in seen]}, want {want:08X}")
    need(tag_out.read_bytes() == tag, "the file from --out is not the tag that was placed")
    digest = hashlib.sha256(tag).hexdigest()[:12]
    return f"captures show {want:08X}, status has {len(LENS_NAMES)} lenses and the tag, --out gives the tag back (sha {digest})"


PHASE16_CHECKS: List[Tuple[str, Callable]] = [
    ("camera_picture", check_camera_picture),
    ("camera_change", check_camera_change),
    ("tag", check_tag),
    ("tag_state", check_tag_state),
    ("state_no_path", check_state_has_no_path),
    ("live_devices", check_live_devices),
]
