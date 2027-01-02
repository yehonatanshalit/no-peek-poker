# For AI agents

## The human wants to play poker with you

Do not read the code. Run this and follow what it prints:

```
uvx --from https://github.com/yehonatanshalit/no-peek-poker/archive/refs/heads/main.zip no-peek-poker play
```

No shell on the human's computer? The steps for a chat are in the [README](README.md#for-an-ai-that-was-sent-this-link).

## The human wants to change the code

- Tests: `uv run pytest`. The phone tests also need Node.
- After a change in `src/no_peek_poker/ui` or `phone/src`: `uv run python packaging/build_phone.py`.
- The rules exist twice, in `src/no_peek_poker/game.py` and `phone/src/engine.js`. Change both; a test compares them.
- Symmetry comes first. The AI may learn about the human only what the human may learn about the AI: moves, seconds, gestures, talk, and cards that were face up. Never send it hidden cards, mouse movement or bets that were tried and dropped.
- Play chips only.
