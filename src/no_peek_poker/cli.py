"""Play from a shell, for an AI that can run commands but has no MCP connection yet.

The table lives in a background process. Each command is one tool call to it, and prints only what the AI may see.
"""
from __future__ import annotations

import argparse
import getpass
import hashlib
import hmac
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler
from pathlib import Path

START_SECONDS = 90  # the first start on a slow computer
IDLE_SECONDS = 3 * 3600  # a forgotten table closes itself
GUIDE = """\
This is everything you need. No --help, no source code. The human plays in the browser window that opened; you play from the shell.
Every command starts with: {me}
Each one waits for the human by itself, up to 100 seconds, and returns when it is your turn. Give it a timeout of 2 minutes or more.

  act fold|check|call|all_in               make a move and get the human's answer
  act raise --to 60 --say "..." --emote smug      --say and --emote are optional, also for wait, react and show
  wait                                     after a hand ends, and whenever you get still_waiting
  react --emote laugh --say "..."          talk or gesture without moving
  show                                     show your cards after a fold
  look | study                             the table now | timing and shown hands of both players
  review, then notes --file x.json         coaching, only after the human opened all cards
  learn --language Hebrew                  lessons, for someone who asked to learn
  words 1 --file x.json                    a translated lesson, as a JSON list of lines (UTF-8)
  play | open | stop                       new match | open the window again | close the table

Keep going by yourself, move after move, until the match ends or the human wants to stop. Do not ask in chat between moves.
Below, tool names mean these commands: wait_for_human = wait, show_cards = show, teach = learn, lesson_words = words,
study_opponent = study, review_match = review, coach_notes = notes.
Gestures: {emotes}

{rules}"""


def _state_file() -> Path:
    user = hashlib.sha256(getpass.getuser().encode()).hexdigest()[:10]
    return Path(os.environ.get("NO_PEEK_STATE") or Path(tempfile.gettempdir()) / f"no-peek-poker-{user}.json")


# ---- the background table ---------------------------------------------------------
def serve() -> None:
    """Holds the table. Listens on 127.0.0.1 and answers only to the key in the state file."""
    import anyio

    from .server import mcp, table
    from .web import LocalServer

    key, used = secrets.token_urlsafe(32), [time.monotonic()]

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args) -> None:
            pass

        def do_POST(self) -> None:
            if not hmac.compare_digest(self.headers.get("X-Key", "").encode(), key.encode()):
                return self.send_error(403)
            used[0] = time.monotonic()
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if body["tool"] == "stop":
                self._answer(200, "The table is closed.")
                threading.Thread(target=http.shutdown).start()
                return
            try:
                result = anyio.run(mcp.call_tool, body["tool"], body["args"])
                blocks = result[0] if isinstance(result, tuple) else result
                self._answer(200, "\n".join(b.text for b in blocks))
            except Exception as error:
                self._answer(400, str(error))
            used[0] = time.monotonic()

        def _answer(self, status: int, text: str) -> None:
            data = text.encode()
            self.send_response(status)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    http = LocalServer(("127.0.0.1", 0), Handler)

    def close_when_forgotten() -> None:
        while time.monotonic() - max(used[0], table.page_seen()) < IDLE_SECONDS:
            time.sleep(30)
        http.shutdown()

    threading.Thread(target=close_when_forgotten, daemon=True).start()
    state = _state_file()
    state.unlink(missing_ok=True)
    with os.fdopen(os.open(state, os.O_CREAT | os.O_WRONLY | os.O_EXCL, 0o600), "w") as file:
        json.dump({"port": http.server_address[1], "key": key}, file)
    try:
        http.serve_forever()
    finally:
        try:
            if json.loads(state.read_text())["key"] == key:
                state.unlink()
        except (OSError, ValueError):
            pass


def _launch() -> subprocess.Popen:
    command = [sys.executable, "-m", "no_peek_poker", "_table"]
    quiet = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "close_fds": True}
    if os.name != "nt":
        return subprocess.Popen(command, start_new_session=True, **quiet)
    flags = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
    try:  # outlive the shell of an AI that ends every command together with its children
        return subprocess.Popen(command, creationflags=flags | subprocess.CREATE_BREAKAWAY_FROM_JOB, **quiet)
    except OSError:
        return subprocess.Popen(command, creationflags=flags, **quiet)


# ---- the commands -----------------------------------------------------------------
class NoTable(Exception):
    pass


def _call(tool: str, args: dict | None = None):
    try:
        state = json.loads(_state_file().read_text())
        request = urllib.request.Request(
            f"http://127.0.0.1:{state['port']}", data=json.dumps({"tool": tool, "args": args or {}}).encode(),
            headers={"X-Key": state["key"]})
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=600) as reply:
            text = reply.read().decode()
    except urllib.error.HTTPError as error:
        if error.code == 400:
            sys.exit(f"error: {error.read().decode()}")
        raise NoTable from error
    except (OSError, ValueError, KeyError) as error:
        raise NoTable from error
    try:
        return json.loads(text)
    except ValueError:
        return text


