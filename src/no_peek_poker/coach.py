"""Honest arithmetic about hands that are already over. No solver, no guesses about ranges."""
from __future__ import annotations

import random
from itertools import combinations

from .cards import DECK, RANKS

SAMPLES = 1200
STRAIGHTS = [(high, sum(1 << (high - i) for i in range(5))) for high in range(12, 3, -1)] + [(3, 0b1000000001111)]
VALUE = {card: (RANKS.index(card[0]), "shdc".index(card[1])) for card in DECK}


def _straight(mask: int) -> int | None:
    for high, need in STRAIGHTS:
        if mask & need == need:
            return high
    return None


def fast_rank(cards) -> tuple:
    """Same tuple as cards.best_hand for seven cards, about a hundred times faster."""
    counts, suits, masks, mask = [0] * 13, [0] * 4, [0] * 4, 0
    for card in cards:
        rank, suit = VALUE[card]
        counts[rank] += 1
        suits[suit] += 1
        masks[suit] |= 1 << rank
        mask |= 1 << rank
    flush = None
    for suit in range(4):
        if suits[suit] >= 5:
            flush = masks[suit]
            high = _straight(flush)
            if high is not None:
                return (8, high)
    order = [r for r in range(12, -1, -1) if counts[r]]
    quads = [r for r in order if counts[r] == 4]
    if quads:
        return (7, quads[0], next(r for r in order if r != quads[0]))
    trips = [r for r in order if counts[r] == 3]
    pairs = [r for r in order if counts[r] == 2]
    if trips and (len(trips) > 1 or pairs):
        return (6, trips[0], max(trips[1:] + pairs))
    if flush is not None:
        return (5, *[r for r in range(12, -1, -1) if flush >> r & 1][:5])
    high = _straight(mask)
    if high is not None:
        return (4, high)
    if trips:
        return (3, trips[0], *[r for r in order if r != trips[0]][:2])
    if len(pairs) > 1:
        return (2, *pairs[:2], next(r for r in order if r not in pairs[:2]))
    if pairs:
        return (1, pairs[0], *[r for r in order if r != pairs[0]][:3])
    return (0, *order[:5])


def equity(mine, board, theirs=None, samples: int = SAMPLES) -> float:
    """My share of the pot if all cards come, against known cards or against a random hand. Ties count half."""
    mine, board, theirs = list(mine), list(board), list(theirs or [])
    known = {*mine, *board, *theirs}
    deck = [card for card in DECK if card not in known]
    missing, extra = 5 - len(board), 0 if theirs else 2
    if missing + extra <= 2:
        draws = list(combinations(deck, missing + extra))
    else:
        rng = random.Random("".join(mine + board + theirs))  # the same hand always gets the same answer
        draws = [rng.sample(deck, missing + extra) for _ in range(samples)]
    score = 0.0
    for draw in draws:
        full = board + list(draw[:missing])
        me = fast_rank(mine + full)
        them = fast_rank((theirs or list(draw[missing:])) + full)
        score += 1 if me > them else 0.5 if me == them else 0
    return score / len(draws)


def all_in_odds(holes, board, log) -> list[dict]:
    """The race after the last decision: each side's chances before every card that was still to come."""
    size, start = 0, 0
    for entry in log:
        if "street" in entry:
            size = len(entry["board"])
        else:
            start = size
    stages = [n for n in (0, 3, 4) if start <= n < 5] if len(board) == 5 else []
    odds = []
    for n in stages:
        share = equity(holes[0], board[:n], holes[1])
        odds.append({"cards": n, "human": round(share * 100), "ai": 100 - round(share * 100), "share": share})
    return odds


def judge(decision: dict, other_cards) -> dict:
    """Add the numbers to one decision: the price, and the chances with and without hindsight."""
    seen = dict(decision)
    cards, board, cost = decision["cards"], decision["board"], decision["to_call"]
    seen["chance_vs_random"] = round(equity(cards, board) * 100)
    seen["chance_vs_actual"] = round(equity(cards, board, other_cards) * 100)
    if cost:
        price = 100 * cost / (decision["pot"] + cost)
        seen["price"] = round(price)
        if decision["action"] == "call" and seen["chance_vs_random"] + 3 < price:
            seen["flag"] = "too_expensive"
        elif decision["action"] == "fold" and seen["chance_vs_actual"] > 50:
            seen["flag"] = "folded_best"
        elif decision["action"] == "fold" and seen["chance_vs_random"] > price + 20:
            seen["flag"] = "cheap_fold"
    return seen


