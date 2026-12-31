import random

import pytest

from no_peek_poker.game import AI, HUMAN, IllegalMove, Match


def fresh(button=HUMAN, stacks=(1000, 1000), **kw):
    m = Match(rng=random.Random(3), **kw)
    m.stacks, m.button = list(stacks), button
    m.deal()
    return m


def test_button_posts_small_blind_and_acts_first_then_last():
    m = fresh()
    assert m.bets == [10, 20] and m.to_act == HUMAN
    m.act(HUMAN, "call")
    assert m.to_act == AI  # the big blind still has the option
    m.act(AI, "check")
    assert m.street == 1 and len(m.board) == 3 and m.to_act == AI and m.pot == 40


def test_min_raise_and_turn_order():
    m = fresh()
    assert m.legal() == {"fold": True, "call": 10, "raise_to": {"min": 40, "max": 1000}}
    with pytest.raises(IllegalMove):
        m.act(HUMAN, "raise", 39)
    with pytest.raises(IllegalMove):
        m.act(AI, "call")
    m.act(HUMAN, "raise", 100)
    assert m.legal()["raise_to"]["min"] == 180
    with pytest.raises(IllegalMove):
        m.act(AI, "check")


def test_uncalled_chips_come_back():
    m = fresh(stacks=(300, 1700))
    m.act(HUMAN, "call")
    m.act(AI, "all_in")
    m.act(HUMAN, "call")
    assert m.hand_over and m.shown and len(m.board) == 5
    assert sum(m.stacks) == 2000 and min(m.stacks) in (0, 300)


def test_short_blind_all_in():
    m = fresh(stacks=(1993, 7))  # the big blind cannot even cover the small one
    assert m.hand_over and sum(m.stacks) == 2000
    m = fresh(stacks=(1985, 15))
    assert m.to_act == HUMAN and m.legal() == {"fold": True, "call": 5}
    m.act(HUMAN, "call")
    assert m.hand_over and sum(m.stacks) == 2000


def test_other_cards_are_never_in_a_view_before_showdown():
    m = fresh()
    assert "opponent_cards" not in m.view(AI) and "opponent_cards" not in m.view(HUMAN)
    m.act(HUMAN, "fold")
    text = repr(m.view(AI))
    assert "opponent_cards" not in text and not any(card in text for card in m.holes[HUMAN])


def test_random_play_keeps_the_rules():
    rng = random.Random(1)
    hands, endings = 0, set()
    while hands < 6000:
        m = Match(rng=rng, hands_per_level=6)
        while not m.match_over and hands < 6000:
            m.deal()
            hands += 1
            steps = 0
            while not m.hand_over:
                steps += 1
                assert steps < 300
                seat = m.to_act
                assert m.stacks[seat] > 0
                assert not any(c in repr(m.view(seat)) for c in m.holes[1 - seat])
                moves = m.legal()
                pick = rng.choices(["passive", "raise", "all_in", "fold"], [6, 3, 0.4, 1])[0]
                if pick == "raise" and "raise_to" in moves:
                    low, high = moves["raise_to"]["min"], moves["raise_to"]["max"]
                    m.act(seat, "raise", min(high, low + rng.randrange(80)))
                elif pick == "all_in" and ("raise_to" in moves or "call" in moves):
                    m.act(seat, "all_in")
                elif pick == "fold" and "fold" in moves:
                    m.act(seat, "fold")
                else:
                    m.act(seat, "check" if "check" in moves else "call")
                assert sum(m.stacks) + m.pot + sum(m.bets) == 2000 and min(m.stacks) >= 0
            endings.add(m.result["how"])
    assert endings == {"fold", "showdown"}