def _open(tool: str, args: dict):
    try:
        return _call(tool, args)
    except NoTable:
        table = _launch()
    end = time.monotonic() + START_SECONDS
    while time.monotonic() < end:
        time.sleep(0.1)
        try:
            return _call(tool, args)
        except NoTable:
            if table.poll() is not None:
                break
    sys.exit("error: The table did not start. Try the MCP installation from the README.")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="no-peek-poker", description="Heads-up poker against an AI. Without a command it "
                                     "is an MCP server on stdio. An AI with a shell starts with: no-peek-poker play")
    commands = parser.add_subparsers(dest="command", required=True)

    def add(name: str, tool: str, about: str, talk: bool = False):
        sub = commands.add_parser(name, aliases=[tool] if tool != name else [], help=about)
        sub.set_defaults(tool=tool)
        if talk:
            sub.add_argument("--say", default="", help="table talk")
            sub.add_argument("--emote", default="", help="a gesture")
        return sub

    play = add("play", "start_match", "start a match and open the table")
    play.add_argument("--stack", type=int, default=1000)
    play.add_argument("--small-blind", type=int, default=10)
    learn = add("learn", "teach", "open the lessons")
    learn.add_argument("--lesson", type=int, default=1)
    learn.add_argument("--language", default="English")
    act = add("act", "act", "make a move", talk=True)
    act.add_argument("action", choices=["fold", "check", "call", "raise", "all_in"])
    act.add_argument("--to", type=int, default=0, help="for raise: your total for this street")
    add("wait", "wait_for_human", "wait for the human", talk=True)
    add("react", "react", "talk or gesture without moving", talk=True)
    add("show", "show_cards", "show your cards after a fold", talk=True)
    for name, tool, about in (("look", "look_at_table", "see the table"), ("study", "study_opponent", "timing and shown hands"),
                              ("review", "review_match", "all hands, after the human opened them"),
                              ("open", "open_table", "open the window again"), ("stop", "stop", "close the table"),
                              ("guide", "guide", "how to play from the shell")):
        add(name, tool, about)
    words = add("words", "lesson_words", "a translated lesson")
    words.add_argument("lesson", type=int)
    words.add_argument("--file", required=True, help="JSON list of lines")
    add("notes", "coach_notes", "your coaching").add_argument("--file", required=True, help="JSON: did_well, points, practice")
    return parser


def _load(path: str):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        sys.exit(f"error: {path}: {error}")


def _me() -> str:
    """How the AI's shell can run this program again. After uvx it is not on the PATH, so the full path is needed."""
    found = shutil.which("no-peek-poker")
    if found and not Path(found).is_relative_to(sys.prefix):
        return "no-peek-poker"
    own = Path(sys.executable).with_name("no-peek-poker.exe" if os.name == "nt" else "no-peek-poker")
    path = own.as_posix() if own.exists() else f"{Path(sys.executable).as_posix()} -m no_peek_poker"
    return path if " " not in str(own) else f'"{own.as_posix()}"   (in PowerShell: & "{own.as_posix()}")'


def _wait(rounds: int = 2):
    """Long enough to save the AI a few empty answers, short enough for the usual 2 minute limit of a shell tool."""
    for _ in range(rounds):
        view = _call("wait_for_human")
        if not (isinstance(view, dict) and view.get("still_waiting")):
            break
    return view


def _guide() -> str:
    from .server import INSTRUCTIONS
    from .table import EMOTES

    return GUIDE.format(me=_me(), emotes=", ".join(EMOTES), rules=INSTRUCTIONS)


def run(argv: list[str]) -> None:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    if argv == ["_table"]:
        return serve()
    given = _parser().parse_args(argv)
    tool, talk = given.tool, {k: getattr(given, k) for k in ("say", "emote") if hasattr(given, k)}
    if tool == "guide":
        return print(_guide())
    try:
        if tool == "start_match":
            view = _open(tool, {"stack": given.stack, "small_blind": given.small_blind})
            print(_guide(), end="\n\n")
            if view["to_act"] == "human" and "link" not in view["table"]:  # a link has to reach the human first
                view = {"table": view["table"], **_wait(1)}
        elif tool == "teach":
            view = _open(tool, {"lesson": given.lesson, "language": given.language})
            print(_guide(), end="\n\n")
        elif tool == "act":
            view = _call(tool, {"action": given.action, "raise_to": given.to, **talk})
        elif tool == "lesson_words":
            view = _call(tool, {"lesson": given.lesson, "lines": _load(given.file)})
        elif tool == "coach_notes":
            view = _call(tool, _load(given.file))
        else:
            view = _call(tool, talk)
        if isinstance(view, dict) and view.get("still_waiting"):
            view = _wait(1)
    except NoTable:
        sys.exit("error: No table is open. Start one with: no-peek-poker play")
    print(view if isinstance(view, str) else json.dumps(view, ensure_ascii=False))
