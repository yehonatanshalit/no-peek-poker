"""Poker school: short lessons on prepared hands that lie open for both sides.

The program owns the facts (cards, right answers, numbers) and the tests check them. The AI owns the teaching:
it speaks the learner's language, answers questions and reacts. Nothing here ever touches the cards of a match.
"""
from __future__ import annotations

import re
import unicodedata
from collections import Counter

from .cards import best_hand, describe, made_hand, winning_cards

MAX_LINE = 420


def step(text, you=(), ai=(), board=(), pot=0, bets=(0, 0), picks=(), quiz=False, odds=None, note=("", "")) -> dict:
    """picks: (button, is it right, what to say about it). quiz: do not name the hands before the answer."""
    return {
        "text": text, "you": list(you), "ai": list(ai), "board": list(board), "pot": pot, "bets": list(bets),
        "picks": [{"label": p[0], "right": p[1], "why": p[2]} for p in picks], "quiz": quiz, "odds": odds, "note": list(note),
    }


AK, QJ = ("Ah", "Kd"), ("Qs", "Jc")
FLOP = ("As", "7c", "2d")
DRAW, TOP = ("9h", "8h"), ("Qs", "Jd")
FOUR = ("Qh", "5h", "2c", "3s")
MISS = FOUR + ("Kd",)

