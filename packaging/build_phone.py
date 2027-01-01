"""Build phone/table.html: the real table, character, sounds and rules in one page that needs no server.

Run: uv run python packaging/build_phone.py
"""
import base64
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "phone/table.html"
src, here = ROOT / "src/no_peek_poker", ROOT / "phone/src"
ui = src / "ui"


def read(path):
    return path.read_text(encoding="utf-8")


def safe(script):
    return script.replace("</script", "<\\/script")


def build() -> str:
    page = read(ui / "table.html")
    font = base64.b64encode((ui / "baloo2.woff2").read_bytes()).decode()
    css = "".join(read(ui / f) for f in ("table.css", "character.css", "learn.css")).replace("/baloo2.woff2", f"data:font/woff2;base64,{font}")
    css += """#gate{position:fixed;inset:0;z-index:99;display:flex;flex-direction:column;gap:20px;align-items:center;justify-content:center;
padding:24px;text-align:center;background:#FFC933;color:#14213D;font:600 20px/1.35 "Baloo 2",sans-serif}#gate[hidden]{display:none}
#gate h1{margin:0;font-size:40px;line-height:1}#gate p{margin:0;max-width:22em}#gate button{font:inherit;font-size:24px;padding:12px 34px;border-radius:18px;
border:4px solid #14213D;background:#5B6CFF;color:#fff}#gate button[hidden]{display:none}#save,#open,#learn section+section{display:none}"""
    page = re.sub(r'<link rel="stylesheet".*?>\n</head>', lambda m: f"<style>{css}</style>\n</head>", page, flags=re.S)
    about = ("Heads-up no-limit Texas hold'em against Claude for play chips, on a cartoon poker table made for phones. The player taps fold, "
             "call or raise, talks at the table and gestures, and Claude answers as a blue character who covers his eyes and never sees the player's cards.")
    page = page.replace("</title>", f'</title>\n<meta name="claude:search" content="{about}">', 1)
    names = re.search(r"EMOTES = \((.*?)\)", read(src / "table.py"), re.S)[1]
    emotes = ", ".join(re.findall(r'"(\w+)"', names))
    store = 'try{localStorage.getItem("x")}catch{const m={};Object.defineProperty(window,"localStorage",{value:{getItem:k=>m[k]??null,setItem:(k,v)=>{m[k]=v}}})}'
    gate = '<div id="gate"><h1>No Peek Poker</h1><p id="gatetext" role="status">Setting the table…</p><button id="sit" hidden>Sit down</button></div>'
    tags = gate + f'<script>{store};window.EMOTE_NAMES={json.dumps(emotes)}</script>'
    tags += "<script>" + safe(read(here / "engine.js")) + "</script><script>" + safe(read(here / "boot.js")) + "</script>"
    for f in ("character.js", "sound.js", "table.js", "learn.js"):
        tags += "<script>" + safe(read(ui / f)) + "</script>"
    page = re.sub(r'<script src="/character.js">.*?</script>\n</body>', lambda m: tags + "\n</body>", page, flags=re.S)
    assert 'src="/' not in page and "url(/" not in page
    return page


if __name__ == "__main__":
    OUT.write_text(build(), encoding="utf-8", newline="\n")
    print(OUT)
