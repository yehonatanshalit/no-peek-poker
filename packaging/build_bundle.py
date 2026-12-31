"""Build dist/no-peek-poker.mcpb, the file a Claude Desktop user installs from Settings, Extensions.

Needs uv and Node (for the official packer). Run: uv run python packaging/build_bundle.py
"""
import asyncio
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from no_peek_poker.server import mcp

ROOT = Path(__file__).resolve().parents[1]
PACKER = "@anthropic-ai/mcpb@2.1.2"


def main() -> None:
    project = (ROOT / "pyproject.toml").read_text(encoding="utf8")
    manifest = json.loads((ROOT / "packaging/manifest.json").read_text(encoding="utf8"))
    manifest["version"] = re.search(r'^version = "(.+)"', project, re.M).group(1)
    tools = asyncio.run(mcp.list_tools())
    manifest["tools"] = [{"name": t.name, "description": t.annotations.title} for t in tools]
    subprocess.run(["uv", "lock", "--project", str(ROOT)], check=True)
    out = ROOT / "dist/no-peek-poker.mcpb"
    out.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        stage = Path(temp)
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf8")
        shutil.copy(ROOT / "packaging/icon.png", stage)
        for name in ("pyproject.toml", "uv.lock", "README.md", "LICENSE"):
            shutil.copy(ROOT / name, stage)
        shutil.copytree(ROOT / "src", stage / "src", ignore=shutil.ignore_patterns("__pycache__", "*.egg-info"))
        npx = shutil.which("npx")
        subprocess.run([npx, "--yes", PACKER, "validate", str(stage / "manifest.json")], check=True)
        subprocess.run([npx, "--yes", PACKER, "pack", str(stage), str(out)], check=True)
    print(out, f"{out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
