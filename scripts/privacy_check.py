#!/usr/bin/env python3
"""Flag likely private files and identifiers in a release tree without logging values."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
LOCAL = {
    '.git', '.codegraph', '.cache', '.venv', '.venv-astro', 'node_modules',
    'data', 'private', 'reports', 'vendor', '__pycache__', '.public-candidate',
}
RULES = {
    'email': r'(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)+',
    'home directory': r'(?:/(?:home|Users)/|[a-z]:[\\/]+Users[\\/]+)[\w.-]+',
    'LAN address': r'(?<![\d.])(?:192\.168|10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01]))(?:\.\d{1,3}){2}(?![\d.])',
    'personal URL': r'https?://[^\s/]+/(?:[^/\s]+/)*user_[\w-]{10,}',
    'embedded credentials': r'https?://[^\s/]+:[^\s/]+@',
    'secret': r'-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----|gh[pousr]_[\w]{30,}|github_pat_[\w]{30,}|sk-[\w-]{32,}|AKIA[A-Z0-9]{16}',
}
PATTERNS = [(name, re.compile(rule, re.I)) for name, rule in RULES.items()]


def forbidden(path: Path) -> bool:
    return (
        bool(set(path.parts) & LOCAL)
        or path.name == '.env' or path.name.startswith('.env.')
        or path.name in {'profile.json', 'id_rsa', 'id_ed25519'}
        or path.suffix.lower() in {'.pem', '.key', '.log', '.sqlite', '.sqlite3', '.db', '.pyc'}
        or path.is_relative_to('web/dist')
        or path.is_relative_to('web/public/assets/scenes')
    )


def candidates():
    if (ROOT / '.git').exists():
        raw = subprocess.check_output(
            ['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z'], cwd=ROOT,
        )
        yield from (Path(os.fsdecode(name)) for name in raw.split(b'\0') if name)
        return
    # An unpacked archive has no index. Don't inspect local user or runtime data.
    for base, dirs, files in os.walk(ROOT):
        parent = Path(base).relative_to(ROOT)
        dirs[:] = [d for d in dirs if not forbidden(parent / d)]
        for name in dirs + files:
            path = parent / name
            if (ROOT / path).is_symlink() or (name in files and not forbidden(path)):
                yield path


def check(path: Path) -> str | None:
    if forbidden(path):
        return 'private or generated path'
    full = ROOT / path
    if full.resolve() != full or not full.is_file():
        return 'symlink or missing file'
    # Only the reviewed, empty-state homepage capture may be binary.
    if path == Path('docs/images/fortune-home.jpg'):
        expected = 'a5140537668da7b62fabbb490206a7abcb2d2619bf3f3e345b8e1c2b172ae755'
        return None if hashlib.sha256(full.read_bytes()).hexdigest() == expected else 'unreviewed screenshot'
    try:
        text = full.read_text(encoding='utf-8')
    except UnicodeDecodeError:
        return 'binary file'
    if '\0' in text:
        return 'binary file'
    for number, line in enumerate([str(path), *text.splitlines()]):
        for name, pattern in PATTERNS:
            if pattern.search(line):
                return f'{name} at line {number}'
    return None


def main() -> int:
    paths = sorted(set(candidates()))
    failures = 0
    for path in paths:
        problem = check(path)
        if problem:
            failures += 1
            label = '<redacted>' if forbidden(path) or problem.endswith('line 0') else path
            print(f'{label}: {problem}', file=sys.stderr)
    print(f'Privacy check: {len(paths)} files, {failures} flagged.')
    return int(bool(failures) or not paths)


if __name__ == '__main__':
    sys.exit(main())
