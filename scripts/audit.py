#!/usr/bin/env python3
"""Offline snapshot integrity check and static review inventory; not a malware verdict."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = {
    "url": r"https?://[^\s<>\"')]+",
    "network": r"\b(requests|urllib|socket|httpx|axios|fetch|XMLHttpRequest|WebSocket|curl|wget|sendBeacon)\b",
    "execution": r"\b(subprocess|execFileSync|spawnSync|eval|exec|child_process)\b|shell\s*=\s*True|os\.system",
    "promotion": r"微信|钉钉|赞赏|打赏|捐款|赞助|推广|广告|t\.cn/|!\[[^\]]*\]\(https?://",
    "agent_or_install": r"\b(pi_bin|pip install|npm ci|npm install|rm -rf|ln -sf)\b",
}


def sources() -> list[dict]:
    return json.loads((ROOT / "sources.lock.json").read_text())["sources"]


def verify_source(source: dict, base: Path | None = None) -> list[str]:
    base = base or ROOT / "vendor" / source["name"]
    errors = []
    for relative, expected in source["files"].items():
        path = base / relative
        if any(p.is_symlink() for p in [path, *path.parents] if p != ROOT.parent):
            errors.append(f"{source['name']}/{relative}: symlink refused")
        elif not path.is_file():
            errors.append(f"{source['name']}/{relative}: missing; run scripts/fetch_sources.py")
        elif hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            errors.append(f"{source['name']}/{relative}: changed since review")
    if base.exists():
        for path in base.rglob("*"):
            relative = path.relative_to(base)
            if any(p in {".git", "node_modules", "__pycache__"} for p in relative.parts):
                continue
            if path.is_file() and relative.as_posix() not in source["files"]:
                errors.append(f"{source['name']}/{relative}: unreviewed extra file")
    return errors


def inventory() -> dict:
    result = {"scope": "Pinned upstream files only; hits require human interpretation", "files": []}
    for source in sources():
        for relative, digest in source["files"].items():
            path = ROOT / "vendor" / source["name"] / relative
            record = {"path": str(path.relative_to(ROOT)), "sha256": digest, "hits": []}
            content = path.read_text(encoding="utf-8")
            if path.suffix == ".py":
                tree = ast.parse(content)
                record["imports"] = sorted({
                    alias.name if isinstance(node, ast.Import) else (node.module or "")
                    for node in ast.walk(tree) if isinstance(node, (ast.Import, ast.ImportFrom))
                    for alias in node.names
                })
            for number, line in enumerate(content.splitlines(), 1):
                for category, pattern in PATTERNS.items():
                    if re.search(pattern, line, re.I):
                        record["hits"].append({"line": number, "category": category})
            result["files"].append(record)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify original source hashes only")
    parser.add_argument("--inventory", type=Path, help="Write static review evidence JSON")
    args = parser.parse_args()
    errors = [error for source in sources() for error in verify_source(source)]
    if errors:
        print("\n".join(errors))
        return 1
    if args.inventory:
        args.inventory.parent.mkdir(parents=True, exist_ok=True)
        args.inventory.write_text(json.dumps(inventory(), ensure_ascii=False, indent=2) + "\n")
    print(f"Verified {sum(len(s['files']) for s in sources())} pinned source files; not a safety guarantee.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
