"""Drive the test app with steps and keep a big file outside a state. Run from the repo root:
python examples/steps_and_states.py"""
import shutil
import sys
from pathlib import Path

from libazahar import Emulator

app = sys.argv[1] if len(sys.argv) > 1 else "build/testapp.3dsx"
folder = Path("runs/steps_and_states")
shutil.rmtree(folder, ignore_errors=True)
folder.mkdir(parents=True)
game = folder / "game.bin"
game.write_bytes(b"made-up game data\n" * 60000)       # stands for your big game file
state = folder / "states" / "menu"
with Emulator(app, folder / "work", sd_links=[(game, "game/data.bin")]) as emu:
    result = emu.do("wait 90; press A 5; shot")
    emu.save_state(state, leave_links_out=True)
    emu.do("hold UP 10; wait 5")
    emu.load_state(state)
    linked = emu.sd / "game/data.bin"
    put_back = linked.is_file() and linked.read_bytes() == game.read_bytes()
if result.stopped_by != "frames" or len(result.shots) != 1:
    sys.exit(f"steps_and_states failed: stopped by {result.stopped_by}, {len(result.shots)} shots")
if not Path(f"{state}.links").is_file() or (Path(f"{state}.sd") / "game/data.bin").exists():
    sys.exit("steps_and_states failed: the linked file is in the state")
if not put_back:
    sys.exit("steps_and_states failed: the load did not put the linked file back")
print("steps_and_states ok")