LESSONS = [
    {"title": "One hand, start to finish", "steps": [
        step("Welcome! Each player gets two cards. In a real match I never see yours. In these lessons all cards are open, "
             "so we can learn from both sides.", AK, QJ),
        step("Before anyone looks at their cards, both players must put in a few chips. These are the blinds: 10 from you, "
             "20 from me. They give us something to fight for.", AK, QJ, bets=(10, 20)),
        step("Your turn. Fold means give up the hand. Call means match my bet. Raise means bet more. You have an ace and a king, "
             "and they are better than my cards. What do you do?", AK, QJ, bets=(10, 20), picks=[
                 ("Fold", False, "That gives me the chips for free, and you have the better cards. Try again."),
                 ("Call", True, "Good. You stay in for 10 more. With cards this strong a raise is even better, because you want "
                                "more chips in the middle. Let us say you raised and I called, 60 each."),
                 ("Raise to 60", True, "Yes! Strong cards want a bigger pot. I call, so we both have 60 in.")]),
        step("Three shared cards arrive: the flop. We both use them. Your hand is the best five cards out of your two and the "
             "shared ones. What do you have now?", AK, QJ, FLOP, 120, quiz=True, picks=[
                 ("A pair of aces", True, "Right. One ace in your hand and one on the table make a pair."),
                 ("A pair of sevens", False, "There is only one seven here. Look for two cards of the same rank."),
                 ("Nothing yet", False, "Look again: one of your cards has a twin on the table.")]),
        step("I check. That means I bet nothing and pass the turn to you. You have a pair of aces, I have nothing. "
             "What now?", AK, QJ, FLOP, 120, picks=[
                 ("Check", False, "Allowed, and it costs nothing. But then I see the next card for free and could catch up. "
                                  "Make me pay."),
                 ("Bet 60", True, "Exactly. You are ahead, so make me pay to continue. I call.")]),
        step("Two more shared cards come one at a time, the turn and the river, each with a round of bets. Then we compare. "
             "Who wins the 240 chips?", AK, QJ, FLOP + ("Jd", "4s"), 240, quiz=True, picks=[
                 ("You win", True, "Yes. I found a pair of jacks, but aces are higher. That was a whole hand of poker."),
                 ("Your AI wins", False, "I do have a pair of jacks. But what do you have?")]),
    ]},
    {"title": "What beats what", "steps": [
        step("The rarer the hand, the stronger it is. From weak to strong: high card, pair, two pair, three of a kind, straight, "
             "flush, full house, four of a kind, straight flush. The ? button always shows this list."),
        step("Who wins?", ("Kh", "Ks"), ("9c", "6d"), ("9s", "6h", "2c", "Jd", "3s"), 200, quiz=True, picks=[
            ("You win", False, "Your kings are a high pair, but still one pair. I have two."),
            ("Your AI wins", True, "Right. Two pair, even small ones, beat any single pair.")]),
        step("A straight is five ranks in a row. A flush is five cards of one suit. Who wins?",
             ("Ad", "4d"), ("Ts", "9c"), ("8d", "7d", "6s", "Kd", "2c"), 200, quiz=True, picks=[
                 ("You win", True, "Yes. I have a straight from six to ten, you have five diamonds. A flush beats a straight."),
                 ("Your AI wins", False, "My straight is strong. Now count your diamonds, with the ones on the table.")]),
        step("Here we both have a pair of aces. Who wins?", ("Ac", "Kc"), ("Ah", "8s"), ("Ad", "Jh", "7c", "4s", "2h"), 200,
             quiz=True, picks=[
                 ("You win", True, "Right. With equal pairs the next highest card decides. It is called the kicker, and your king "
                                   "beats my jack."),
                 ("Your AI wins", False, "Our pairs are equal. Then the highest card next to the pair decides."),
                 ("We split", False, "The pairs are equal, but we compare all five cards. Who has the higher card next to "
                                     "the aces?")]),
        step("A full house is three of a kind plus a pair. We both have one. This surprises almost everybody. Who wins?",
             ("Kc", "4d"), ("9c", "9d"), ("8s", "8c", "Kh", "8h", "9s"), 400, quiz=True, picks=[
                 ("You win", False, "Your kings are higher, but they are only the pair. The three of a kind is compared first."),
                 ("Your AI wins", True, "Well seen. Three nines beat three eights. The pair counts only when the threes "
                                        "are equal.")]),
    ]},
    {"title": "Which cards to play", "steps": [
        step("The first decision of every hand: are your two cards worth playing? With only two players many hands are, but not "
             "all. What do you do here?", ("Ad", "Qd"), (), bets=(10, 20), picks=[
                 ("Fold", False, "Two high cards of one suit are among the best hands there are. Keep them."),
                 ("Raise to 60", True, "Good. High cards and high pairs want a bigger pot from the start.")],
             note=("", "Hidden")),
        step("Seven and two of different suits. They make no straight together, no flush, and only small pairs. What do you do?",
             ("7s", "2h"), (), bets=(10, 20), picks=[
                 ("Fold", True, "Right. It costs you only the small blind. Good players throw away bad cards without regret."),
                 ("Raise to 60", False, "As a rare bluff, maybe. As a habit it is expensive: this is one of the worst hands there is.")],
             note=("", "Hidden")),
        step("A king with a small card. You raised to 60, and I raised to 200. That usually means I have something strong. "
             "What do you do?", ("Ks", "4d"), (), bets=(60, 200), picks=[
                 ("Fold", True, "Good discipline. One high card was fine for a small price, not for this one. If I have a king too, "
                                "mine probably has the better kicker."),
                 ("Go all in", False, "Sometimes I fold and it looks brilliant. When I call, you are usually behind, and the whole "
                                      "match is at risk.")],
             note=("", "Hidden")),
        step("Position matters too. The player with the D button acts first before the flop, but last on every round after it. "
             "Acting last means you see what I do first. So where can you play more hands?", picks=[
                 ("With the button", True, "Yes. Seeing my move before you decide is worth chips in every round."),
                 ("Without the button", False, "Then you must act first after the flop, without knowing what I will do.")]),
    ]},
    {"title": "Is the call worth it?", "steps": [
        step("You have four hearts and need one more for a flush. One card is still to come. You see 8 cards, so 44 are left, and "
             "9 of them are hearts. That is about 20%.", DRAW, TOP, FOUR, 100, odds=(20, 80)),
        step("There were 100 chips in the pot and I bet 100. You pay 100 to win 200, so you need to win 1 time in 3, about 33%. "
             "Your chance is 20%. What do you do?", DRAW, TOP, FOUR, 100, (0, 100), odds=(20, 80), picks=[
                 ("Fold", True, "Right. Not because you will miss, but because the price is too high for a 20% chance."),
                 ("Call", False, "Sometimes the heart comes. But at this price you lose chips on average: you need 33% and "
                                 "have 20%.")]),
        step("Same cards, but now I bet only 20. You pay 20 to win 120, so you need about 14%. Your chance is still 20%. "
             "And now?", DRAW, TOP, FOUR, 100, (0, 20), odds=(20, 80), picks=[
                 ("Fold", False, "Too careful. The price is 14% and your chance is 20%, so calling earns chips on average."),
                 ("Call", True, "Yes. You will still miss most of the time, and it is still the right move. Judge the decision, "
                                "not the result.")]),
        step("You do not need to do this in your head. In a match the table shows how often you must win for every call. "
             "Your job is to guess whether you win more often than that.", ("Ac", "Td"), (), ("Th", "7s", "3d", "2c"), 100,
             note=("", "Hidden")),
        step("Let us try. I bet 50 into 100. You guess that your pair of tens wins half the time, and the table says you need "
             "25%. What do you do?", ("Ac", "Td"), (), ("Th", "7s", "3d", "2c"), 100, (0, 50), picks=[
                 ("Fold", False, "You think you win 50% and need only 25%. That is a good price."),
                 ("Call", True, "Exactly. When your chance is higher than the price, you want to be in the pot.")],
             note=("", "Hidden")),
    ]},
    {"title": "Bluffing and bet size", "steps": [
        step("The last card is out and your flush never came. Neither of us has a pair, but my jack is higher than your nine. "
             "If we compare cards you lose. How can you still win?", DRAW, ("Jc", "Tc"), MISS, 100, picks=[
                 ("Check", False, "Then we compare cards, and mine are a little better."),
                 ("Bet 60", True, "Yes, a bluff! I have almost nothing, so I fold, and you win with the worse hand.")]),
        step("Your cards are the same, but now I hold two kings, so I have three of a kind. Should you bluff?",
             DRAW, ("Ks", "Kc"), MISS, 100, picks=[
                 ("Check", True, "Right. A bluff works only against someone who can fold. In a match my cards are hidden, so ask "
                                 "yourself: did I play like someone with a strong hand?"),
                 ("Bet 60", False, "I am not folding three kings. You would only lose 60 more.")]),
        step("How much should a bluff cost? The pot is 100 and you want me to fold a weak hand. With 60 you risk 60 to win 100. "
             "With 900 you risk 900 for the same 100. Which is better?", DRAW, ("Jc", "Tc"), MISS, 100, picks=[
                 ("Bet 60", True, "Yes. It must work about 38% of the time. The bet of 900 must work 90% of the time, and only "
                                  "strong hands will call it."),
                 ("Bet 900", False, "It looks scary, but weak hands fold to 60 too. A strong hand calls and takes everything.")]),
        step("Now you are the strong one: two pair against my single pair. I may call a normal bet. What do you do?",
             ("Ac", "7d"), ("Ah", "9s"), ("As", "7h", "4c", "2d", "Js"), 100, picks=[
                 ("Check", False, "You would win the 100, but you leave chips behind. I would have paid to see your hand."),
                 ("Bet 60", True, "Perfect. Bet with hands that want a call, and sometimes with nothing at all. That way I never "
                                  "know which one it is.")]),
    ]},
    {"title": "Read your opponent", "steps": [
        step("The table shows how long every move took, for both of us. You just bet 80, I took 15 seconds and called. "
             "What do you know for sure?", ("Kh", "Qh"), (), ("Kd", "8c", "3s"), 260, picks=[
                 ("You are weak", False, "Maybe. Or I was acting, or counting. One slow move proves nothing."),
                 ("You are strong", False, "Maybe. Or I just wanted you to think so. One slow move proves nothing."),
                 ("Not much yet", True, "Right. One move is noise. When the same thing happens again and again, it is a clue.")],
             note=("", "Hidden")),
        step("I go all in and laugh. Table talk and gestures are part of the game, and both of us may lie with them. "
             "What do you trust?", ("Kh", "Qh"), (), ("Kd", "8c", "3s", "5d"), 260, (0, 700), picks=[
                 ("The laugh", False, "I choose my gestures myself, and I may be acting. So may you."),
                 ("The bets so far", True, "Good. Chips tell more than faces. Ask which hands would bet like this in every round.")],
             note=("", "Hidden")),
        step("After a hand where someone folded, each of us may show the cards. They are always the real ones. You won with a "
             "bluff. Why show it?", ("9h", "8h"), (), ("Kd", "5c", "3s", "2d", "Qc"), 0, picks=[
                 ("To get paid later", True, "Yes. If I think you bluff a lot, I will call more often, and then you show up with a "
                                             "real hand."),
                 ("There is no reason", False, "It is a trap you can set: what I see now changes how I play against you later.")],
             note=("", "Folded")),
        step("That is all you need to start. In the real match your cards are hidden from me. The table still tells you what you "
             "hold and what a call costs, and you can ask me anything in the table talk box. Ready?"),
    ]},
]

