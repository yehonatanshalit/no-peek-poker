"""The lessons are only as good as their facts, so the engine checks every one of them."""
import json
import re

import pytest

from no_peek_poker.cards import best_hand, made_hand, rank_five, why, winning_cards
from no_peek_poker.coach import equity
from no_peek_poker.game import AI, HUMAN, IllegalMove
from no_peek_poker.lessons import LESSONS, MAX_LINE, School, check_words, lines
from no_peek_poker.table import Table

STEPS = [(n, i, s) for n, lesson in enumerate(LESSONS, 1) for i, s in enumerate(lesson["steps"])]


def test_every_practice_hand_is_a_legal_deal():
    for n, i, s in STEPS:
        cards = s["you"] + s["ai"] + s["board"]
        assert len(cards) == len(set(cards)), (n, i)
        assert len(s["you"]) in (0, 2) and len(s["ai"]) in (0, 2) and len(s["board"]) in (0, 3, 4, 5)
        if s["picks"]:
            assert any(p["right"] for p in s["picks"]) and not all(p["right"] for p in s["picks"])


def test_who_wins_questions_agree_with_the_engine():
    asked = 0
    for n, i, s in STEPS:
        labels = {p["label"]: p["right"] for p in s["picks"]}
        if "You win" in labels:
            asked += 1
            me, it = best_hand(s["you"] + s["board"]), best_hand(s["ai"] + s["board"])
            assert labels["You win"] is (me > it) and labels["Your AI wins"] is (it > me), (n, i)
    assert asked == 5


def test_prices_and_chances_in_the_texts_are_right():
    prices = 0
    for n, i, s in STEPS:
        if s["odds"]:
            share = equity(s["you"], s["board"], s["ai"])
            assert s["odds"] == (round(share * 100), 100 - round(share * 100)) and f"{s['odds'][0]}%" in s["text"], (n, i)
        call = s["bets"][1] - s["bets"][0]
        if n == 4 and call > 0:
            prices += 1
            need = call / (s["pot"] + sum(s["bets"]) + call)
            assert f"{round(need * 100)}%" in s["text"], (n, i)
            right = {p["label"]: p["right"] for p in s["picks"]}
            chance = s["odds"][0] / 100 if s["odds"] else .5
            assert right == {"Fold": chance < need, "Call": chance > need}
    assert prices == 3
    size = next(s for n, _, s in STEPS if n == 5 and "900" in s["text"])
    assert f"{round(60 / 160 * 100)}%" in size["picks"][0]["why"] and "90%" in size["picks"][0]["why"]


def test_bluffs_in_the_lessons_are_real_bluffs():
    first, second, _, value = LESSONS[4]["steps"]
    for s in (first, second):
        assert best_hand(s["you"] + s["board"]) < best_hand(s["ai"] + s["board"])
    assert best_hand(second["ai"] + second["board"])[0] == 3
    assert (best_hand(value["you"] + value["board"])[0], best_hand(value["ai"] + value["board"])[0]) == (2, 1)
    assert best_hand(value["you"] + value["board"]) > best_hand(value["ai"] + value["board"])


def test_the_right_answer_is_not_sent_before_it_is_found():
    school = School()
    for n, lesson in enumerate(LESSONS, 1):
        school.open(n)
        for i, s in enumerate(lesson["steps"]):
            view = school.view()
            if s["picks"]:
                assert "right" not in json.dumps(view["picks"]) and "why" not in view and "winner" not in view
                assert ("made" in view) == bool(s["you"] and not s["quiz"])
                wrong = next(k for k, p in enumerate(s["picks"]) if not p["right"])
                assert school.next(i) is False and school.at == i  # no skipping
                assert school.answer(i, wrong) is False and school.view()["why"] == s["picks"][wrong]["why"]
                assert school.answer(i, wrong) is None  # the same click twice
                assert school.answer(i, next(k for k, p in enumerate(s["picks"]) if p["right"])) is True
            assert school.next(i) is (i == len(lesson["steps"]) - 1)
            assert school.next(i) is False  # a late double click never skips a step
        assert school.over and school.finished == set(range(1, n + 1))


