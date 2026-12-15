"""``python -m libazahar info``: the command line over libazahar.title. Fast, no emulator."""
import json

from libazahar import _cli
from test_title import make_3dsx


def test_info_command_text_and_json(tmp_path, capsys):
    app = tmp_path / "a.3dsx"
    app.write_bytes(make_3dsx())
    assert _cli.main(["info", str(app)]) == 0
    assert "short_title: lazpy test app" in capsys.readouterr().out
    assert _cli.main(["info", str(app), "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["ok"] is True and data["title"]["short_title"] == "lazpy test app"


def test_info_command_errors_exit_2(tmp_path, capsys):
    assert _cli.main(["info", str(tmp_path / "missing.3dsx")]) == 2
    assert "ArgumentError" in capsys.readouterr().err
    bad = tmp_path / "b.3dsx"
    bad.write_bytes(b"nope" * 100)
    assert _cli.main(["info", str(bad), "--json"]) == 2
    data = json.loads(capsys.readouterr().out)
    assert data["ok"] is False and data["exit_code"] == 2