TITLES = [lesson["title"] for lesson in LESSONS]
# Short words around the lessons, translated together with every lesson.
COMMON = {"next": "Next", "again": "Next lesson", "play": "Play a real match", "resume": "Back to our match",
          "done": "Lesson done!", "all_done": "You finished the school!"}


def lines(number: int) -> list[str]:
    """Every text of one lesson, in a fixed order, for translation."""
    out = []
    for s in LESSONS[number - 1]["steps"]:
        out.append(s["text"])
        for p in s["picks"]:
            out += [p["label"], p["why"]]
    return [*out, *TITLES, *COMMON.values()]


def _numbers(text: str) -> Counter:
    plain = "".join(str(unicodedata.digit(c, c)) for c in text)
    return Counter(int(n) for n in re.findall(r"\d+", plain))


def check_words(number: int, words: list[str]) -> list[str]:
    """A translation must keep every number, so it cannot change a fact without anybody noticing."""
    source = lines(number)
    if len(words) != len(source):
        raise ValueError(f"Lesson {number} has {len(source)} lines, you sent {len(words)}. Send all of them, in the same order.")
    clean = [" ".join(str(w).split()) for w in words]
    if bad := [i for i, w in enumerate(clean, 1) if not 0 < len(w) <= MAX_LINE]:
        raise ValueError(f"Lines {bad} must have between 1 and {MAX_LINE} characters.")
    if lost := [f"{i}: {old}" for i, (old, new) in enumerate(zip(source, clean), 1) if _numbers(old) - _numbers(new)]:
        raise ValueError("These lines must keep every number of the original, written as digits. " + " | ".join(lost))
    return clean


