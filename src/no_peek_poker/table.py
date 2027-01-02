"""One shared table: the human plays from the browser, the AI plays from MCP tools."""
from __future__ import annotations

import threading
import time

from . import coach
from .cards import made_hand, winning_cards
from .game import AI, HUMAN, SEATS, STREETS, IllegalMove, Match
from .lessons import LESSONS, TITLES, School, check_words, lines

MAX_TALK = 280
# What a character can do at the table. The same set for both players.
EMOTES = (
    "laugh", "smug", "wink", "cool", "evil_grin", "poker_face", "think", "suspicious", "shocked", "mind_blown", "sweat",
    "nervous", "cry", "angry", "facepalm", "shrug", "clap", "wave", "yawn", "sleep", "love", "money_eyes", "chip_trick",
    "dance", "beg", "cover_eyes", "respect", "tongue",
)
BUTTONS = ("fold", "check", "call", "raise")
DEALING_SECONDS = 4  # the longest the cards may take to reach the human's screen
AWAY_SECONDS = 40  # the AI has the move but has not touched a tool for this long


class Table:
    def __init__(self) -> None:
        self.changed = threading.Condition(threading.RLock())
        self.match: Match | None = None
        self.talk: list[dict] = []
        self._ai_read = 0        # how much table talk the AI has already seen
        self._ai_hand_seen = 0   # last finished hand the AI has already seen
        self._ai_saw_show = False  # whether the AI knows the human showed this hand
        self.history: list[dict] = []
        self._turn_began = time.monotonic()
        self._books: list[dict] = []   # every hand with both players' cards: sealed until the match is over
        self._opened: dict | None = None  # the same books after the human opened them, for both sides
        self._ai_told: set[str] = set()   # one-time news the AI has already had
        self._ai_waiting = 0
        self._ready_for = None
        self._ai_seen = time.monotonic()
        self.series = {"human": 0, "ai": 0}
        self.number = 0
        self.coach: dict | None = None
        self.odds: list[dict] = []
        self.best: dict = {}
        self._settings = (1000, 10)
        self._rematch = False
        self.school: School | None = None   # a lesson is on; the match, if there is one, waits untouched
        self._paused = 0.0
        self._lesson_news = ""
        self.new_player = False             # the human came from the lessons
        self._page_seen = 0.0               # when the browser last asked for the table
        self._classroom: School | None = None  # keeps progress and translations between visits
        self._asked_words: int | None = None
        self._back = False

    def start(self, stack: int, small_blind: int) -> None:
        match = Match(stack=stack, small_blind=small_blind)
        with self.changed:
            self.school = None
            self.match, self.talk, self.history = match, [], []
            self._ai_read = self._ai_hand_seen = 0
            self._books, self._opened, self.coach, self._ai_told = [], None, None, set()
            self._settings, self._rematch = (stack, small_blind), False
            self._ai_saw_show = False
            self.number += 1
            self._deal()
            self.changed.notify_all()

    def rematch(self) -> None:
        """The human wants to play again, with the same stacks and blinds."""
        with self.changed:
            if not self._need_match().match_over:
                raise IllegalMove("The match is not over yet.")
            self.start(*self._settings)
            self._rematch = True

    def _deal(self) -> None:
        match = self._need_match()
        before = dict(zip(SEATS, match.stacks))
        match.deal()
        self._ai_saw_show = False
        self.odds, self.best = [], {}
        self._books.append({
            "hand": match.hand, "blinds": [match.big_blind // 2, match.big_blind], "button": SEATS[match.button],
            "stacks_before": before, "cards": {s: list(match.holes[i]) for i, s in enumerate(SEATS)},
            "decisions": [], "when": time.strftime("%Y/%m/%d %H:%M:%S", time.gmtime()),
        })
        self._turn_began = time.monotonic()
        self._remember()

    def _need_match(self) -> Match:
        if self.match is None:
            raise IllegalMove("There is no match yet. Call start_match first.")
        return self.match

    def _no_lesson(self) -> None:
        if self.school:
            raise IllegalMove("A lesson is on. The match waits until the human goes back to it.")

    def act(self, seat: int, action: str, amount: int = 0) -> None:
        with self.changed:
            self._no_lesson()
            match = self._need_match()
            before = len(match.log)
            spot = self._spot(match, seat)
            match.act(seat, action, amount)
            now = time.monotonic()
            move = match.log[before]
            move["seconds"] = round(now - self._turn_began, 1)
            self._books[-1]["decisions"].append({**spot, **move})
            self._turn_began = now
            self._remember()
            self.changed.notify_all()

    def deal(self) -> None:
        with self.changed:
            self._no_lesson()
            self._deal()
            self.changed.notify_all()

    def human_ready(self) -> None:
        """The browser finished showing the last move, so the human's thinking time starts now. Once per turn."""
        with self.changed:
            match = self._need_match()
            turn = (self.number, match.hand, len(match.log))
            now = time.monotonic()
            if match.to_act == HUMAN and self._ready_for != turn and now - self._turn_began < DEALING_SECONDS:
                self._turn_began = now
            self._ready_for = turn

    @staticmethod
    def _spot(match: Match, seat: int) -> dict:
        """What the player was facing. Chips that could never be called do not count as pot."""
        cost = match.legal().get("call", 0) if match.to_act == seat else 0
        reach = match.bets[seat] + cost
        return {
            "street": STREETS[match.street], "board": list(match.board), "cards": list(match.holes[seat]),
            "pot": match.pot + match.bets[seat] + min(match.bets[1 - seat], reach), "to_call": cost,
        }

    def show(self, seat: int) -> None:
        with self.changed:
            self._no_lesson()
            match = self._need_match()
            match.show(seat)
            hand = self.history[-1]
            hand.setdefault("cards", {})[SEATS[seat]] = list(match.holes[seat])
            hand.setdefault("shown_by_choice", []).append(SEATS[seat])
            self.changed.notify_all()

    def _remember(self) -> None:
        """Keep a finished hand, with hole cards only if they were shown."""
        match = self._need_match()
        if match.hand_over and match.result:
            hand = {"hand": match.hand, **match.result, "board": list(match.board), "log": list(match.log)}
            if match.shown:
                hand["cards"] = {SEATS[s]: list(match.holes[s]) for s in sorted(match.shown)}
            self.history.append(hand)
            self._close_book(match)

    def _close_book(self, match: Match) -> None:
        book = self._books[-1]
        pot, winner = match.result["pot"], match.result["winner"]
        half = {"human": pot // 2, "ai": pot // 2}
        half[SEATS[1 - match.button]] += pot % 2
        if match.result["how"] == "showdown":
            self.odds = coach.all_in_odds(match.holes, match.board, match.log)
            self.best = {s: made_hand(match.holes[i] + match.board)["cards"] for i, s in enumerate(SEATS)}
            if winner != "tie":
                w = SEATS.index(winner)
                self.best[winner] = winning_cards(match.holes[w] + match.board, match.holes[1 - w] + match.board)
        book.update(
            result=match.result, board=list(match.board), log=match.log, odds=self.odds,
            won=half if winner == "tie" else {s: pot if s == winner else 0 for s in SEATS},
            net={s: match.stacks[i] - book["stacks_before"][s] for i, s in enumerate(SEATS)},
        )
        if match.match_over:
            self.series[SEATS[match.stacks.index(max(match.stacks))]] += 1

    # ---- lessons ----------------------------------------------------------------
    def teach(self, number: int, language: str | None = None, by_human: bool = False) -> None:
        """Open a lesson. A running match waits, and the pause does not count as thinking time."""
        with self.changed:
            if not 1 <= number <= len(LESSONS):
                raise IllegalMove(f"There are lessons 1 to {len(LESSONS)}.")
            if self.school is None:
                self._paused = time.monotonic() - self._turn_began
                self.school = self._classroom or School()
            if language and language != self.school.language:
                self.school.language, self.school.words = language, {}
            self.school.open(number)
            self._classroom = self.school
            self._lesson_news = ("The human opened this lesson. If you speak another language with "
                                 "them, call teach with this lesson and that language.") if by_human else ""
            self.changed.notify_all()

    def lesson_words(self, number: int, words: list[str]) -> None:
        with self.changed:
            if self.school is None:
                raise IllegalMove("No lesson is on. Call teach first.")
            if not 1 <= number <= len(LESSONS):
                raise IllegalMove(f"There are lessons 1 to {len(LESSONS)}.")
            self.school.words[number] = check_words(number, words)
            self.changed.notify_all()

    def lesson_step(self, do: str, at: int = 0, pick: int = 0) -> None:
        """The learner's clicks: answer, next, english (do not wait for the translation) or play."""
        with self.changed:
            if self.school is None:
                raise IllegalMove("No lesson is on.")
            if do == "answer":
                if self.school.answer(at, pick) is False:
                    self._lesson_news = "The human picked a wrong answer. The table explained it. Add a word only if it helps."
            elif do == "next":
                if self.school.next(at):
                    self._lesson_news = "The human finished this lesson."
            elif do == "english":
                self.school.language = "English"
            elif do == "play":
                self._leave_school()
            else:
                raise ValueError(do)
            self.changed.notify_all()

    def _leave_school(self) -> None:
        self.school, self._lesson_news = None, ""
        if self.match is not None and not self.match.match_over:
            self._turn_began = time.monotonic() - self._paused
            self._ai_seen = time.monotonic()
        else:
            self.new_player = self.match is None or 1 in self._classroom.finished
            self.start(*self._settings)
        self._back = True

    def _lesson_for_ai(self) -> dict:
        """During a lesson the AI sees the open practice cards and nothing of a waiting match."""
        school = self.school
        seen = school.view()
        view = {"lesson": seen["number"], "title": TITLES[school.number - 1], "language": school.language,
                "step": f"{seen['step'] + 1} of {seen['steps']}", "lesson_finished": seen["over"],
                "open_practice_cards": seen["cards"], "board": seen["board"], "pot": seen["pot"], "bets": seen["bets"],
                "text": school.step["text"], "answers": [
                    {"answer": p["label"], "right": p["right"], "about": p["why"]} for p in school.step["picks"]],
                "solved": seen["solved"]}
        if self._lesson_news:
            view["news"], self._lesson_news = self._lesson_news, ""
        todo = school.next_untranslated()
        self._asked_words = todo
        if todo:
            view["translate"] = {"lesson": todo, "lines": lines(todo)}
            view["next_step"] = (f"Call lesson_words with lesson {todo} and every line in {school.language}, same order, same "
                                 "numbers in digits. Buttons with a poker move, such as Fold or Raise to 60, stay exactly as they are, "
                                 "because the table is in English. Explain those words in the text. " + ("The human is waiting for it." if todo == school.number else
                                                         "The human is still in the current lesson, so they will not notice."))
        elif seen["over"]:
            view["next_step"] = ("Praise in one short sentence with react, then wait_for_human. The human chooses the next lesson "
                                 "or a real match on the table.")
        else:
            view["next_step"] = "The human is learning at the table. Call wait_for_human. Answer questions with react."
        return view

    # ---- after the match --------------------------------------------------------
    def open_books(self) -> None:
        """The human opens every hand of a finished match, both sides, to both sides."""
        with self.changed:
            if not self._need_match().match_over:
                raise IllegalMove("The cards of a match are only opened when it is over.")
            if self._opened is None:
                self._opened = coach.open_books(self._books)
                self.changed.notify_all()

    def books(self) -> dict:
        with self.changed:
            if self._opened is None:
                raise IllegalMove("The human has not opened the cards of this match.")
            return self._opened

    def write_notes(self, notes: dict) -> None:
        with self.changed:
            self.books()
            self.coach = notes
            self.changed.notify_all()

    def notebook(self) -> dict:
        """For the human: the same shown hands the AI can look up, and every hand so far."""
        with self.changed:
            return {"seen": self.seen_hands(), "hands": [
                {"hand": b["hand"], "net": b["net"]["human"], "how": b["result"]["how"], "cards": b["cards"]["human"]}
                for b in self._books if "result" in b]}

    def export(self) -> str:
        """The match as text for the human. The AI's cards are in it only if the human saw them."""
        with self.changed:
            texts = []
            for book in self._books:
                if "result" in book:
                    number = self.number * 100000 + book["hand"]
                    texts.append(coach.hand_text({**book, "id": number}, book["when"]))
            return "\n\n".join(texts)

    def scouting(self) -> dict:
        """The same facts about both players, for both players."""
        with self.changed:
            match = self._need_match()
            moves = [e for hand in self.history for e in hand["log"]]
            if not match.hand_over:
                moves += match.log
            report = {}
            for seat in ("human", "ai"):
                mine = [e for e in moves if e.get("player") == seat]
                report[seat] = {}
                for button in BUTTONS:
                    times = [e["seconds"] for e in mine if e["action"] == button]
                    if times:
                        report[seat][button] = {"times": len(times), "avg_seconds": round(sum(times) / len(times), 1)}
            return report

    def seen_hands(self, last: int = 12) -> list[dict]:
        with self.changed:
            return [hand for hand in self.history if "cards" in hand][-last:]

    def say(self, seat: int, text: str, emote: str = "") -> None:
        """Table talk, a gesture, or both. Neither means anything to the rules."""
        text = " ".join(str(text).split())[:MAX_TALK]
        emote = emote if emote in EMOTES else ""
        if text or emote:
            with self.changed:
                line = {"from": "ai" if seat == AI else "human", "text": text}
                if emote:
                    line["emote"] = emote
                self.talk.append(line)
                self.changed.notify_all()

    def _holding(self, seat: int) -> dict | None:
        """What this seat's own cards make so far. Both players get it about themselves only."""
        match = self._need_match()
        return None if match.hand_over else made_hand(match.holes[seat] + match.board)

    def page_seen(self) -> float:
        return self._page_seen

    def page_is_open(self) -> bool:
        return time.monotonic() - self._page_seen < 5

    def human_view(self) -> dict:
        with self.changed:
            self._page_seen = time.monotonic()
            if self.school:
                return {"lesson": {**self.school.view(), "match_waits": self.match is not None and not self.match.match_over},
                        "talk": self.talk[-30:], "talk_count": len(self.talk)}
            if self.match is None:
                return {"waiting": True}
            waited = time.monotonic() - self._turn_began
            level = self.match.hands_per_level
            silent = time.monotonic() - self._ai_seen
            return {
                **self.match.view(HUMAN), "your_hand": self._holding(HUMAN), "talk": self.talk[-30:], "talk_count": len(self.talk),
                "scouting": self.scouting(), "match": self.number,
                "turn_seconds": round(waited, 1), "blinds_double_in": level - (self.match.hand - 1) % level,
                "ai_away": self.match.to_act == AI and not self._ai_waiting and min(waited, silent) > AWAY_SECONDS,
                "series": dict(self.series), "odds": [{k: o[k] for k in ("cards", "human", "ai")} for o in self.odds],
                "best": self.best, "books_open": self._opened is not None, "coach": self.coach,
                "lessons": {"titles": self._titles(), "finished": sorted(self._classroom.finished) if self._classroom else []},
            }

    def _titles(self) -> list[str]:
        return self._classroom.view()["titles"] if self._classroom else [*TITLES]

    def ai_view(self) -> dict:
        with self.changed:
            self._ai_seen = time.monotonic()
            if self.school:
                view = self._lesson_for_ai()
                self._hear(view)
                return view
            view = self._need_match().view(AI)
            if self.new_player:
                view["opponent_is_new"] = ("They have just learned the game. Play simple poker, no huge bluffs, and after each "
                                           "hand say in one short sentence what decided it.")
            view["matches_won"] = dict(self.series)
            if holding := self._holding(AI):
                view["your_hand"] = holding["name"]
            if self._rematch:
                self._rematch = False
                view["news"] = "The human asked for a rematch. This is a new match."
            if self._opened and "books" not in self._ai_told:
                self._ai_told.add("books")
                view["news"] = ("The human opened every hand of the match, both sides, and wants your coaching. "
                                "Call review_match, then coach_notes.")
            if self._back:
                self._back = False
                view["news"] = ("The human left the lessons and started a real match." if self.match.hand == 1 and not self.match.log
                                else "The human left the lessons and is back in the match.")
            if view["hand_over"]:
                self._ai_hand_seen = view["hand"]
                if HUMAN in self.match.shown:
                    if not self._ai_saw_show and view["result"]["how"] == "fold":
                        view["news"] = "The human chose to show you their cards. Ask yourself why."
                    self._ai_saw_show = True
            self._hear(view)
            view["next_step"] = self._advice(view)
            return view

    def _hear(self, view: dict) -> None:
        """Table talk and gestures the AI has not seen yet."""
        news = [t for t in self.talk[self._ai_read:] if t["from"] == "human"]
        self._ai_read = len(self.talk)
        if fresh := [t["text"] for t in news if t["text"]]:
            view["table_talk_from_human"] = fresh
        if gestures := [t["emote"] for t in news if "emote" in t]:
            view["human_emotes"] = gestures

    @staticmethod
    def _advice(view: dict) -> str:
        if view["match_over"]:
            return ("The match is over. Say something fitting, then call wait_for_human: the human can ask for a rematch "
                    "or open all the cards for a review.")
        if view["hand_over"]:
            return "The hand is over. The human deals the next one from the table. Call wait_for_human."
        if view["to_act"] == "ai":
            return "Your turn. Call act. It also waits for the answer."
        return "The human is thinking. Call wait_for_human."

    def _ai_has_news(self) -> bool:
        talk = any(t["from"] == "human" for t in self.talk[self._ai_read:])
        if self.school:
            todo = self.school.next_untranslated()
            return bool(self._lesson_news or talk or (todo and todo != self._asked_words))
        match = self._need_match()
        return (
            talk
            or self._back
            or match.to_act == AI
            or self._rematch
            or (self._opened is not None and "books" not in self._ai_told)
            or (match.hand_over and match.hand > self._ai_hand_seen)
            or (match.hand_over and HUMAN in match.shown and not self._ai_saw_show)
        )

    def wait_for_ai_turn(self, seconds: float) -> bool:
        """Block until the AI has something to react to. False when the time ran out."""
        end = time.monotonic() + seconds
        with self.changed:
            self._ai_waiting += 1
            try:
                while not self._ai_has_news():
                    left = end - time.monotonic()
                    if left <= 0:
                        return False
                    self.changed.wait(left)
                return True
            finally:
                self._ai_waiting -= 1
                self._ai_seen = time.monotonic()
