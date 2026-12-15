"""F10: live_ssh_check polls for the processes to go instead of looking once, the instant stop returns."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import live_ssh_check as lsc  # noqa: E402


class _Done:
    def __init__(self, stdout):
        self.stdout = stdout


def _check(monkeypatch, answers):
    """A Check whose fake ssh answers from ``answers`` (the last one repeats); returns (check, call list)."""
    calls = []

    def fake_run_ssh(config, parts):
        calls.append(parts)
        return _Done(answers[min(len(calls), len(answers)) - 1])

    monkeypatch.setattr(lsc.remote, "run_ssh", fake_run_ssh)
    monkeypatch.setattr(lsc.time, "sleep", lambda seconds: None)
    clock = iter(range(0, 10000))
    monkeypatch.setattr(lsc.time, "monotonic", lambda: float(next(clock)))
    return lsc.Check({}, Path(".")), calls


def test_running_twice_then_no_tasks_passes(monkeypatch):
    check, calls = _check(monkeypatch, ["PID 5 running", "PID 5 running", "No tasks are running"])
    assert check.wait_gone([5]) is True
    assert len(calls) == 3


def test_never_clearing_fails_after_the_bound(monkeypatch):
    check, calls = _check(monkeypatch, ["PID 5 running"])
    assert check.wait_gone([5], limit_s=15.0) is False
    assert 14 <= len(calls) <= 18
