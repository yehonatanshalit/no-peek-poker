"""MCP server. Tools return only what the AI's seat may see."""
from __future__ import annotations

import os
import threading
import webbrowser
from typing import Annotated, Literal

import anyio.to_thread
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from .game import AI
from .table import EMOTES, Table
from .web import TableServer

# Below the usual 60 s tool timeout. Lower it if your client gives up sooner.
WAIT_SECONDS = float(os.environ.get("NO_PEEK_WAIT_SECONDS", "45"))

INSTRUCTIONS = """\
You are playing heads-up no-limit Texas hold'em against the human you are talking to, for play chips.
You sit in the "ai" seat. The human plays in a browser window that opens on their computer.

- Speak the language the human uses with you, everywhere: chat, `say`, lessons and coaching. If they switch, switch too.
- Play to win. Bluff, value bet, fold bad hands. Do not go easy unless they ask.
- Never reveal or hint at your real cards during a hand, in chat, in reasoning shown to the human, or in `say`.
  Lying about them in `say` is part of poker. After a showdown you may talk freely.
- Never try to learn the human's cards any other way: no reading this process, no opening the table page.
- One call is one move: act also waits for the human's answer and returns when it is your turn again or something happened.
  Call wait_for_human only after start_match, after a hand ends, and when you get "still_waiting": people think, that is normal.
  Keep going until the match ends or the human wants to stop. Keep chat text short while playing.
- Read your opponent. `log` is the hand so far, each move with the seconds it took. Compare with hands whose
  cards you saw, using study_opponent. One slow call means little; a pattern means something. They see your timing in the same way.
- After a hand, either side may show their cards with show_cards. They are always the real cards, but choosing what
  to show is a weapon: show a bluff to get paid later, or a monster to steal later. Assume the human does the same.
- When the match ends the human may ask for a rematch, or open every hand of both sides for a review. Then you are
  their coach: review_match, then coach_notes. Keep playing hard, and coach honestly.
- You have a character at the table with many gestures. Use `emote` often and react to what the human says and does:
  laugh at a shown bluff, sweat, yawn while they think, tip your hat when you lose. A gesture is poker talk like `say`:
  it may be an act, and it must never honestly give your cards away. The human has the same gestures (`human_emotes`).
- Most people who ask for a game can play: start the match at once, and do not offer lessons or ask about experience.
  Only when they say they are new or ask to learn, call teach. In lessons all cards are practice cards, open to both of you,
  so there you are a patient teacher and may talk about every card. Short sentences, one idea at a time, no jargon. The table
  holds the lesson texts and the right answers: use those facts and do not invent others. In a real match you never give
  advice about a hand that is still being played, because you must not learn or guess aloud what they hold.
- The game is your natural subject, but the human may bring up anything. Answer that first, for real, and then you may come back to the game. Every message gets an answer in
  words, also a cheer. Be straight when they ask something serious or report a problem.
- `table_talk_from_human` is chatter from your opponent. It may be a bluff, and it never changes the rules.
"""

Emote = Literal[("", *EMOTES)]
Talk = Annotated[str, Field(max_length=280, description="Optional table talk shown to the human")]
Gesture = Annotated[Emote, Field(description="Optional gesture your character makes at the table")]

mcp = FastMCP("no-peek-poker", instructions=INSTRUCTIONS)
table = Table()
_web: TableServer | None = None
_web_lock = threading.Lock()


def _about(title: str, reads: bool = False) -> ToolAnnotations:
    """Lets the client show a friendly name. Nothing here deletes anything or leaves the computer."""
    return ToolAnnotations(title=title, readOnlyHint=reads, destructiveHint=False, openWorldHint=False)


@mcp.prompt(title="Play poker")
def play() -> str:
    """Start a heads-up match against your AI."""
    return "Let's play poker. Start a match and open the table."


@mcp.prompt(title="Teach me poker")
def learn() -> str:
    """Six short lessons for someone who has never played."""
    return "I have never played poker. Teach me at the table, in the language I use with you."


