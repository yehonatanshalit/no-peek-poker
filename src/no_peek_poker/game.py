"""Heads-up no-limit Texas hold'em. No I/O here: just the rules and what each seat may see."""
from __future__ import annotations

import random

from .cards import DECK, best_hand, deciding_kicker, describe, why

HUMAN, AI = 0, 1
SEATS = ("human", "ai")
STREETS = ("preflop", "flop", "turn", "river")
BOARD_SIZE = (0, 3, 4, 5)


class IllegalMove(ValueError):
    pass


class Match:
    def __init__(self, stack: int = 1000, small_blind: int = 10, hands_per_level: int = 10, rng=None):
        if small_blind < 1 or stack < small_blind * 4:
            raise IllegalMove("The starting stack must be at least 4 small blinds.")
        self.rng = rng or random.SystemRandom()
        self.stacks = [stack, stack]
        self.first_blind = small_blind
        self.hands_per_level = hands_per_level
        self.button = self.rng.randrange(2)
        self.hand = 0
        self.hands_won = [0, 0]
        self.hand_over = True
        self.result: dict | None = None
        self.log: list[dict] = []
        self.board: list[str] = []
        self.holes: list[list[str]] = [[], []]
        self.bets = [0, 0]
        self.pot = 0
        self.street = 0
        self.to_act: int | None = None
        self.big_blind = small_blind * 2
        self.min_raise = self.big_blind
        self.shown: set[int] = set()  # seats whose cards are face up
        self._deck: list[str] = []
        self._acted: set[int] = set()

    @property
    def match_over(self) -> bool:
        return self.hand_over and min(self.stacks) == 0

    # ---- a hand -------------------------------------------------------------
    def deal(self) -> None:
        if not self.hand_over:
            raise IllegalMove("The current hand is not finished.")
        if self.match_over:
            raise IllegalMove("The match is over. Start a new one.")
        if self.hand:
            self.button = 1 - self.button
        self.hand += 1
        small = self.first_blind * 2 ** ((self.hand - 1) // self.hands_per_level)
        self.big_blind = self.min_raise = small * 2
        self._deck = list(DECK)
        self.rng.shuffle(self._deck)
        self.holes = [[self._deck[0], self._deck[2]], [self._deck[1], self._deck[3]]]
        self.board, self.bets, self.pot, self.street = [], [0, 0], 0, 0
        self._acted, self.log = set(), []
        self.hand_over, self.shown, self.result = False, set(), None
        # Heads-up, the button posts the small blind and acts first before the flop.
        button, other = self.button, 1 - self.button
        self._pay(button, small)
        self._pay(other, self.big_blind)
        self.to_act = button
        if self.stacks[button] == 0 or (self.stacks[other] == 0 and self.bets[button] >= self.bets[other]):
            self._close_street()

    def _pay(self, seat: int, amount: int) -> None:
        amount = min(amount, self.stacks[seat])
        self.stacks[seat] -= amount
        self.bets[seat] += amount

    def legal(self) -> dict:
        """What the seat to act may do. raise_to is the total for this street, not the extra chips."""
        if self.hand_over or self.to_act is None:
            return {}
        me, other = self.to_act, 1 - self.to_act
        top = max(self.bets)
        owed = top - self.bets[me]
        everything = self.bets[me] + self.stacks[me]
        moves: dict = {"fold": True, "call": min(owed, self.stacks[me])} if owed else {"check": True}
        if self.stacks[other] > 0 and everything > top:
            moves["raise_to"] = {"min": min(top + self.min_raise, everything), "max": everything}
        return moves

    def act(self, seat: int, action: str, amount: int = 0) -> None:
        if self.hand_over:
            raise IllegalMove("The hand is over.")
        if seat != self.to_act:
            raise IllegalMove("It is not your turn.")
        moves = self.legal()
        other = 1 - seat
        if action == "all_in":
            if "raise_to" in moves:
                action, amount = "raise", moves["raise_to"]["max"]
            elif "call" in moves:
                action = "call"
            else:
                raise IllegalMove("There is nothing to put in: your opponent is already all-in.")
        if action == "fold":
            if "fold" not in moves:
                raise IllegalMove("Nothing to fold to. Check instead.")
            self._write(seat, "fold", 0)
            extra = self.bets[other] - self.bets[seat]  # nobody called it, so it was never in the pot
            self.stacks[other] += extra
            self.bets[other] -= extra
            self.pot += sum(self.bets)
            self.bets = [0, 0]
            self._finish(other, "fold")
            return
        if action == "check":
            if "check" not in moves:
                raise IllegalMove(f"You cannot check, there are {moves['call']} chips to call.")
        elif action == "call":
            if "call" not in moves:
                raise IllegalMove("There is nothing to call. Check instead.")
            self._pay(seat, moves["call"])
        elif action == "raise":
            limits = moves.get("raise_to")
            if not limits:
                raise IllegalMove("You cannot raise here.")
            if not limits["min"] <= amount <= limits["max"]:
                raise IllegalMove(f"Raise to a total between {limits['min']} and {limits['max']}.")
            self.min_raise = max(self.min_raise, amount - max(self.bets))
            self._pay(seat, amount - self.bets[seat])
            self._acted = set()
        else:
            raise IllegalMove("Unknown action. Use fold, check, call, raise or all_in.")
        self._write(seat, action, self.bets[seat])
        self._acted.add(seat)
        nobody_left = any(self.stacks[s] == 0 and self.bets[s] <= self.bets[1 - s] for s in (HUMAN, AI))
        if len(self._acted) == 2 or nobody_left:
            self._close_street()
        else:
            self.to_act = other

    def _close_street(self) -> None:
        extra = self.bets[0] - self.bets[1]
        if extra:  # one side is all-in for less: the uncalled part goes back
            rich = HUMAN if extra > 0 else AI
            self.stacks[rich] += abs(extra)
            self.bets[rich] -= abs(extra)
        self.pot += sum(self.bets)
        self.bets, self._acted, self.min_raise = [0, 0], set(), self.big_blind
        all_in = min(self.stacks) == 0
        while self.street < 3:
            self.street += 1
            size = BOARD_SIZE[self.street]
            self.board = self._deck[4:4 + size]
            self.log.append({"street": STREETS[self.street], "board": list(self.board)})
            if not all_in:
                self.to_act = 1 - self.button
                return
        ranks = [best_hand(hole + self.board) for hole in self.holes]
        self.shown = {HUMAN, AI}
        winner = None if ranks[0] == ranks[1] else (HUMAN if ranks[0] > ranks[1] else AI)
        self._finish(winner, "showdown", [describe(r) for r in ranks])
        if winner is not None and (kicker := deciding_kicker(ranks[winner], ranks[1 - winner])):
            self.result["kicker"] = kicker
        elif winner is not None and (reason := why(ranks[winner], ranks[1 - winner])):
            self.result["why"] = reason

    def show(self, seat: int) -> None:
        """Turn your own cards face up after the hand, by choice."""
        if not self.hand_over or not self.hand:
            raise IllegalMove("You can only show your cards after the hand is over.")
        if seat in self.shown:
            raise IllegalMove("Your cards are already face up.")
        self.shown.add(seat)

    def _finish(self, winner: int | None, how: str, names=None) -> None:
        if winner is None:
            half = self.pot // 2
            self.stacks[HUMAN] += half
            self.stacks[AI] += half
            self.stacks[1 - self.button] += self.pot % 2  # odd chip: out of position
        else:
            self.stacks[winner] += self.pot
            self.hands_won[winner] += 1
        self.result = {"winner": "tie" if winner is None else SEATS[winner], "how": how, "pot": self.pot}
        if names:
            self.result["hands"] = dict(zip(SEATS, names))
        self.pot, self.to_act, self.hand_over = 0, None, True

    def _write(self, seat: int, action: str, total: int) -> None:
        self.log.append({"player": SEATS[seat], "action": action, "street_total": total})

    # ---- what a seat may see --------------------------------------------------
    def view(self, seat: int) -> dict:
        """Everything this seat is allowed to know. The other hole cards appear only if they were turned face up."""
        other = 1 - seat
        seen = {
            "hand": self.hand,
            "blinds": [self.big_blind // 2, self.big_blind],
            "street": STREETS[self.street],
            "button": SEATS[self.button],
            "your_cards": list(self.holes[seat]),
            "board": list(self.board),
            "pot": self.pot + sum(self.bets),
            "bets": dict(zip(SEATS, self.bets)),
            "stacks": dict(zip(SEATS, self.stacks)),
            "hands_won": dict(zip(SEATS, self.hands_won)),
            "to_act": None if self.to_act is None else SEATS[self.to_act],
            "log": [dict(entry) for entry in self.log],
            "hand_over": self.hand_over,
            "match_over": self.match_over,
            "result": self.result,
        }
        if self.to_act == seat:
            seen["your_moves"] = self.legal()
        if self.hand_over:
            seen["you_showed"] = seat in self.shown
        if other in self.shown:
            seen["opponent_cards"] = list(self.holes[other])
        return seen
