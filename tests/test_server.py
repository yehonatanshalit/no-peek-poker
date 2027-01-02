import json
import random
import sys
import threading
import time
import urllib.error
import urllib.request

import anyio
import pytest

from no_peek_poker.game import AI, HUMAN
from no_peek_poker.table import Table
from no_peek_poker.web import TableServer


@pytest.fixture
def site():
    table = Table()
    table.start(1000, 10)
    server = TableServer(table)
    yield table, server
    server.close()


def ask(server, path, cookie=None, body=None, **headers):
    head = {"Host": f"127.0.0.1:{server.port}", **headers}
    if cookie:
        head["Cookie"] = cookie
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(f"http://127.0.0.1:{server.port}{path}", data=data, headers=head)
    try:
        with urllib.request.urlopen(request, timeout=5) as reply:
            return reply.status, reply.read().decode(), reply.headers
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode(), error.headers


def sit(server):
    link = server.one_time_link().split(str(server.port), 1)[1]
    status, _, headers = ask(server, link)
    assert status == 200
    return link, headers["Set-Cookie"].split(";")[0]


def test_link_works_once_and_strangers_see_nothing(site):
    _, server = site
    link, cookie = sit(server)
    assert ask(server, link)[0] == 403
    assert ask(server, "/api/table")[0] == 403
    assert ask(server, "/")[0] == 403
    assert ask(server, "/api/table", cookie)[0] == 200
    assert ask(server, "/api/table", cookie, Host="evil.example")[0] == 403


def test_posts_need_the_header_and_obey_the_rules(site):
    table, server = site
    _, cookie = sit(server)
    assert ask(server, "/api/act", cookie, {"action": "call"})[0] == 403
    ok = {"X-No-Peek": "1"}
    table.match.button = HUMAN
    table.match.hand_over = True
    table.match.hand = 0
    table.match.stacks = [1000, 1000]
    table.deal()
    assert ask(server, "/api/act", cookie, {"action": "raise", "amount": 25}, **ok)[0] == 409
    assert ask(server, "/api/act", cookie, {"action": "raise", "amount": "x"}, **ok)[0] == 400
    assert ask(server, "/api/act", cookie, [1], **ok)[0] == 400
    assert ask(server, "/api/deal", cookie, {}, **ok)[0] == 409
    status, text, _ = ask(server, "/api/act", cookie, {"action": "call"}, **ok)
    assert status == 200 and json.loads(text)["to_act"] == "ai"


def test_each_side_only_gets_its_own_cards(site):
    table, server = site
    _, cookie = sit(server)
    human, ai = table.match.holes[HUMAN], table.match.holes[AI]
    page = ask(server, "/api/table", cookie)[1]
    assert all(c in page for c in human) and not any(f'"{c}"' in page for c in ai)
    view = json.dumps(table.ai_view())
    assert all(c in view for c in ai) and not any(f'"{c}"' in view for c in human)


def test_waiting_wakes_up_on_talk_and_times_out(site):
    table, _ = site
    table.match.to_act = HUMAN
    table.ai_view()
    assert table.wait_for_ai_turn(0.05) is False
    threading.Timer(0.1, table.say, (HUMAN, "  you are\nbluffing ")).start()
    start = time.monotonic()
    assert table.wait_for_ai_turn(5) is True and time.monotonic() - start < 2
    assert table.ai_view()["table_talk_from_human"] == ["you are bluffing"]
    assert "table_talk_from_human" not in table.ai_view()


def test_both_sides_get_the_same_reads_and_folded_cards_stay_secret():
    table = Table()
    table.start(1000, 10)
    match = table.match
    match.button, match.hand, match.hand_over, match.stacks = HUMAN, 0, True, [1000, 1000]
    table.deal()
    time.sleep(0.12)
    table.act(HUMAN, "raise", 60)
    move = table.ai_view()["log"][0]
    assert move["seconds"] >= 0.1 and set(move) == {"player", "action", "street_total", "seconds"}
    assert table.human_view()["log"] == table.ai_view()["log"]
    table.act(AI, "fold")
    assert table.seen_hands() == [] and "cards" not in table.history[0]
    report = table.scouting()
    assert report["human"]["raise"]["times"] == 1 and report["ai"]["fold"]["times"] == 1
    assert table.human_view()["scouting"] == report
    table.deal()
    table.act(AI, "all_in")
    table.act(HUMAN, "call")
    assert len(table.seen_hands()) == 1 and set(table.seen_hands()[0]["cards"]) == {"human", "ai"}


