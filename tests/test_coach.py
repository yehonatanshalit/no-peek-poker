import json
import random

import pytest

from no_peek_poker import coach
from no_peek_poker.cards import DECK, best_five, best_hand, rank_five
from no_peek_poker.game import AI, HUMAN, IllegalMove
from no_peek_poker.table import EMOTES, Table


def play_out(table, rng=None):
    """Play until somebody is broke. Without rng both sides shove."""
    while not table.match.match_over:
        if table.match.hand_over:
            table.deal()
            continue
        seat, moves = table.match.to_act, table.match.legal()
        if rng is None or rng.random() < 0.1:
            table.act(seat, "all_in" if "raise_to" in moves or "call" in moves else "check")
        elif "fold" in moves and rng.random() < 0.25:
            table.act(seat, "fold")
        elif "raise_to" in moves and rng.random() < 0.3:
            table.act(seat, "raise", moves["raise_to"]["min"])
        else:
            table.act(seat, "check" if "check" in moves else "call")


def finished(seed=None):
    table = Table()
    table.start(1000, 10)
    play_out(table, seed and random.Random(seed))
    return table


def test_fast_rank_is_the_same_as_the_slow_one():
    rng = random.Random(4)
    for _ in range(4000):
        cards = rng.sample(DECK, 7)
        assert coach.fast_rank(cards) == best_hand(cards), cards
    for text in ("As 2s 3s 4s 5s Kd Qh", "Ts Js Qs Ks As 9s 8s", "2s 2d 2h 3s 3d 3h 9c", "9s 9d 9h 9c Ks Kd Kh"):
        assert coach.fast_rank(text.split()) == best_hand(text.split())


def test_best_five_makes_the_hand():
    cards = "As Ad Kh Qc 9s 3d 2h".split()
    assert rank_five(best_five(cards)) == best_hand(cards) and set(best_five(cards)) == {"As", "Ad", "Kh", "Qc", "9s"}


def test_equity_of_known_spots():
    assert abs(coach.equity(["As", "Ah"], [], ["Kd", "Kc"], samples=4000) - 0.82) < 0.03
    # One card to come against three kings: seven hearts that do not pair the board, and three more fours for a straight.
    assert coach.equity(["Ah", "5h"], ["Kh", "9h", "2c", "3d"], ["Ks", "Kd"]) == pytest.approx(10 / 44)
    assert coach.equity(["2c", "3d"], ["Ts", "Jh", "Qs", "Kd", "Ah"], ["4c", "5d"]) == 0.5


def test_all_in_odds_start_where_the_betting_stopped():
    holes, board = [["As", "Ah"], ["Kd", "Kc"]], ["2c", "7d", "9s", "Jh", "3c"]
    streets = [{"street": s, "board": board[:n]} for s, n in (("flop", 3), ("turn", 4), ("river", 5))]
    move = {"player": "ai", "action": "call", "street_total": 1}
    assert [o["cards"] for o in coach.all_in_odds(holes, board, [move, *streets])] == [0, 3, 4]
    assert [o["cards"] for o in coach.all_in_odds(holes, board, [move, *streets[:2], move, streets[2]])] == [4]
    assert coach.all_in_odds(holes, board, [move, *streets, move]) == []


def test_books_stay_sealed_until_the_match_is_over_and_the_human_opens_them():
    table = Table()
    table.start(1000, 10)
    human = table.match.holes[HUMAN]
    with pytest.raises(IllegalMove):
        table.open_books()
    table.act(table.match.to_act, "fold")
    with pytest.raises(IllegalMove):
        table.books()
    assert not any(f'"{c}"' in json.dumps(table.ai_view()) for c in human)
    play_out(table)
    with pytest.raises(IllegalMove):
        table.books()  # over, but nobody opened them
    table.ai_view()
    assert table.wait_for_ai_turn(0.01) is False
    table.open_books()
    assert table.wait_for_ai_turn(0.01) is True
    assert "review_match" in table.ai_view()["news"]
    assert table.wait_for_ai_turn(0.01) is False
    books = table.books()
    assert books["hands"][0]["cards"]["human"] == human
    table.rematch()
    with pytest.raises(IllegalMove):
        table.books()  # the new match is sealed again


def test_no_view_carries_the_other_hand_even_after_a_fold():
    table = Table()
    rng = random.Random(9)
    for _ in range(12):
        table.start(1000, 10)
        while not table.match.hand_over:
            ai_cards, human_cards = table.match.holes[AI], table.match.holes[HUMAN]
            assert not any(f'"{c}"' in json.dumps([table.human_view(), table.notebook()]) for c in ai_cards)
            assert not any(f'"{c}"' in json.dumps([table.ai_view(), table.seen_hands()]) for c in human_cards)
            moves = table.match.legal()
            table.act(table.match.to_act, "fold" if "fold" in moves and rng.random() < 0.6 else "check" if "check" in moves else "call")
        if table.match.result["how"] == "fold":
            assert not any(f'"{c}"' in json.dumps([table.human_view(), table.notebook()]) for c in table.match.holes[AI])
            assert not any(c in table.export() for c in table.match.holes[AI])
            assert not any(f'"{c}"' in json.dumps([table.ai_view(), table.seen_hands()]) for c in table.match.holes[HUMAN])