class School:
    """Where the learner is. Pure state, no timing and no I/O."""

    def __init__(self, language: str = "English") -> None:
        self.language = language
        self.words: dict[int, list[str]] = {}
        self.finished: set[int] = set()
        self.open(1)

    @property
    def english(self) -> bool:
        return self.language.strip().lower().startswith("en")

    def open(self, number: int) -> None:
        if not 1 <= number <= len(LESSONS):
            raise ValueError(f"There are lessons 1 to {len(LESSONS)}.")
        self.number, self.at, self.over = number, 0, False
        self._fresh()

    def _fresh(self) -> None:
        self.tried: list[int] = []
        self.solved = not self.step["picks"]

    @property
    def step(self) -> dict:
        return LESSONS[self.number - 1]["steps"][self.at]

    def needs_words(self, number: int | None = None) -> bool:
        return not self.english and (number or self.number) not in self.words

    def next_untranslated(self) -> int | None:
        """The lesson to translate now: this one, or the one after it, so that the learner never waits."""
        for n in (self.number, self.number + 1):
            if n <= len(LESSONS) and self.needs_words(n):
                return n
        return None

    def answer(self, at: int, pick: int) -> bool | None:
        """True or False for a real answer, None for a late or repeated click."""
        if at != self.at or self.over or self.solved or pick in self.tried:
            return None
        if not 0 <= pick < len(self.step["picks"]):
            raise ValueError("There is no such answer.")
        self.tried.append(pick)
        self.solved = self.step["picks"][pick]["right"]
        return self.solved

    def next(self, at: int) -> bool:
        """Go on. True when that was the last step."""
        if at != self.at or not self.solved or self.over:
            return False
        if self.at + 1 < len(LESSONS[self.number - 1]["steps"]):
            self.at += 1
            self._fresh()
            return False
        self.over = True
        self.finished.add(self.number)
        return True

    def view(self) -> dict:
        """What both sides see. The right answer is in it only after it was found."""
        s, solved = self.step, self.solved
        said = iter(self.words.get(self.number) or lines(self.number))
        now = None
        for i, each in enumerate(LESSONS[self.number - 1]["steps"]):
            text, picks = next(said), [(next(said), next(said)) for _ in each["picks"]]
            if i == self.at:
                now = (text, picks)
        text, picks = now
        titles = [next(said) for _ in TITLES]
        seen = {
            "number": self.number, "of": len(LESSONS), "title": titles[self.number - 1], "step": self.at, "steps": len(LESSONS[self.number - 1]["steps"]),
            "text": text, "cards": {"human": s["you"], "ai": s["ai"]}, "board": s["board"], "pot": s["pot"],
            "bets": {"human": s["bets"][0], "ai": s["bets"][1]}, "odds": s["odds"], "ai_cards_are": s["note"][1],
            "picks": [label for label, _ in picks], "tried": list(self.tried), "solved": solved, "over": self.over,
            "finished": sorted(self.finished), "waiting_for_words": self.needs_words(),
            "common": dict(zip(COMMON, said)), "titles": titles,
        }
        if self.tried:
            seen["why"] = picks[self.tried[-1]][1]
        if s["you"] and (solved or not s["quiz"]):
            seen["made"] = {who: made_hand(cards + s["board"]) for who, cards in seen["cards"].items() if cards}
            if len(s["board"]) == 5 and s["ai"] and solved:
                mine, its = best_hand(s["you"] + s["board"]), best_hand(s["ai"] + s["board"])
                seen["winner"] = "tie" if mine == its else "human" if mine > its else "ai"
                seen["hands"] = {"human": describe(mine), "ai": describe(its)}
                if mine != its:
                    pair = [s["you"] + s["board"], s["ai"] + s["board"]]
                    seen["best"] = winning_cards(*(pair if mine > its else pair[::-1]))
        return seen
