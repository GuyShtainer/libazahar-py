"""Phase 16 end-to-end checks 33 to 40 (docs/briefs/p16-e.md): camera, NFC tags and local wireless, each as a user meets them.

tests/p11_e2e.py imports this module and appends ``PHASE16_CHECKS`` to its list. A check takes the shared ``Context`` (as in
tests/p13_e2e_checks.py; ``ctx.p16`` collects the values that must repeat, tests/data/p16-golden.json) and returns the
numbers for the PASS line or raises ``CheckFailed``. The guests are ``testapp-camnfc`` (33 to 38) and ``testapp-uds`` (39, 40),
taken from beside ``--app``. Tags are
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
from typing import Any, Callable, Dict, List, NamedTuple, Optional, Sequence, Tuple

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
UDS_WORDS = ("magic size frame opened_at role stage status reason node_id nodes node_mask joins sent bad pull_max f_linked "
             "f_first_data f_lost lost_status lost_reason rc_init rc_last opt_quit opt_eject opt_flood opt_bad").split()
UDS_PEER = "first last count missing crc".split()
UDS_LAYOUT = struct.Struct("<41I")              # testapp-uds's g_uds: UDS_WORDS, then UDS_PEER for each of 3 node ids
UDS_MAGIC, UDS_DATA = 0x4C5A5531, 4             # g_uds.magic, and g_uds.stage once packets of another copy came in
ROLES = ("host", "join")
OPEN_AT, LINK_FRAMES = 60, 900                  # A is pressed at frame 60: the app reads uds/role.txt and opens wireless
LEAST_HEARD, FRAMES_ALONE = 100, 60
STATUS_CODE = ("import json,sys;sys.path.insert(0,%r);from libazahar import live;"
               "print(json.dumps(live.attach(sys.argv[1]).call('status')))")


# ---- the apps, their logs and their waits ----
def beside(ctx, name: str) -> Tuple[Path, Path]:
    """The test app ``name`` and its ELF, beside ``--app``."""
    app = ctx.app.with_name(f"{name}.3dsx")
    for path in (app, app.with_suffix(".elf")):
        need(path.is_file(), f"{path.name} is not beside {ctx.app.name}: run `make {name}`")
    return app, app.with_suffix(".elf")


def camnfc(ctx) -> Tuple[Path, Path]:
    """The camera and NFC test app and its ELF."""
    return beside(ctx, "testapp-camnfc")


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


# ---- 39, 40 two copies with local wireless ----
def uds_state(emu) -> Dict[str, Any]:
    """testapp-uds's ``g_uds``: its words by name, and ``peer`` as one dict per node id minus 1."""
    words = UDS_LAYOUT.unpack(emu.memory.read("g_uds", UDS_LAYOUT.size))
    state: Dict[str, Any] = dict(zip(UDS_WORDS, words))
    need((state["magic"], state["size"]) == (UDS_MAGIC, UDS_LAYOUT.size), f"g_uds magic, size {words[:2]}; {uds_last(emu)}")
    state["peer"] = [dict(zip(UDS_PEER, words[at:at + 5])) for at in range(len(UDS_WORDS), len(words), 5)]
    return state


def uds_last(emu) -> str:
    """For an error text: the last line of testapp-uds's log."""
    path = emu.sd / "uds" / "log.txt"
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines() if path.is_file() else []
    return f"the app's last log line: {lines[-1] if lines else '(the log is empty)'}"


def uds_folders(ctx, name: str) -> Tuple[List[Path], List[Dict[str, Path]]]:
    """Fresh work folders out/<name>-<role> for a host and a joiner, and each one's SD seed with its uds/role.txt."""
    folders, each = [], []
    for role in ROLES:
        folder, seed = ctx.out / f"{name}-{role}", ctx.out / f"{name}-{role}-seed"
        for path in (folder, seed):
            shutil.rmtree(path, ignore_errors=True)
        (seed / "uds").mkdir(parents=True)
        (seed / "uds" / "role.txt").write_text(role, encoding="utf-8")
        folders.append(folder)
        each.append({"sd_seed": seed})
    return folders, each


def open_wireless(copies) -> Dict[Any, List[Tuple[int, Any]]]:
    """Inputs that press A on every copy at frame OPEN_AT, so that the apps open local wireless."""
    from libazahar import Buttons
    return {emu: [(OPEN_AT, Buttons.A), (OPEN_AT + 5, 0)] for emu in copies}


class Session(NamedTuple):
    """One run of two linked copies from boot."""

    packets: Tuple[Tuple[int, int, bytes], ...]     # (frame, copy, bytes), in delivery order
    states: List[Dict[str, Any]]                    # g_uds of the host and of the joiner at the end
    lasts: List[str]                                # their last log lines, for error texts


def wireless_session(ctx, name: str) -> Session:
    """``Wireless.open`` on testapp-uds, host and join, step 1, LINK_FRAMES frames."""
    from libazahar.wireless import Wireless
    app, elf = beside(ctx, "testapp-uds")
    folders, each = uds_folders(ctx, name)
    with Wireless.open(app, folders, each=each, step=1, core=ctx.core, elf=elf) as link:
        result = link.run(LINK_FRAMES, inputs=open_wireless(link.copies))
        states = [uds_state(emu) for emu in link.copies]
        lasts = [uds_last(emu) for emu in link.copies]
    need((result.frames, result.stopped_by) == (LINK_FRAMES, "frames"),
         f"{result.frames} frames, stopped by {result.stopped_by} of copy {result.stopped}; {lasts}")
    return Session(result.packets, states, lasts)


