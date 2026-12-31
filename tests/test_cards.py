from no_peek_poker.cards import best_hand, deciding_kicker, describe, hand_name, made_hand


def b(text):
    return best_hand(text.split())


def test_every_category_beats_the_one_below():
    ladder = [
        "As Kd 9h 7c 4s 3d 2h", "As Ad 9h 7c 4s 3d 2h", "As Ad 9h 9c 4s 3d 2h", "As Ad Ah 7c 4s 3d 2h",
        "As 2d 3h 4c 5s Kd Qh", "2s 3d 4h 5c 6s Kd Qh", "As Js 9s 7s 4s 3d 2h", "As Ad Ah 7c 7s 3d 2h",
        "As Ad Ah Ac 7s 3d 2h", "As 2s 3s 4s 5s Kd Qh", "Ts Js Qs Ks As 3d 2h",
    ]
    ranks = [b(h) for h in ladder]
    assert ranks == sorted(ranks) and len(set(ranks)) == len(ranks)


def test_kickers_and_ties():
    assert b("As Ad Kh Qc 9s 3d 2h") > b("Ah Ac Kd Js 9c 3d 2h")
    assert b("Ks Kd 9h 9c 5s 5d Ah") == (2, 11, 7, 12)  # third pair is dropped, the ace is the kicker
    assert b("3s 3d 3h 2s 2d 2h Kc") == (6, 1, 0)  # two sets make a full house
    assert b("2c 3d Ts Jh Qs Kd Ah") == b("4c 5d Ts Jh Qs Kd Ah")  # both play the board


def test_names():
    assert hand_name(b("Ts Js Qs Ks As 3d 2h")) == "a royal flush"
    assert hand_name(b("As 2s 3s 4s 5s Kd Qh")) == "a straight flush"


def test_deciding_kicker():
    board = " 2s Qh Ks Kd 6h"
    assert deciding_kicker(b("Jc Qd" + board), b("Qs 8c" + board)) == "jack"
    assert deciding_kicker(b("Ac Ad" + board), b("Qs 8c" + board)) is None  # a better pair, not a kicker
    assert deciding_kicker(b("As 9s 2s 3s 4s Kd Qh"), b("Ks 9s 2s 3s 4s Kd Qh")) is None


def test_only_the_cards_that_make_the_hand_are_marked():
    def made(text):
        found = made_hand(text.split())
        return found["name"], set(found["cards"])

    assert made("Kc 6s Th 2s 7c 6h Qs") == ("a pair of sixes", {"6s", "6h"})
    assert made("Kc 6s Th Ks 7c 6h Qs") == ("two pair, kings and sixes", {"Kc", "Ks", "6s", "6h"})
    assert made("Ks 5c Th 2s 7c 6h Qs") == ("king high", {"Ks"})
    assert made("9c 9d 9h 2s 4c") == ("three nines", {"9c", "9d", "9h"})
    assert made("9c 9d 9h 9s 4c Ah") == ("four nines", {"9c", "9d", "9h", "9s"})
    assert made("Ah Ad Ac 8s 8c 2d 3d") == ("a full house, aces full of eights", {"Ah", "Ad", "Ac", "8s", "8c"})
    assert made("7d 8d 9c 2c 2h 6c Td") == ("a ten-high straight", {"7d", "8d", "9c", "6c", "Td"})
    assert made("Ah 2d 3h 4c 5s Kd Kh")[0] == "a five-high straight"
    assert made("Ah 9h 2h 4h Jh Kd Kc") == ("an ace-high flush", {"Ah", "9h", "2h", "4h", "Jh"})
    assert made("8h 7h 6h 5h 4h Ks Kd")[0] == "an eight-high straight flush"
    assert made("Ts Js Qs Ks As 3d 2h")[0] == "a royal flush"
    assert made("6s 6h") == ("a pair of sixes", {"6s", "6h"}) and made("2s Ah") == ("ace high", {"Ah"})
    assert describe(b("Kc 6s Th Ks 7c 6h Qs")).startswith("two pair")


def test_a_higher_top_card_is_not_called_a_kicker():
    board = " Qs 4c 6h 3c Ts"
    assert deciding_kicker(b("As 8d" + board), b("2h 9h" + board)) is None
    assert deciding_kicker(b("As 8d" + board), b("Ah 7h" + board)) == "8"
