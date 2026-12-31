"""Cards and seven-card hand ranking. A card is two characters: rank + suit, e.g. "Ah", "Td"."""
from __future__ import annotations

from collections import Counter
from itertools import combinations

RANKS = "23456789TJQKA"
SUITS = "shdc"
DECK = [r + s for r in RANKS for s in SUITS]
HAND_NAMES = [
    "high card", "a pair", "two pair", "three of a kind", "a straight",
    "a flush", "a full house", "four of a kind", "a straight flush",
]
WHEEL = [12, 3, 2, 1, 0]  # A-5-4-3-2, the ace plays low


def rank_five(cards) -> tuple:
    """A tuple that compares correctly between any two five-card hands."""
    values = sorted((RANKS.index(c[0]) for c in cards), reverse=True)
    count = Counter(values)
    groups = sorted(count, key=lambda v: (count[v], v), reverse=True)
    shape = sorted(count.values(), reverse=True)
    flush = len({c[1] for c in cards}) == 1
    straight = None
    if len(count) == 5:
        if values[0] - values[4] == 4:
            straight = values[0]
        elif values == WHEEL:
            straight = 3
    if flush and straight is not None:
        return (8, straight)
    if shape[0] == 4:
        return (7, *groups)
    if shape == [3, 2]:
        return (6, *groups)
    if flush:
        return (5, *values)
    if straight is not None:
        return (4, straight)
    if shape[0] == 3:
        return (3, *groups)
    if shape[:2] == [2, 2]:
        return (2, *groups)
    if shape[0] == 2:
        return (1, *groups)
    return (0, *values)


def best_hand(cards) -> tuple:
    return max(rank_five(five) for five in combinations(cards, 5))


def best_five(cards) -> list[str]:
    """The five cards that make the hand."""
    return list(max(combinations(cards, 5), key=rank_five))


def hand_name(rank: tuple) -> str:
    return "a royal flush" if rank == (8, 12) else HAND_NAMES[rank[0]]


WORDS = ("two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "jack", "queen", "king", "ace")
MADE = {0: 1, 1: 2, 2: 4, 3: 3, 7: 4}  # how many cards make the hand; the rest are kickers


def describe(rank: tuple) -> str:
    """The hand in words a beginner understands, e.g. "a pair of sixes"."""
    one = [WORDS[v] for v in rank[1:]]
    many = [_many(v) for v in rank[1:]]
    article = "an" if one[0] in ("ace", "eight") else "a"
    return {
        0: f"{one[0]} high", 1: f"a pair of {many[0]}", 2: f"two pair, {many[0]} and {many[min(1, len(many) - 1)]}",
        3: f"three {many[0]}", 4: f"{article} {one[0]}-high straight", 5: f"{article} {one[0]}-high flush",
        6: f"a full house, {many[0]} full of {many[min(1, len(many) - 1)]}", 7: f"four {many[0]}",
        8: "a royal flush" if rank == (8, 12) else f"{article} {one[0]}-high straight flush",
    }[rank[0]]


def made_hand(cards) -> dict:
    """What these cards make right now, and only the cards that make it. Works from two cards up."""
    if len(cards) < 5:
        high, low = sorted(cards, key=lambda c: RANKS.index(c[0]), reverse=True)[:2]
        rank = (1 if high[0] == low[0] else 0, RANKS.index(high[0]))
        return {"name": describe(rank), "cards": [high, low] if rank[0] else [high]}
    five = best_five(cards)
    rank = rank_five(five)
    if rank[0] not in MADE:
        return {"name": describe(rank), "cards": five}
    values = rank[1:3] if rank[0] == 2 else rank[1:2]
    made = [c for c in five if RANKS.index(c[0]) in values]
    return {"name": describe(rank), "cards": made[:MADE[rank[0]]]}


def winning_cards(winner, loser) -> list[str]:
    """The cards that make the winning hand, plus the one side card that settled it, if one did."""
    lit = made_hand(winner)["cards"]
    if kicker := deciding_kicker(best_hand(winner), best_hand(loser)):
        lit += [c for c in best_five(winner) if FACE.get(c[0], c[0]) == kicker and c not in lit][:1]
    return lit


def why(winner: tuple, loser: tuple) -> str | None:
    """One sentence for two hands of the same kind that no kicker settled: which part was compared first."""
    if winner[0] != loser[0]:
        return None
    w, l = winner[1], loser[1]
    if winner[0] == 6:
        if w != l:
            return f"Three {_many(w)} beat three {_many(l)}. The pair counts only when the threes are equal."
        return f"The threes are equal, so the pair decides: {_many(winner[2])} over {_many(loser[2])}."
    if winner[0] == 2 and w != l:
        return f"The higher pair is compared first: {_many(w)} over {_many(l)}."
    if winner[0] == 2 and winner[2] != loser[2]:
        return f"The higher pairs are equal, so the second pair decides: {_many(winner[2])} over {_many(loser[2])}."
    if winner[0] == 5:
        high, low = next((a, b) for a, b in zip(winner[1:], loser[1:]) if a != b)
        return f"Two flushes: the highest card that differs decides, {WORDS[high]} over {WORDS[low]}."
    return None


def _many(value: int) -> str:
    return WORDS[value] + ("es" if WORDS[value] == "six" else "s")


FACE = {"T": "10", "J": "jack", "Q": "queen", "K": "king", "A": "ace"}


def deciding_kicker(winner: tuple, loser: tuple) -> str | None:
    """The side card that settled two hands of the same kind, or None when the made hands differ."""
    made = {0: 1, 1: 1, 2: 2, 3: 1, 7: 1}.get(winner[0])  # for high card, the top card is the hand
    if made is None or winner[0] != loser[0] or winner[1:1 + made] != loser[1:1 + made]:
        return None
    for high, low in zip(winner[1 + made:], loser[1 + made:]):
        if high != low:
            return FACE.get(RANKS[high], RANKS[high])
    return None