def test_a_translation_must_keep_every_line_and_number():
    source = lines(4)
    assert all(len(x) <= MAX_LINE for n in range(1, 7) for x in lines(n))
    done = check_words(4, ["שורה " + " ".join(re.findall(r"\d+", x)) for x in source])
    school = School("Hebrew")
    assert school.view()["waiting_for_words"] and school.next_untranslated() == 1
    school.open(4)
    school.words[4] = done
    view = school.view()
    assert not view["waiting_for_words"] and view["text"].startswith("שורה") and view["common"]["next"].startswith("שורה")
    assert school.next_untranslated() == 5
    with pytest.raises(ValueError, match="lines"):
        check_words(4, source[:-1])
    with pytest.raises(ValueError, match="number"):
        check_words(4, [x.replace("33", "34") for x in source])
    assert check_words(4, [x.translate({ord("0") + d: 0x660 + d for d in range(10)}) for x in source])  # Arabic digits are digits


def test_a_lesson_pauses_the_match_and_tells_the_ai_nothing_about_it():
    table = Table()
    table.start(1000, 10)
    holes = [list(h) for h in table.match.holes]
    before, clock = table.match.view(HUMAN), table._turn_began
    table.teach(1, by_human=True)
    assert table.wait_for_ai_turn(0.01) is True
    school_cards = {c for s in LESSONS[0]["steps"] for c in s["you"] + s["ai"] + s["board"]}
    page, view = json.dumps(table.human_view()), json.dumps(table.ai_view())
    for card in set(holes[HUMAN] + holes[AI]) - school_cards:
        assert f'"{card}"' not in page and f'"{card}"' not in view
    assert "stacks" not in view and "your_cards" not in view
    for blocked in (lambda: table.act(table.match.to_act, "call"), table.deal, lambda: table.show(AI)):
        with pytest.raises(IllegalMove):
            blocked()
    assert table.wait_for_ai_turn(0.01) is False
    table.say(HUMAN, "what is a kicker?")
    assert table.wait_for_ai_turn(0.01) and table.ai_view()["table_talk_from_human"] == ["what is a kicker?"]
    table.lesson_step("next", 0)
    table.lesson_step("next", 1)
    table.lesson_step("answer", 2, 0)
    assert "wrong" in table.ai_view()["news"]
    table.lesson_step("play")
    after = table.match.view(HUMAN)
    assert after == before and table.match.holes == holes and table._turn_began >= clock
    assert "news" in table.ai_view() and "opponent_is_new" not in table.ai_view()
    table.teach(2, by_human=True)  # progress and place are kept, the match still waits
    assert table.human_view()["lesson"]["number"] == 2 and table.human_view()["lesson"]["match_waits"]


def test_from_the_lessons_into_a_first_real_match():
    table = Table()
    with pytest.raises(IllegalMove):
        table.lesson_step("next")
    table.teach(1, "Hebrew")
    todo = table.ai_view()["translate"]
    assert todo["lesson"] == 1 and table.wait_for_ai_turn(0.01) is False  # asked once, no busy loop
    table.lesson_words(1, todo["lines"])
    assert table.ai_view()["translate"]["lesson"] == 2
    table.lesson_step("play")
    view = table.ai_view()
    assert table.match.hand == 1 and "opponent_is_new" in view and "started a real match" in view["news"]
    assert table.human_view()["lessons"]["finished"] == []


def test_nobody_is_pushed_into_lessons():
    table = Table()
    table.start(1000, 10)
    assert "lesson" not in table.human_view() and "opponent_is_new" not in table.ai_view()


@pytest.mark.parametrize("mine, theirs, board, start", [
    ("9c 9d", "Kc 4d", "8s 8c Kh 8h 9s", "Three nines beat three eights."),
    ("Ks 9d", "Qs 9h", "Kd 9c Qd 2s 3h", "The higher pair is compared first: kings over queens."),
    ("Ks 6d", "Kc 5h", "Kd 6c 5d 2s 9h", "The higher pairs are equal, so the second pair decides: sixes over fives."),
    ("Ah 2h", "Kh Qh", "9h 7h 3h 2s 4d", "Two flushes: the highest card that differs decides, ace over king."),
    ("Kc 4d", "Qc 4s", "8s 8c 8h Kh Qd", "The threes are equal, so the pair decides: kings over queens."),
])
def test_why_a_hand_won(mine, theirs, board, start):
    a, b = [best_hand((x + " " + board).split()) for x in (mine, theirs)]
    assert a > b and why(a, b).startswith(start)


def test_the_kicker_is_lit_and_different_hands_need_no_reason():
    board = "Ad Jh 7c 4s 2h".split()
    assert set(winning_cards(["Ac", "Kc"] + board, ["Ah", "8s"] + board)) == {"Ac", "Ad", "Kc"}
    assert why(rank_five("Ah Kh 9h 5h 2h".split()), rank_five("9s 8d 7c 6h 5d".split())) is None
    assert made_hand(["Ac", "Kc"] + board)["name"] == "a pair of aces"