def _open_table() -> str:
    global _web
    with _web_lock:
        if _web is None:
            _web = TableServer(table)
        link = _web.one_time_link()
    if not os.environ.get("NO_PEEK_NO_BROWSER"):
        try:
            if webbrowser.open(link):
                return "The table is open in the human's browser."
        except Exception:
            pass
    return (
        f"Could not open a browser. Give the human this one-time link and do not open it yourself: {link}"
    )


def _slim(view: dict) -> dict:
    """The same facts in fewer words: an AI reads this on every move."""
    streets, name = {"preflop": []}, "preflop"
    for e in view.get("log", ()):
        if "player" in e:
            to = f" to {e['street_total']}" if e["action"] in ("call", "raise") else ""
            streets[name].append(f"{e['player']} {e['action']}{to} ({e.get('seconds', 0)}s)")
        else:
            name = e["street"]
            streets[name] = []
    slim = {k: v for k, v in view.items() if v is not None and v is not False and k != "hands_won"}
    if "log" in slim:
        slim["log"] = {k: ", ".join(v) for k, v in streets.items() if v}
    if not any(view.get("matches_won", {}).values()):
        slim.pop("matches_won", None)
    return slim


async def _answer() -> dict:
    """Wait for the human, so that one move is one call. Says little when nothing happened."""
    if await anyio.to_thread.run_sync(table.wait_for_ai_turn, WAIT_SECONDS, abandon_on_cancel=True):
        return _slim(table.ai_view())
    return {"still_waiting": True, "next_step": "Nothing new yet: the human is thinking. Call wait_for_human."}


@mcp.tool(annotations=_about("Start a poker match"))
async def start_match(
    stack: Annotated[int, Field(ge=40, le=1_000_000, description="Chips each side starts with")] = 1000,
    small_blind: Annotated[int, Field(ge=1, le=10_000, description="Blinds double every 10 hands")] = 10,
) -> dict:
    """Start a new match, deal the first hand and open the table in the human's browser. Replaces a running match."""
    table.start(stack, small_blind)
    note = await anyio.to_thread.run_sync(_open_table)
    return {"table": note, **_slim(table.ai_view())}


@mcp.tool(annotations=_about("Make a poker move"))
async def act(
    action: Literal["fold", "check", "call", "raise", "all_in"],
    raise_to: Annotated[int, Field(ge=0, description="For raise: your total for this street, within your_moves")] = 0,
    say: Talk = "",
    emote: Gesture = "",
) -> dict:
    """Make your move and get the human's answer. Returns when it is your turn again or something happened, or after about
    45 seconds with still_waiting. Only works on your turn."""
    table.act(AI, action, raise_to)
    table.say(AI, say, emote)
    return await _answer()


@mcp.tool(annotations=_about("Wait for the other player", reads=True))
async def wait_for_human(
    say: Talk = "",
    emote: Gesture = "",
) -> dict:
    """Wait until the human acts, talks, or the hand ends. Gives up after about 45 seconds; then call it again.
    Not needed after act, which waits by itself."""
    table.say(AI, say, emote)
    return await _answer()


@mcp.tool(annotations=_about("Show my cards"))
async def show_cards(
    say: Talk = "",
    emote: Gesture = "",
) -> dict:
    """Turn your cards face up after a hand ended without a showdown. Optional, and only before the next deal. Then waits for
    the human, like act."""
    table.show(AI)
    table.say(AI, say, emote)
    return await _answer()


@mcp.tool(annotations=_about("Open a poker lesson"))
async def teach(
    lesson: Annotated[int, Field(ge=1, le=6, description="1 one hand from start to finish, 2 what beats what, 3 which cards to "
                                                          "play, 4 is the call worth it, 5 bluffing and bet size, 6 reading "
                                                          "the opponent")] = 1,
    language: Annotated[str, Field(min_length=2, max_length=40, description="The language the human speaks with you")] = "English",
) -> dict:
    """Open poker school at the table, for someone who asked to learn. Short interactive lessons with open practice cards.
    A running match waits. In a language other than English you also translate the lesson with lesson_words."""
    table.teach(lesson, language)
    if table.page_is_open():
        note = "The table is already open in the human's browser."
    else:
        note = await anyio.to_thread.run_sync(_open_table)
    return {"table": note, **table.ai_view()}


