#!/usr/bin/env python3
"""Allowlisted local calculators. JSON to stdout, errors to stderr; no saved readings."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from audit import ROOT, sources, verify_source


def parser() -> argparse.ArgumentParser:
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    tarot = commands.add_parser("tarot")
    tarot.add_argument("--spread", choices=["single", "three", "diamond", "moon", "horseshoe", "celtic"], default="three")
    tarot.add_argument("--seed", type=int)
    tarot.add_argument("--time-factor", choices=["morning", "afternoon", "night"])
    for name in ("bazi", "ziwei"):
        chart = commands.add_parser(name)
        chart.add_argument("--solar", required=True)
        chart.add_argument("--hour", type=int, choices=range(24), required=True)
        chart.add_argument("--minute", type=int, choices=range(60), default=0)
        chart.add_argument("--gender", choices=["male", "female"], required=True)
        chart.add_argument("--birthplace", required=True)
    astro = commands.add_parser("astrology")
    for flag in ("date", "time", "tz"):
        astro.add_argument("--" + flag, required=True)
    for flag in ("lat", "lon"):
        astro.add_argument("--" + flag, type=float, required=True)
    astro.add_argument("--house-system", choices=["Whole Sign", "Placidus", "Equal"], default="Whole Sign")
    astro.add_argument("--confidence", choices=["timed", "approximate", "rectified"], default="timed")
    astro.add_argument("--reading-type", choices=["natal", "transit", "solar_return", "annual_profection"], default="natal")
    for flag in ("target-date", "target-time", "target-tz"):
        astro.add_argument("--" + flag)
    return cli


def build_command(args: argparse.Namespace) -> tuple[str, list[str]]:
    values = vars(args).copy()
    command = values.pop("command")
    if command == "tarot":
        source = "tarot-skill"
        cmd = [sys.executable, "-I", str(ROOT / "vendor" / source / "scripts/draw.py")]
    elif command in {"bazi", "ziwei"}:
        source = "fortune-skill"
        node = shutil.which("node")
        if node is None:
            raise RuntimeError("Node.js is missing; install Node.js 18+ first.")
        if not (ROOT / "vendor" / source / "node_modules/lunar-javascript").is_dir():
            raise RuntimeError("Chart dependencies missing; run ./install.sh --chinese.")
        cmd = [node, str(ROOT / "vendor" / source / "scripts" / f"{command}-chart.mjs")]
    else:
        source = "astrology-skill"
        python = ROOT / ".venv-astro/bin/python"
        if not python.is_file():
            raise RuntimeError("Astrology environment missing; run ./install.sh --astrology.")
        cmd = [str(python), "-I", str(ROOT / "vendor" / source / "tools/birth_to_chart.py")]
    for key, value in values.items():
        if value is not None:
            cmd.extend(["--" + key.replace("_", "-"), str(value)])
    return source, cmd


def main() -> int:
    args = parser().parse_args()
    try:
        source_name, command = build_command(args)
        source = next(s for s in sources() if s["name"] == source_name)
        errors = verify_source(source)
        if errors:
            raise RuntimeError("Snapshot check failed: " + "; ".join(errors[:3]))
        # Do not pass tokens, API configuration, PYTHONPATH, NODE_OPTIONS, etc.
        env = {k: os.environ[k] for k in ("PATH", "LANG", "LC_ALL", "TZ", "SYSTEMROOT") if k in os.environ}
        result = subprocess.run(command, cwd=ROOT / "vendor" / source_name,
                                env=env, capture_output=True, text=True, timeout=60)
        if result.returncode:
            raise RuntimeError("Local calculator failed: " + (result.stderr or result.stdout).strip()[:1200])
        data = json.loads(result.stdout)
        if "error" in data:
            raise RuntimeError(f"Calculator error: {data['error']}")
        if args.command == "tarot":
            data["sampling_note"] = "Upstream weighted sampling without replacement; time and position weights; not uniform."
        print(json.dumps({"system": args.command, "source_commit": source["commit"], "data": data}, ensure_ascii=False, indent=2))
        return 0
    except (RuntimeError, OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
