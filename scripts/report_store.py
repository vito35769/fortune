"""SQLite read model for local scheduled reports; JSON remains the import archive."""
from datetime import date
import json
import os
from pathlib import Path
import re
import sqlite3

PERIOD_DIR = {'day': 'daily', 'week': 'weekly', 'month': 'monthly'}
KINDS = tuple(PERIOD_DIR)
LABELS = ('總體', '工作／學業', '財運', '愛情', '人際', '注意事項', '幸運色')
REPORT_LABELS = (*LABELS, '幸運香氣')
ALIASES = {'整體': '總體', '整體運勢': '總體', '總體運勢': '總體',
           '人際關係': '人際', '幸運香氣（趣味）': '幸運香氣', '幸運色（趣味）': '幸運色', '工作/學業': '工作／學業', '工作與學業': '工作／學業'}


def sections_from_markdown(markdown):
    """Extract only recognizable section labels; retain original text separately."""
    result = {}
    current = None
    for line in markdown.splitlines():
        if line.strip().startswith('|'):
            cells = [cell.strip().replace('**', '') for cell in line.strip().strip('|').split('|')]
            label = ALIASES.get(cells[0], cells[0])
            if label in REPORT_LABELS and len(cells) >= 2:
                result[label] = ' | '.join(cells[1:])
            current = None
            continue
        clean = re.sub(r'^\s*(?:#{1,6}\s*|[-*+]\s+|\d+[.、)]\s*)', '', line).strip()
        clean = clean.replace('**', '').replace('__', '')
        match = re.match(r'^(總體運勢|整體運勢|總體|整體|工作／學業|工作/學業|工作與學業|財運|愛情|人際|注意事項|幸運色|幸運香氣)(?:（趣味）)?(?:\s*[：:]\s*(.*)|\s*)$', clean)
        if match:
            current = ALIASES.get(match[1], match[1])
            result[current] = match[2] or ''
        elif current and line.strip():
            if line.lstrip().startswith('#') or clean in ('計算依據', '限制', '假設與限制') or clean.startswith(('計算依據：', '限制：', '假設與限制：')):
                current = None
            else:
                result[current] += '\n' + line.strip()
    return {key: value.strip() for key, value in result.items() if value.strip()}


def validate(value):
    if not isinstance(value, dict) or value.get('kind') not in KINDS:
        raise ValueError('Invalid report kind')
    start, end = date.fromisoformat(value['start']), date.fromisoformat(value['end'])
    if start > end or (value['kind'] == 'day' and start != end):
        raise ValueError('Invalid period')
    for key in ('revision', 'created_at', 'markdown'):
        if not isinstance(value.get(key), str) or not value[key].strip():
            raise ValueError('Missing report field')
    sections = value.get('sections')
    if sections is not None and (not isinstance(sections, dict) or any(
            key not in REPORT_LABELS or not isinstance(text, str) for key, text in sections.items())):
        raise ValueError('Invalid sections')
    return value


def connect(directory):
    directory = Path(directory) / 'cache'
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = directory / 'fortune.sqlite3'
    db = sqlite3.connect(path, timeout=10)
    os.chmod(path, 0o600)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA journal_mode=WAL')
    db.execute('''CREATE TABLE IF NOT EXISTS reports (
        revision TEXT NOT NULL, kind TEXT NOT NULL, start TEXT NOT NULL,
        end TEXT NOT NULL, created_at TEXT NOT NULL, markdown TEXT NOT NULL,
        sections TEXT NOT NULL, PRIMARY KEY (revision, kind, start))''')
    db.execute('CREATE INDEX IF NOT EXISTS report_period ON reports(start, end)')
    return db


def sync(db, directory):
    """Validate each archive independently; failed files never replace good records."""
    imported, errors = 0, 0
    with db:
        for path in sorted((Path(directory) / 'reports').glob('*/*/*.json')):
            try:
                if any(p.is_symlink() for p in (path, path.parent, path.parent.parent)):
                    raise ValueError('Symlink archive rejected')
                value = validate(json.loads(path.read_text(encoding='utf-8')))
                if path.parent.parent.name != PERIOD_DIR[value['kind']]:
                    raise ValueError('Archive period directory mismatch')
                if path.parent.name != value['revision'] or path.name != f"{value['kind']}-{value['start']}.json":
                    raise ValueError('Archive metadata mismatch')
                sections = value.get('sections') or sections_from_markdown(value['markdown'])
                cursor = db.execute('INSERT OR IGNORE INTO reports VALUES (?, ?, ?, ?, ?, ?, ?)',
                    (value['revision'], value['kind'], value['start'], value['end'],
                     value['created_at'], value['markdown'], json.dumps(sections, ensure_ascii=False)))
                imported += cursor.rowcount
                # Refresh derived cards after parser improvements without changing source text.
                db.execute('UPDATE reports SET sections=? WHERE revision=? AND kind=? AND start=? AND markdown=? AND sections!=?',
                    (json.dumps(sections, ensure_ascii=False), value['revision'], value['kind'], value['start'],
                     value['markdown'], json.dumps(sections, ensure_ascii=False)))
            except (OSError, ValueError, KeyError, TypeError):
                errors += 1
    return {'imported': imported, 'errors': errors}


def snapshot(db, target, revision=None):
    date.fromisoformat(target)
    revisions = [row['revision'] for row in db.execute(
        'SELECT revision, MAX(created_at) AS latest FROM reports GROUP BY revision ORDER BY latest DESC, revision')]
    selected = revision or (revisions[0] if revisions else None)
    reports = []
    if selected:
        for row in db.execute('SELECT * FROM reports WHERE revision=? AND start<=? AND end>=? ORDER BY kind',
                              (selected, target, target)):
            value = dict(row)
            value['sections'] = json.loads(value['sections'])
            reports.append(value)
    history = [dict(row) for row in db.execute(
        'SELECT kind, start, end, created_at FROM reports WHERE revision=? ORDER BY start DESC, kind', (selected,))]
    return {'date': target, 'revision': selected, 'revisions': revisions,
            'reports': reports, 'history': history, 'timezone': 'Asia/Taipei'}
