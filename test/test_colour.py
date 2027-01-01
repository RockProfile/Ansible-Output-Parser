"""Regression tests for coloured terminal output."""
import pytest

from ansible_parser.logs import Logs
from ansible_parser.play import Play
from ansible_parser.tasks import Tasks

TASK = (
    "\x1b[1;37mTASK [Check service] ***\x1b[0m\n"
    "\x1b[32mok: [web]\x1b[0m\n"
    "\x1b[31mfatal: [\x1b[1mdb\x1b[0m]: FAILED! => [service] stopped | retry\x1b[m"
)
PLAY = (
    "\x1b[1mPLAY [Servers] ***\x1b[0m\n\n"
    f"{TASK}\n\n"
    "PLAY RECAP ***\n"
    "\x1b[38;5;196mdb\x1b[0m : ok=0 changed=0 unreachable=0 "
    "\x1b[31mfailed=1\x1b[0m skipped=0 rescued=0 ignored=0"
)


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_coloured_play(newline):
    """Strip styling before identifying sections, warnings and recap counters."""
    output = "\x1b[35m[WARNING]: check settings\x1b[0m\n\n" + PLAY
    play = Play(output.replace("\n", newline))
    assert play._warnings == ["check settings"]
    assert play._recap["db"]["failed"] == 1
    failures = play.failures()["Servers"]["Check service"]["fatal"]
    assert failures[0]["host"] == "db"
    assert failures[0]["failure_message"] == "FAILED! => [service] stopped | retry"


def test_coloured_task():
    """Handle a standalone task without removing literal bracketed text."""
    task = Tasks(TASK)
    assert task.name == "Check service"
    assert [result["host"] for result in task.results] == ["web", "db"]
    assert task.results[1]["failure_message"] == "FAILED! => [service] stopped | retry"


@pytest.mark.parametrize("continuation", ["", ' => {\n    "msg": "hello | world"\n}'])
def test_coloured_log(tmp_path, continuation):
    """Ansible prefixes each message, including multi-line ones, only once."""
    log = tmp_path / "ansible.log"
    prefix = "2024-04-16 12:00:00,000 p=42 u=test n=ansible | "
    output = "".join(prefix + line + "\n" for line in PLAY.splitlines() if line)
    log.write_text(output.replace("ok: [web]", "ok: [web]" + continuation))
    plays = Logs(str(log)).plays
    assert len(plays) == 1
    assert plays[0]._recap["db"]["failed"] == 1
    failure = plays[0].failures()["Servers"]["Check service"]["fatal"][0]
    assert failure["host"] == "db"
    assert failure["failure_message"] == "FAILED! => [service] stopped | retry"