def test_review_numbers_add_up():
    for seed in range(1, 6):
        table = finished(seed)
        table.open_books()
        books = table.books()
        assert sum(h["net"]["human"] for h in books["hands"]) in (1000, -1000)
        for hand in books["hands"]:
            assert hand["net"]["human"] + hand["net"]["ai"] == 0
            assert sum(hand["won"].values()) == hand["result"]["pot"]
            for d in hand["decisions"]:
                assert 0 <= d["chance_vs_random"] <= 100 and d["pot"] + d["to_call"] <= 2000
                assert ("price" in d) == bool(d["to_call"])


def test_price_ignores_chips_that_cannot_be_called():
    table = Table()
    table.start(1000, 10)
    match = table.match
    match.button, match.hand, match.hand_over, match.stacks = AI, 0, True, [300, 1700]
    table.deal()
    table.act(AI, "all_in")
    table.act(HUMAN, "call")
    spot = table._books[-1]["decisions"][-1]
    assert (spot["pot"], spot["to_call"]) == (320, 280)


def test_an_uncalled_bet_was_never_in_the_pot():
    table = Table()
    table.start(1000, 10)
    match = table.match
    match.button, match.hand, match.hand_over, match.stacks = AI, 0, True, [1000, 1000]
    table.deal()
    table.act(AI, "all_in")
    table.act(HUMAN, "fold")
    assert match.result["pot"] == 40 and match.stacks == [980, 1020]


def test_rematch_keeps_the_score_and_wakes_the_ai():
    table = finished()
    assert sum(table.series.values()) == 1
    table.ai_view()
    table.rematch()
    assert table.wait_for_ai_turn(0.01) is True and "rematch" in table.ai_view()["news"]
    assert table.match.hand == 1 and sum(table.human_view()["series"].values()) == 1
    with pytest.raises(IllegalMove):
        table.rematch()


def test_exported_hands_balance():
    table = finished(3)
    text = table.export()
    assert text.count("PokerStars Hand #") == table.match.hand and "Dealt to You" in text
    for book in table._books:
        hand = coach.hand_text({**book, "id": 1}, "now")
        collected = sum(int(line.split(" collected ")[1].split()[0]) for line in hand.splitlines() if " collected " in line)
        assert collected == book["result"]["pot"]


def test_both_players_have_the_same_gestures():
    table = Table()
    table.start(1000, 10)
    table.match.to_act = HUMAN
    table.ai_view()
    table.say(HUMAN, "", "laugh")
    table.say(HUMAN, "", "not a gesture")
    assert table.wait_for_ai_turn(0.01) is True
    view = table.ai_view()
    assert view["human_emotes"] == ["laugh"] and "table_talk_from_human" not in view
    table.say(AI, "Nice hand.", "clap")
    assert table.human_view()["talk"][-1] == {"from": "ai", "text": "Nice hand.", "emote": "clap"}
    assert len(EMOTES) == len(set(EMOTES)) == 28


def test_the_table_notices_when_the_ai_walks_away(monkeypatch):
    table = Table()
    table.start(1000, 10)
    table.match.to_act = AI
    assert table.human_view()["ai_away"] is False
    monkeypatch.setattr("no_peek_poker.table.AWAY_SECONDS", -1)
    assert table.human_view()["ai_away"] is True


def test_thinking_time_starts_when_the_cards_are_on_the_screen():
    table = Table()
    table.start(1000, 10)
    table.match.to_act = HUMAN
    table._turn_began -= 3
    table.human_ready()
    assert table.human_view()["turn_seconds"] < 1
    table._turn_began -= 3
    table.human_ready()  # only once per turn, so nobody can hide a long think
    assert table.human_view()["turn_seconds"] >= 3


def test_the_screen_marks_the_pair_and_the_kicker_that_decided():
    table = Table()
    table.start(1000, 10)
    match = table.match
    match.button, match.hand, match.hand_over, match.stacks = HUMAN, 0, True, [1000, 1000]
    table.deal()
    match.holes = [["Qc", "3s"], ["3d", "5c"]]
    match._deck[4:9] = ["Ts", "2h", "3h", "Jh", "Kh"]
    assert table.human_view()["your_hand"] == {"name": "queen high", "cards": ["Qc"]}
    assert table.ai_view()["your_hand"] == "five high"
    table.act(HUMAN, "all_in")
    table.act(AI, "call")
    view = table.human_view()
    assert view["result"]["kicker"] == "queen" and set(view["best"]["human"]) == {"3s", "3h", "Qc"}
    assert set(view["best"]["ai"]) == {"3d", "3h"} and view["your_hand"] is None
