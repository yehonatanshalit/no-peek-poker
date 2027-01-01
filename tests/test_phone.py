"""The phone page has its own copy of the rules. It must agree with the Python engine, and be built from today's files."""
import importlib.util
import json
import random
import shutil
import subprocess
from pathlib import Path

import pytest

from no_peek_poker.cards import made_hand, winning_cards
from no_peek_poker.game import IllegalMove, Match

ROOT = Path(__file__).resolve().parent.parent


def _games(hands: int) -> list[dict]:
    rng, games, played = random.Random(7), [], 0
    while played < hands:
        stack, small = rng.choice([(1000, 10), (200, 10), (333, 7), (45, 10)])
        match = Match(stack, small, rng=rng)
        steps: list[dict] = []
        games.append({"stack": stack, "small": small, "button": match.button, "steps": steps})
        while not match.match_over and match.hand < 60:
            match.deal()
            played += 1
            steps.append({"deck": list(match._deck), "views": [match.view(0), match.view(1)]})
            while not match.hand_over:
                seat, limits = match.to_act, match.legal().get("raise_to", {"min": 5, "max": 50})
                action = rng.choice(["fold", "check", "check", "check", "call", "call", "call", "raise", "raise", "all_in", "bet"])
                amount = rng.choice([limits["min"], limits["max"], rng.randint(0, limits["max"] + 5)])
                error = None
                try:
                    match.act(seat, action, amount)
                except IllegalMove as e:
                    error = str(e)
                step = {"seat": seat, "action": action, "amount": amount, "error": error, "views": [match.view(0), match.view(1)]}
                cards = [hole + match.board for hole in match.holes]
                if not match.hand_over or match.result["how"] == "showdown":
                    step["made"] = [made_hand(c) for c in cards]
                if match.hand_over and match.result["how"] == "showdown" and match.result["winner"] != "tie":
                    winner = int(match.result["winner"] == "ai")
                    step["winning"] = winning_cards(cards[winner], cards[1 - winner])
                steps.append(step)
    return games


@pytest.mark.skipif(shutil.which("node") is None, reason="needs Node")
def test_the_page_plays_by_the_same_rules():
    games = _games(400)
    run = subprocess.run(["node", str(ROOT / "tests/phone/compare.js")], input=json.dumps(games), capture_output=True, text=True,
                         encoding="utf-8", timeout=120)
    assert run.returncode == 0, run.stderr[-3000:]
    assert int(run.stdout) == sum(len(g["steps"]) for g in games)


def test_the_page_is_up_to_date():
    spec = importlib.util.spec_from_file_location("build_phone", ROOT / "packaging/build_phone.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.OUT.read_text(encoding="utf-8") == module.build(), "Run: uv run python packaging/build_phone.py"