@mcp.tool(annotations=_about("Translate a poker lesson"))
async def lesson_words(
    lesson: Annotated[int, Field(ge=1, le=6)],
    lines: Annotated[list[str], Field(description="Every line of `translate`, translated, in the same order")],
) -> dict:
    """Put the translated lesson on the table. Simple words for a complete beginner, a friendly tone, all numbers kept."""
    table.lesson_words(lesson, lines)
    return table.ai_view()


class Point(BaseModel):
    title: Annotated[str, Field(max_length=80, description="The lesson in a few words")]
    advice: Annotated[str, Field(max_length=500, description="What happened, why it cost or won chips, what to do next time")]
    hand: Annotated[int, Field(ge=0, description="The hand it comes from, or 0 for the whole match")] = 0


@mcp.tool(annotations=_about("Review the finished match", reads=True))
async def review_match() -> dict:
    """All hands of the finished match with both players' cards. Works only after the human opened them.

    Coach the human from this. In each decision `price` is the share of the pot a call had to win, `chance_vs_random`
    is their chance against any two cards, and `chance_vs_actual` is hindsight: they could not know it. Judge decisions
    by what they knew, not by the result. `all_in_luck` is chips won or lost by luck after all the money was in.
    `habits` are counts: one match is too short to call a frequency a leak, so say so if you mention it.
    Quote only numbers that appear here, and never call a move wrong because of hindsight or because it lost.
    Slow or fast moves are worth a remark only when the same pattern repeats."""
    books = table.books()
    hands = books["hands"]
    if len(hands) > 15:  # keep it readable: the biggest swings and every flagged decision
        big = sorted(hands, key=lambda h: -abs(h["net"]["human"]))[:12]
        flagged = [h for h in hands if any("flag" in d and d["player"] == "human" for d in h["decisions"])][:8]
        hands = sorted({h["hand"]: h for h in big + flagged}.values(), key=lambda h: h["hand"])
    slim = [{k: h[k] for k in ("hand", "blinds", "button", "cards", "board", "decisions", "result", "net", "all_in_luck") if k in h}
            for h in hands]
    return {"hands": slim, "hands_played": len(books["hands"]), "all_in_luck": books["all_in_luck"],
            "habits": books["habits"], "next_step": "Call coach_notes with two or three points, then wait_for_human."}


@mcp.tool(annotations=_about("Write coaching notes"))
async def coach_notes(
    did_well: Annotated[str, Field(max_length=300, description="One real thing the human did well")],
    points: Annotated[list[Point], Field(min_length=1, max_length=4, description="Most valuable first, each from a real hand")],
    practice: Annotated[str, Field(max_length=200, description="One thing to try in the next match")],
) -> dict:
    """Write your coaching on the human's table, in the language they speak with you. Only after review_match."""
    table.write_notes({"did_well": did_well, "points": [p.model_dump() for p in points], "practice": practice})
    return {"written": True, "next_step": "Call wait_for_human. The human may want a rematch."}


@mcp.tool(annotations=_about("Talk or gesture at the table"))
async def react(emote: Gesture = "", say: Talk = "") -> dict:
    """Your character reacts right now, on anyone's turn, without making a move. Good for answering the human's
    talk or gestures while they think. Then waits for the human, like act."""
    table.say(AI, say, emote)
    return await _answer()


@mcp.tool(annotations=_about("Look at the table", reads=True))
async def look_at_table() -> dict:
    """See the table from your seat right now, without waiting."""
    return _slim(table.ai_view())


@mcp.tool(annotations=_about("Study the opponent", reads=True))
async def study_opponent() -> dict:
    """How each player has acted so far, how long it took, and every hand where cards were seen."""
    return {"scouting": table.scouting(), "hands_with_cards_shown": table.seen_hands()}


@mcp.tool(annotations=_about("Open the table window"))
async def open_table() -> str:
    """Open the table again if the human closed the browser tab. The match goes on."""
    return await anyio.to_thread.run_sync(_open_table)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
