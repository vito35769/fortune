#!/usr/bin/env python3
"""Local report cache only: no scheduler, calculator, network or AI calls."""
import argparse
import calendar
from datetime import date, datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from zoneinfo import ZoneInfo

from report_store import PERIOD_DIR

ROOT = Path(__file__).resolve().parents[1]


def periods(day):
    monday = day - timedelta(days=day.weekday())
    return [
        ('month', day.replace(day=1), day.replace(day=calendar.monthrange(day.year, day.month)[1])),
        ('week', monday, monday + timedelta(days=6)),
        ('day', day, day),
    ]


def fingerprint(root):
    paths = [root / 'data/profiles/me.json', root / 'sources.lock.json']
    paths += [root / 'SKILL.md']
    paths += sorted((root / '.agents/skills').rglob('*.md'))
    paths += sorted((root / 'scripts').glob('*.py'))
    paths += [root / 'docs/scheduled-readings.md']
    paths += [p for p in (root / 'docs/generation-prompt.txt', root / 'data/profiles/generation.json') if p.exists()]
    digest = hashlib.sha256()
    for path in paths:
        digest.update(str(path.relative_to(root)).encode())
        digest.update(b'\0')
        digest.update(path.read_bytes())
        digest.update(b'\0')
    return digest.hexdigest()


def plan(day, revision):
    return [dict(kind=kind, start=str(start), end=str(end), revision=revision,
                 key=f'{PERIOD_DIR[kind]}/{revision}/{kind}-{start}.json')
            for kind, start, end in periods(day)]


def read_cached(directory, item):
    path = directory / item['key']
    if not path.exists():
        return None
    value = json.loads(path.read_text(encoding='utf-8'))
    if any(value.get(k) != item[k] for k in ('kind', 'start', 'end', 'revision')):
        raise ValueError('Cache metadata mismatch')
    if not isinstance(value.get('markdown'), str) or not value['markdown'].strip():
        raise ValueError('Empty report')
    return value


def save(directory, item, markdown, sections=None):
    if not markdown.strip():
        raise ValueError('Empty report')
    path = directory / item['key']
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(directory, 0o700)
    os.chmod(path.parent, 0o700)
    if read_cached(directory, item) is not None:
        raise ValueError('Report already cached; reuse it instead of regenerating')
    value = dict(item, markdown=markdown, created_at=datetime.now(ZoneInfo('UTC')).isoformat())
    if sections is not None:
        value['sections'] = sections
    fd, temporary = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.write('\n')
        # Hard link publishes atomically and refuses to overwrite another run.
        os.link(temporary, path)
    finally:
        os.unlink(temporary)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('command', choices=['plan', 'save', 'render'])
    cli.add_argument('--date', type=date.fromisoformat, help='Target report date; defaults to tomorrow in Asia/Taipei')
    cli.add_argument('--kind', choices=['month', 'week', 'day'])
    cli.add_argument('--format', choices=['markdown', 'json'], default='markdown', help='save input format; JSON requires markdown and eight sections (legacy seven accepted)')
    args = cli.parse_args()
    day = args.date or (datetime.now(ZoneInfo('Asia/Taipei')).date() + timedelta(days=1))
    directory = ROOT / 'data/reports'
    items = plan(day, fingerprint(ROOT))
    if args.command == 'save':
        if not args.kind:
            cli.error('save requires --kind; reads UTF-8 Markdown from stdin')
        content = sys.stdin.read()
        sections = None
        if args.format == 'json':
            from report_store import LABELS, REPORT_LABELS
            value = json.loads(content)
            if not isinstance(value, dict) or not isinstance(value.get('markdown'), str):
                raise ValueError('JSON requires markdown text')
            sections = value.get('sections')
            if not isinstance(sections, dict) or set(sections) not in (set(LABELS), set(REPORT_LABELS)) or any(
                    not isinstance(text, str) or not text.strip() for text in sections.values()):
                raise ValueError('JSON requires seven legacy or eight current non-empty sections')
            content = value['markdown']
        save(directory, next(i for i in items if i['kind'] == args.kind), content, sections)
        return
    values = [read_cached(directory, item) for item in items]
    if args.command == 'plan':
        print(json.dumps(dict(target_date=str(day), timezone='Asia/Taipei', reports=[
            dict(item, cached=value is not None, path=str(directory / item['key']))
            for item, value in zip(items, values)]), ensure_ascii=False, indent=2))
    else:
        if any(value is None for value in values):
            raise ValueError('Missing reports; run plan and generate only missing periods first')
        print('\n\n---\n\n'.join(value['markdown'] for value in values))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
