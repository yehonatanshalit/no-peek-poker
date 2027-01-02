import json
import os
import subprocess
import sys

import pytest

from no_peek_poker.table import EMOTES


@pytest.fixture
def shell(tmp_path):
    state = tmp_path / "state.json"
    env = {**os.environ, "PYTHONPATH": "src", "NO_PEEK_STATE": str(state), "NO_PEEK_NO_BROWSER": "1", "NO_PEEK_WAIT_SECONDS": "0.2"}

    def run(*args, ok=True):
        done = subprocess.run([sys.executable, "-m", "no_peek_poker", *args], env=env, capture_output=True, timeout=120)
        assert (done.returncode == 0) is ok, done.stderr.decode()
        text = done.stdout.decode() if ok else done.stderr.decode()
        try:
            return json.loads(text.strip().splitlines()[-1])
        except ValueError:
            return text

    yield run, state
    if state.exists():
        run("stop")


def test_an_ai_with_a_shell_can_play_without_mcp(shell):
    run, state = shell
    assert "No table is open" in run("wait", ok=False)
    view = run("play")
    assert view["hand"] == 1 and "opponent_cards" not in view
    first = ("act", "call") if view["to_act"] == "ai" else ("react",)
    quiet = run(*first, "--say", "שלום, בהצלחה", "--emote", "wave")
    assert quiet["still_waiting"] and len(str(quiet)) < 200  # nothing happened, so little to read
    assert run("look")["to_act"] == "human"
    assert "not your turn" in run("act", "call", ok=False)
    assert run("look_at_table")["your_cards"] == view["your_cards"]
    assert run("play", "--stack", "500")["stacks"]["ai"] <= 500  # the same table, a new match
    kept = json.loads(state.read_text())
    assert set(kept) == {"port", "key"}  # nothing about the game is on the disk
    assert "closed" in run("stop")
    assert "No table is open" in run("look", ok=False)


def test_lessons_from_the_shell(shell, tmp_path):
    run, _ = shell
    view = run("learn", "--language", "Hebrew")
    words = tmp_path / "words.json"
    words.write_text(json.dumps(["שורה " + x for x in view["translate"]["lines"]], ensure_ascii=False), encoding="utf-8-sig")
    assert run("words", "1", "--file", str(words))["translate"]["lesson"] == 2


def test_the_guide_names_every_gesture_and_the_rules():
    env = {**os.environ, "PYTHONPATH": "src"}
    text = subprocess.run([sys.executable, "-m", "no_peek_poker", "guide"], env=env, capture_output=True, timeout=30).stdout.decode()
    assert all(e in text for e in EMOTES) and "Every command starts with: " in text and "Never try to learn the human's cards" in text
