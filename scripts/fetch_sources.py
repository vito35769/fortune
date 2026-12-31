#!/usr/bin/env python3
"""Restore reviewed upstream snapshots; no upstream code or installation hooks run."""
from __future__ import annotations

import argparse
import io
import re
import subprocess
import tempfile
import urllib.error
import urllib.request
import zipfile
import sys
from pathlib import Path

from audit import ROOT, sources, verify_source


MIRRORS = {
    ("wvanderen/astrology-skill", "a9339b3c7151313530aa5002572c6612a2cfd59f"):
        "liulitantai-wq/astrology-skill",
}
MAX_BYTES = 32 * 1024 * 1024


def download(repo: str, commit: str) -> bytes:
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo) or not re.fullmatch("[0-9a-f]{40}", commit):
        raise ValueError("Expected GitHub owner/repo and a full commit hash")
    url = f"https://codeload.github.com/{repo}/zip/{commit}"
    try:
        with urllib.request.urlopen(url, timeout=60) as response:
            data = response.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as exc:
        mirror = MIRRORS.get((repo, commit))
        if exc.code != 404 or not mirror:
            raise
        print(f"{repo} unavailable. Checking the same commit from {mirror}.")
        return download(mirror, commit)
    if len(data) > MAX_BYTES:
        raise ValueError("Archive too large")
    return data


def restore(source: dict, repo: str, dest: Path) -> None:
    """Write only locked paths to staging, then verify before publishing."""
    commit = source["commit"]
    prefix = repo.split("/")[-1] + "-" + commit + "/"
    data = download(repo, commit)
    with tempfile.TemporaryDirectory(dir=dest.parent) as temp, zipfile.ZipFile(io.BytesIO(data)) as archive:
        stage = Path(temp) / "snapshot"
        entries = [item for item in archive.infolist() if not item.is_dir()]
        if sum(item.file_size for item in entries) > MAX_BYTES:
            raise ValueError("Expanded archive too large")
        expected = {prefix + path for path in source["files"]}
        if len(entries) != len(expected) or {item.filename for item in entries} != expected:
            raise ValueError("Unexpected archive contents")
        for path in source["files"]:
            target = stage / path
            if Path(path).is_absolute() or ".." in Path(path).parts:
                raise ValueError("Unsafe locked path")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(archive.read(prefix + path))
        errors = verify_source(source, stage)
        if errors:
            raise RuntimeError("\n".join(errors))
        stage.rename(dest)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installer", type=Path,
                        help="Path to Codex skill-installer/scripts/install-skill-from-github.py")
    args = parser.parse_args()
    if args.installer and not args.installer.is_file():
        parser.error("Codex skill installer not found; provide its absolute path")
    vendor = ROOT / "vendor"
    if vendor.is_symlink():
        parser.error("vendor symlink refused")
    vendor.mkdir(exist_ok=True)
    for source in sources():
        if not re.fullmatch("[a-z0-9-]+", source["name"]):
            parser.error("Invalid snapshot name")
        dest = vendor / source["name"]
        if dest.is_symlink():
            parser.error("Snapshot symlink refused")
        if not dest.exists():
            repo = source["url"].removeprefix("https://github.com/").removesuffix(".git")
            if args.installer:
                subprocess.run([
                    sys.executable, str(args.installer.resolve()), "--repo", repo,
                    "--ref", source["commit"], "--path", ".", "--name", source["name"],
                    "--dest", str(ROOT / "vendor"), "--method", "download",
                ], check=True, timeout=180)
            else:
                restore(source, repo, dest)
        errors = verify_source(source)
        if errors:
            raise RuntimeError("\n".join(errors))
        print(f"Verified {source['name']} at {source['commit']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