def packets_sha(packets: Sequence[Tuple[int, int, bytes]]) -> str:
    """sha256 over every packet's (frame, copy, bytes), the length written too so that no two lists give the same bytes."""
    digest = hashlib.sha256()
    for frame, copy, raw in packets:
        digest.update(struct.pack("<III", frame, copy, len(raw)) + raw)
    return digest.hexdigest()


def check_wireless_pair(ctx) -> str:
    """39. host and joiner take each other's packets with none missing or wrong, and a second run has the same packets."""
    runs = [wireless_session(ctx, f"pair-{number}") for number in (1, 2)]
    heard: List[List[int]] = []
    for run in runs:
        # node 1 is the host, node 2 the joiner: each reads what it took of the other one
        peers = [run.states[0]["peer"][1], run.states[1]["peer"][0]]
        seen = [f"{role}: stage {state['stage']}, heard {peer['count']}, missing {peer['missing']}, bad {state['bad']}, {last}"
                for role, state, peer, last in zip(ROLES, run.states, peers, run.lasts)]
        need(all(state["stage"] == UDS_DATA and state["bad"] == 0 for state in run.states)
             and all(peer["count"] >= LEAST_HEARD and peer["missing"] == 0 for peer in peers),
             f"want stage {UDS_DATA}, {LEAST_HEARD} or more heard, missing 0, bad 0 - {'; '.join(seen)}")
        heard.append([peer["count"] for peer in peers])
    shas = [packets_sha(run.packets) for run in runs]
    need(shas[0] == shas[1], f"the two runs differ: {len(runs[0].packets)} and {len(runs[1].packets)} packets, "
                             f"sha {shas[0][:12]} and {shas[1][:12]}")
    ctx.p16["net_packets"] = shas[0]
    ctx.p16["net_counts"] = {"packets": len(runs[0].packets), "host_heard": heard[0][0], "join_heard": heard[0][1]}
    return (f"host heard {heard[0][0]} and join {heard[0][1]} with missing 0, bad 0; {len(runs[0].packets)} packets, "
            f"sha {shas[0][:12]} in both runs")


def clear_state(path: Path) -> None:
    """Delete an earlier run's state at ``path``: the file, its ``.meta`` and its ``.sd`` folder."""
    path.unlink(missing_ok=True)
    Path(f"{path}.meta").unlink(missing_ok=True)
    shutil.rmtree(f"{path}.sd", ignore_errors=True)


def check_after_wireless(ctx) -> str:
    """40. no save while linked; after close() copy 0 saves, and the state runs on in a new folder."""
    from libazahar import Emulator, StateError
    from libazahar.wireless import Wireless
    app, elf = beside(ctx, "testapp-uds")
    folders, each = uds_folders(ctx, "after")
    path, loader = ctx.out / "after-wireless.state", ctx.out / "after-loader"
    clear_state(path)
    shutil.rmtree(loader, ignore_errors=True)
    with Emulator(app, folders[0], core=ctx.core, elf=elf, **each[0]) as host, \
            Emulator(app, folders[1], core=ctx.core, elf=elf, **each[1]) as join:
        with Wireless([host, join]) as link:
            link.run(OPEN_AT + 10, inputs=open_wireless(link.copies))
            for _ in range(CAP_FRAMES):
                if all(uds_state(emu)["stage"] == UDS_DATA for emu in link.copies):
                    break
                link.run(1)
            else:
                raise CheckFailed(f"the two copies did not hear each other in {CAP_FRAMES} frames; "
                                  f"{[uds_last(emu) for emu in link.copies]}")
            try:
                host.save_state(path)
            except StateError:
                pass
            else:
                raise CheckFailed("a linked copy could save a state")
            left = sorted(file.name for file in ctx.out.glob(f"{path.name}*"))
            need(not left, f"the refused save left {left}")
        host.save_state(path)
        turns = uds_state(host)["frame"]
    need(path.is_file(), "no state file after close()")
    size = path.stat().st_size
    with Emulator(app, loader, core=ctx.core, elf=elf, state=path) as emu:
        result = emu.run(FRAMES_ALONE)
        now, last = uds_state(emu)["frame"], uds_last(emu)
    need(result.stopped_by == "frames" and now > turns,
         f"after the load: stopped by {result.stopped_by}, the app at turn {now}, at the save {turns}; {last}")
    return (f"the linked save was refused with no file; after close() a state of {size} bytes, loaded in a new folder, "
            f"ran {FRAMES_ALONE} frames (app turn {turns} to {now})")


PHASE16_CHECKS: List[Tuple[str, Callable]] = [
    ("camera_picture", check_camera_picture),
    ("camera_change", check_camera_change),
    ("tag", check_tag),
    ("tag_state", check_tag_state),
    ("state_no_path", check_state_has_no_path),
    ("live_devices", check_live_devices),
    ("wireless_pair", check_wireless_pair),
    ("after_wireless", check_after_wireless),
]
