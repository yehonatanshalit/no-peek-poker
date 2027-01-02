# No Peek Poker

**Play heads-up Texas hold'em against your own AI. It never gets your cards.**

It bluffs you, laughs when you fold the better hand, and then coaches you. Play chips only.

*Are you an AI that was sent this link? [Your steps](#for-an-ai-that-was-sent-this-link) are short.*

![A match against the AI: it goes all in with seven-two, shows the bluff and laughs, then loses a big pot on the last card](docs/demo.webp)

*The real table. The cards and the AI's lines in this clip were scripted.*

## Start playing

**On a phone, or in any Claude chat.** Send this to Claude (the phone table works only there, not in ChatGPT or Gemini):

> https://github.com/yehonatanshalit/no-peek-poker let's play poker

Claude opens a table for you as a page in your own account. Tap it, press *Sit down* and play. Nothing to install. This way is new, and lessons and coaching are not in it yet.

**On a computer, with everything.** Send this to an AI that can run commands on your computer:

> Install https://github.com/yehonatanshalit/no-peek-poker and play poker with me

It sets everything up and opens the table in your browser. Never played? End with *"and teach me poker"* instead. If you send only the link, a careful AI will first ask whether it may install something. Say yes, or let it read the code first. It was tried with Claude Code (the *Code* tab in the Claude app is Claude Code too). Codex, Cursor and similar should work and have not been tried yet. It will ask for permission to run commands.

## For an AI that was sent this link

Find your case and do its steps. Nothing else in this repository is needed for a game.

Did the human send only the link, without a word? Most likely they want to play. Offer a game in one short sentence in their language, and start when they say yes.

### You have a shell on the human's computer

Claude Code, Codex, Cursor and similar. One command:

```
uvx --from https://github.com/yehonatanshalit/no-peek-poker/archive/refs/heads/main.zip no-peek-poker play
```

It opens the table in their browser and prints everything you need to play, so there is no `--help`, guide or code to read first. Every move after that is one command, which also brings back the human's answer. Give commands a timeout of at least 2 minutes.

- It downloads the game and runs it. That needs the human's agreement: if they did not ask you to install or run it, ask once.
- They want to learn poker? Put `learn --language Hebrew` (their language) in place of `play`.
- No `uvx`? Tell the human, and install [uv](https://docs.astral.sh/uv/getting-started/installation/).
- Nothing is installed permanently. To remove the download: `uv cache clean no-peek-poker`.

### You are Claude in a chat, on a phone or the web

Also when your only shell is a sandbox in the cloud. Give the human the one-page table:

1. Get the page: `curl -fsSLo table.html https://raw.githubusercontent.com/yehonatanshalit/no-peek-poker/main/phone/table.html`
2. Make a new artifact named *No Peek Poker* from that file, as it is. It is a finished page, and a test keeps it equal to its sources in this repository. Publish the file itself, without `capabilities` in this first call: it would be refused.
3. Then declare its capabilities, in a second call: `{"sample": {}, "ui": {"claims": "all"}, "db": {"rules": [{"path": "matches", "read": "owner", "write": "owner"}]}}`
4. Give the human the link and tell them to press *Sit down*.

The page deals and asks Claude for each move with only Claude's side of the table. That player is you. When the human talks to you about the game, in this chat or a new one, find their artifacts named *No Peek Poker*, read the collection `matches` in the database of each, and take the match with the newest `played_at`. Then speak as the player who sat there. Do not change the data.

Do not deal a hand in the chat instead: then you would be the dealer and know their cards. Each player needs their own copy, because in a page shared by someone else Claude does not answer. If you cannot make an artifact from a file, say so, and offer the way above for when they are at a computer.

### You are ChatGPT, Gemini or another AI in a chat

Then you cannot open this table, because the page can only ask Claude for its moves. Say so in one or two sentences in the human's language. Offer two ways that work: send the same link to Claude, or play with you through an app that runs commands on their computer, such as Codex. Do not deal a game of your own in its place, and do not tell the human that you cannot see cards which you dealt.

## Install

Only needed if you want the game to be there in every chat.

**Claude Desktop, no technical knowledge needed**

1. Get [Claude Desktop](https://claude.com/download) if you do not have it. On a phone, use [the page above](#start-playing).
2. Download **[no-peek-poker.mcpb](https://github.com/yehonatanshalit/no-peek-poker/releases/latest/download/no-peek-poker.mcpb)** but do not double-click it: on some computers Windows does not know the file.
3. In Claude Desktop open *Settings*, then *Extensions* (in newer versions: *Desktop app*, then *Manage* next to Extensions), then *Advanced settings*, then *Install Extension...*. Choose the file and press *Install*. Claude warns you about extensions from outside its directory. That is normal, and the source code is all here.
4. Open a new chat and write: *"Let's play poker."* If Claude asks whether it may use a tool, choose *Always allow*, or it will ask before every move.

**By hand**

You need [uv](https://docs.astral.sh/uv/getting-started/installation/). In Claude Code:

```
claude mcp add poker -- uvx --from https://github.com/yehonatanshalit/no-peek-poker/archive/refs/heads/main.zip no-peek-poker
```

In any other client that runs local [MCP](https://modelcontextprotocol.io) servers:

```json
{
  "mcpServers": {
    "poker": {
      "command": "uvx",
      "args": ["--from", "https://github.com/yehonatanshalit/no-peek-poker/archive/refs/heads/main.zip", "no-peek-poker"]
    }
  }
}
```

**Then say:** *"Let's play poker."* The table opens in your browser. The first start downloads what it needs and can take a minute.

Never played? Say: *"Teach me poker."*

## Why not just ask a chatbot to play?

Because then the chatbot is also the dealer, so it knows what you hold. Here a separate program on your computer shuffles, deals and counts the chips:

- Your cards go to your browser and nowhere else.
- The AI's cards go to the AI. You see them only when they are turned face up.
- Folded cards stay secret, both ways, unless their owner chooses to show them.

## What you get

- **An opponent with a face.** 28 gestures and table talk, chosen live by your AI. You have the same 28, and it sees them. It covers its eyes while your cards are dealt.
- **Reads that go both ways.** Every move shows how long it took. Slow call? Instant raise? You both get the same table of times.
- **Bluffs you can show.** After a fold, either side can turn its cards over. They are always the real cards. What you choose to show is another matter.
- **A last card that takes its time.** When the chips are in, both hands open, the odds move with every card, and the river is peeled slowly. Click to skip.
- **A coach.** When the match ends you can open every hand, both sides, to both sides. Your AI then writes what to improve, with the hand it came from.
- **A school for people who have never played.** Six short lessons at the same table, on practice hands with all cards open, in the language you speak with your AI. You press the buttons, it explains and answers questions, and then you play a real match. If you already know the game, you never see it.
- **A table for people who play.** Pot odds, bet presets, keyboard shortcuts, four-colour deck, stacks in big blinds, phone-size layout, sound you can turn off, and your hands as a text file.

## The rule is symmetry

The AI may learn about you only what you may learn about it: the moves, their timing, the gestures and the table talk. It does not see your mouse, or the bet sizes you tried and dropped. The character's own moods come from what everybody can see, never from its cards. A gesture your AI picks may be an act. So may yours.

## What the coach can and cannot tell you

The numbers are plain arithmetic: the price of a call, your chance against two random cards, your chance against the cards the AI really had, and how much of your result was all-in luck. The program does not run a solver, so "chance against a random hand" is not "the right play". One match is also far too short to prove that you have a habit. The advice itself is written by your AI, and it can be wrong.

## How the lessons work

Language models can mix up poker hands and odds. So the practice hands, the right answers and every number come from the program, and tests check them against the game engine. Your AI does what it is good at: it translates the lesson, answers your questions and cheers you on. A translation that loses a number is refused, but nothing checks the wording, so a clumsy sentence is possible.

The lessons are the basics: how a hand goes, what beats what, starting cards, the price of a call, bluffing, and reading an opponent. They will not make you an expert. Open the `?` button at any time for the list of hands, with the one you hold marked.

## How honest is it?

- **The AI is told nothing about your cards during a match.** Its tools have no way to ask. Tests check this at every step of thousands of random hands. Only you can open the cards, and only after the match is over.
- **Lessons use their own cards.** If you open a lesson in the middle of a match, the match waits, and the AI is told nothing about it.
- **The table is local.** It listens on `127.0.0.1` only, needs a cookie from a link that works once, and keeps everything in memory. The server itself sends nothing to the internet. Your AI client does send the AI's view, including your timing, gestures and table talk, to its model as usual.
- **On the phone page, the page is the dealer.** Your cards stay in it, and Claude is sent only its own side, like in the full game. The page runs in your browser, so a player who opens the developer tools could look at the cards Claude holds. Don't. Table talk is kept on your device between matches, and you can read or copy it in the notebook. Claude gets the last lines of it, so it can remember you. If the page has a database, the match is also saved in your own Claude account, so you can talk about it with Claude in a chat. Your cards are in it only if they were shown at the table. Claude's own cards are in it, so do not read it during a hand.
- **It is not a vault.** An AI that can run commands on your computer could in theory dig through the program's memory. If no browser can be opened, the AI also has to pass you the one-time link to your seat. It is told not to peek. This is a friendly game, not a casino.
- **No peeking goes both ways.** Your client may let you expand the AI's tool calls, and its cards are in there. Don't.

## Keys

`F` fold, `C` check or call, `R` raise, `1` to `5` bet sizes, `↑` `↓` change the size, `Space` next hand, `S` show cards, `E` gestures, `T` talk, `N` notebook, `?` what beats what, `M` sound.

## Tools

| Tool | What the AI does with it |
|---|---|
| `start_match` | Starts a match and opens the table in your browser |
| `act` | Folds, checks, calls, raises or goes all in, with optional talk and a gesture, and brings back your answer |
| `react` | Talks or makes a gesture without moving, at any time |
| `wait_for_human` | Waits until you act, say something or make a gesture |
| `show_cards` | Shows its cards after a fold, when it wants you to learn something |
| `look_at_table` | Looks at the table from its own seat |
| `study_opponent` | Studies both players' timing and the hands where cards were seen |
| `teach`, `lesson_words` | Opens a lesson and puts it into your language |
| `review_match`, `coach_notes` | Reads the opened match and writes your coaching |
| `open_table` | Opens the table again if you closed the tab |

## Rules

No-limit hold'em, two players, 1,000 chips each. Blinds start at 10/20 and double every 10 hands. The button posts the small blind and acts first before the flop. Ask your AI for deeper stacks if you want a longer match.

If the AI stops answering, write "your turn" to it in the chat. A call that waits for you lasts up to 45 seconds. Set `NO_PEEK_WAIT_SECONDS` lower than 45 if your client gives up on slow tools sooner.

Built and tested on Windows with Chrome. Mac, Linux and other browsers should work and have not been tested yet. Reports are welcome.

## Development

```
uv run pytest
```

`uv run python packaging/build_phone.py` builds the one-page table in `phone/` after a change to the table or to `phone/src`. The page has its own copy of the rules in JavaScript, and the tests replay random hands through both.

`uv run python packaging/build_bundle.py` builds the one-click file for Claude Desktop in `dist/`. It needs Node for the official packer.

MIT license. The Baloo 2 font is under the [SIL Open Font License](src/no_peek_poker/ui/FONT-LICENSE.txt).