def open_books(books: list[dict]) -> dict:
    """Both players' full match, for both players. Only for a match that is over."""
    hands, luck = [], 0.0
    for book in books:
        cards = book["cards"]
        moves = [judge(d, cards["ai" if d["player"] == "human" else "human"]) for d in book["decisions"]]
        hand = {**book, "decisions": moves}
        if book["odds"]:
            fair = book["odds"][0]["share"] * book["result"]["pot"]
            won = {"human": 1, "tie": 0.5, "ai": 0}[book["result"]["winner"]] * book["result"]["pot"]
            hand["all_in_luck"] = round(won - fair)
            luck += won - fair
        hands.append(hand)
    return {"hands": hands, "all_in_luck": round(luck), "habits": {s: _habits(books, s) for s in ("human", "ai")}}


def _habits(books, seat) -> dict:
    """Counts, not verdicts. A single match is far too short to call any of these a leak."""
    played = raised = faced = folded = 0
    for book in books:
        mine = [d for d in book["decisions"] if d["player"] == seat]
        before = [d for d in mine if d["street"] == "preflop"]
        played += any(d["action"] in ("call", "raise") for d in before)
        raised += any(d["action"] == "raise" for d in before)
        faced += sum(1 for d in mine if d["to_call"] and d["street"] != "preflop")
        folded += sum(1 for d in mine if d["action"] == "fold" and d["street"] != "preflop")
    return {"hands": len(books), "played": played, "raised_preflop": raised,
            "faced_bets_after_flop": faced, "folded_after_flop": folded}


def hand_text(hand: dict, when: str) -> str:
    """One hand in the common PokerStars-style text layout. Cards that were never shown stay out."""
    small, big = hand["blinds"]
    names = {"human": "You", "ai": "AI"}
    button, other = hand["button"], "ai" if hand["button"] == "human" else "human"
    seat = {"human": 1, "ai": 2}
    out = [f"PokerStars Hand #{hand['id']}: Hold'em No Limit ({small}/{big}) - {when} UTC",
           f"Table 'No Peek' 2-max (Play Money) Seat #{seat[button]} is the button"]
    out += [f"Seat {seat[s]}: {names[s]} ({hand['stacks_before'][s]} in chips)" for s in ("human", "ai")]
    bets = {button: min(small, hand["stacks_before"][button]), other: min(big, hand["stacks_before"][other])}
    left = {s: hand["stacks_before"][s] - bets[s] for s in bets}
    out += [f"{names[button]}: posts small blind {bets[button]}", f"{names[other]}: posts big blind {bets[other]}",
            "*** HOLE CARDS ***", f"Dealt to You [{' '.join(hand['cards']['human'])}]"]

    def give_back():
        extra = bets["human"] - bets["ai"]
        if extra:
            out.append(f"Uncalled bet ({abs(extra)}) returned to {names['human' if extra > 0 else 'ai']}")

    last_street = hand["result"]["how"]
    for entry in hand["log"]:
        if "street" in entry:
            give_back()
            bets = {"human": 0, "ai": 0}
            board = entry["board"]
            shown = f"[{' '.join(board)}]" if len(board) == 3 else f"[{' '.join(board[:-1])}] [{board[-1]}]"
            out.append(f"*** {entry['street'].upper()} *** {shown}")
            continue
        who, total, top = entry["player"], entry["street_total"], max(bets.values())
        added = total - bets[who] if entry["action"] in ("call", "raise") else 0
        left[who] -= added
        end = " and is all-in" if added and left[who] == 0 else ""
        if entry["action"] == "raise":
            words = f"raises {total - top} to {total}" if top else f"bets {total}"
        else:
            words = {"fold": "folds", "check": "checks", "call": f"calls {added}"}[entry["action"]]
        if added:
            bets[who] = total
        out.append(f"{names[who]}: {words}{end}")
    give_back()
    result = hand["result"]
    if last_street == "showdown":
        out.append("*** SHOW DOWN ***")
        out += [f"{names[s]}: shows [{' '.join(hand['cards'][s])}] ({result['hands'][s]})" for s in ("human", "ai")]
    pot = result["pot"]
    winners = ("human", "ai") if result["winner"] == "tie" else (result["winner"],)
    share = {s: hand["won"][s] for s in winners}
    out += [f"{names[s]} collected {share[s]} from pot" for s in winners]
    out += ["*** SUMMARY ***", f"Total pot {pot} | Rake 0"]
    if hand["board"]:
        out.append(f"Board [{' '.join(hand['board'])}]")
    return "\n".join(out) + "\n"