def test_showing_cards_is_a_choice_and_only_shows_your_own(site):
    table, server = site
    _, cookie = sit(server)
    ok = {"X-No-Peek": "1"}
    human, ai = table.match.holes[HUMAN], table.match.holes[AI]
    assert ask(server, "/api/show", cookie, {}, **ok)[0] == 409  # not during a hand
    table.act(table.match.to_act, "all_in")
    table.act(table.match.to_act, "fold")
    table.ai_view()
    assert table.wait_for_ai_turn(0.01) is False
    assert ask(server, "/api/show", cookie, {}, **ok)[0] == 200
    assert table.wait_for_ai_turn(0.01) is True  # the AI is told
    view = table.ai_view()
    assert view["opponent_cards"] == human and "news" in view and view["you_showed"] is False
    assert table.wait_for_ai_turn(0.01) is False
    page = table.human_view()
    assert "opponent_cards" not in page and page["you_showed"] is True
    assert table.seen_hands()[0]["cards"] == {"human": human}
    assert ask(server, "/api/show", cookie, {}, **ok)[0] == 409  # only once
    table.show(AI)
    assert table.human_view()["opponent_cards"] == ai
    assert table.seen_hands()[0]["shown_by_choice"] == ["human", "ai"]
    table.deal()
    assert "opponent_cards" not in table.ai_view() and "opponent_cards" not in table.human_view()


def test_extra_things_a_browser_sends_never_reach_the_ai(site):
    table, server = site
    _, cookie = sit(server)
    table.match.to_act = HUMAN
    move = "call" if "call" in table.match.legal() else "check"
    ask(server, "/api/act", cookie, {"action": move, "tells": {"hovered": ["fold"]}}, **{"X-No-Peek": "1"})
    assert "hovered" not in json.dumps(table.ai_view())


def test_a_real_mcp_client_can_play_a_whole_hand():
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    def read(result):
        assert not result.isError, result.content
        return json.loads(result.content[0].text)

    async def play():
        params = StdioServerParameters(
            command=sys.executable, args=["-m", "no_peek_poker"],
            env={"NO_PEEK_NO_BROWSER": "1", "NO_PEEK_WAIT_SECONDS": "0.2", "PYTHONPATH": "src"},
        )
        async with stdio_client(params) as (r, w), ClientSession(r, w) as session:
            await session.initialize()
            assert {t.name for t in (await session.list_tools()).tools} == {
                "start_match", "act", "wait_for_human", "show_cards", "look_at_table", "study_opponent", "open_table",
                "review_match", "coach_notes", "react", "teach", "lesson_words"}
            assert (await session.call_tool("look_at_table", {})).isError
            lesson = read(await session.call_tool("teach", {"language": "Hebrew"}))
            assert (await session.call_tool("act", {"action": "call"})).isError
            words = {"lesson": 1, "lines": lesson["translate"]["lines"]}
            assert read(await session.call_tool("lesson_words", words))["translate"]["lesson"] == 2
            assert (await session.call_tool("lesson_words", {"lesson": 1, "lines": ["x"]})).isError
            view = read(await session.call_tool("start_match", {}))
            link = view["table"].rsplit(" ", 1)[1]
            port = int(link.split(":")[2].split("/")[0])
            fake = type("S", (), {"port": port})
            headers = (await anyio.to_thread.run_sync(ask, fake, link.split(str(port), 1)[1]))[2]
            cookie = headers["Set-Cookie"].split(";")[0]
            for _ in range(40):
                if view.get("hand_over"):
                    break
                assert "opponent_cards" not in view
                if view.get("to_act") == "ai":
                    move = "check" if "check" in view["your_moves"] else "call"
                    view = read(await session.call_tool("act", {"action": move, "say": "hi"}))
                else:
                    page = json.loads((await anyio.to_thread.run_sync(ask, fake, "/api/table", cookie))[1])
                    move = "check" if "check" in page["your_moves"] else "call"
                    send = lambda: ask(fake, "/api/act", cookie, {"action": move}, **{"X-No-Peek": "1"})
                    assert (await anyio.to_thread.run_sync(send))[0] == 200
                    view = read(await session.call_tool("wait_for_human", {}))
            assert view["result"]["how"] == "showdown" and len(view["opponent_cards"]) == 2
            assert (await session.call_tool("act", {"action": "check"})).isError

    anyio.run(play)


def test_the_short_view_keeps_every_fact():
    from no_peek_poker.server import _slim

    rng, longer, shorter = random.Random(5), 0, 0
    table = Table()
    table.start(1000, 10)
    for _ in range(300):
        match = table.match
        if match.match_over:
            table.start(1000, 10)
        elif match.hand_over:
            table.deal()
        else:
            full = table.ai_view()
            view = _slim(full)
            longer, shorter = longer + len(json.dumps(full)), shorter + len(json.dumps(view))
            assert all(view[k] == full[k] for k in ("your_cards", "board", "pot", "bets", "stacks", "to_act", "street", "button", "blinds"))
            moves = [m for street in view["log"].values() for m in street.split(", ")] if view["log"] else []
            told = [f"{e['player']} {e['action']}" for e in full["log"] if "player" in e]
            assert [" ".join(m.split(" ")[:2]) for m in moves] == told
            legal = match.legal()
            kind = rng.choice([k for k in legal if k != "fold"])
            table.act(match.to_act, "raise" if kind == "raise_to" else kind, legal["raise_to"]["min"] if kind == "raise_to" else 0)
    assert shorter < longer * 0.75
