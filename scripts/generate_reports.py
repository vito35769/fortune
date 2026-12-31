#!/usr/bin/env python3
"""Cron entrypoint: local charts, compact Codex prose, validated report cache."""
import argparse
from datetime import date, datetime, timedelta
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from zoneinfo import ZoneInfo
import report_cache as cache
from report_store import REPORT_LABELS, connect, sync
ROOT = Path(__file__).resolve().parents[1]
BANNED = ('中午', '午間', '上午', '下午', '晚上', '早上', '點鐘', '吉時')


def validate_output(value, items, evidence):
    if not isinstance(value, dict) or set(value) != {'reports'} or not isinstance(value['reports'], list):
        raise ValueError('Invalid report envelope')
    reports = value['reports']
    if len(reports) != len(items) or {r.get('kind') for r in reports} != {i['kind'] for i in items}:
        raise ValueError('Missing, duplicate or unexpected periods')
    for r in reports:
        item = next(i for i in items if i['kind'] == r['kind'])
        if set(r) != {'kind', 'sections', 'evidence_ids', 'date_notes'}:
            raise ValueError('Unexpected report fields')
        sections = r['sections']
        if not isinstance(sections, dict) or set(sections) != set(REPORT_LABELS):
            raise ValueError('Eight sections including symbolic fragrance required')
        for text in sections.values():
            if not isinstance(text, str) or not 10 <= len(text) <= 180 or any(w in text for w in BANNED):
                raise ValueError('Invalid card length or sampling-time leakage')
        if not any(w in sections['幸運色'] for w in ('趣味', '象徵')):
            raise ValueError('Color must be symbolic')
        if not any(w in sections['幸運香氣'] for w in ('趣味', '象徵')):
            raise ValueError('Fragrance must be symbolic')
        if len(sections['幸運色']) > 60 or len(sections['幸運香氣']) > 100:
            raise ValueError('Color and fragrance must fit a shared card')
        ids = r['evidence_ids']
        if not isinstance(ids, list) or not all(isinstance(x, str) for x in ids) or not 2 <= len(ids) <= 4 or len(set(ids)) != len(ids):
            raise ValueError('Require 2–4 distinct evidence IDs')
        for key in ids:
            if key not in evidence or not item['start'] <= evidence[key]['date'] <= item['end']:
                raise ValueError('Evidence outside period')
        notes = r['date_notes']
        if not isinstance(notes, list) or (r['kind'] == 'week' and not 2 <= len(notes) <= 3) or (r['kind'] != 'week' and notes):
            raise ValueError('Invalid date notes')
        for note in notes:
            if set(note) != {'date', 'text'} or not item['start'] <= note['date'] <= item['end']:
                raise ValueError('Date note outside period')
            date.fromisoformat(note['date'])
            if not isinstance(note['text'], str) or not 5 <= len(note['text']) <= 180 or any(w in note['text'] for w in BANNED):
                raise ValueError('Invalid date note')
    return reports


def evidence_for(days, profile, config):
    birth = profile['birth']
    assumed = config.get('birth_assumptions', {})
    location = {k: birth.get(k) if birth.get(k) is not None else assumed[k] for k in ('timezone', 'latitude', 'longitude')}
    if birth.get('local_time'):
        times = [birth['local_time']]
    else:
        bounds = birth['local_time_range']
        end = datetime.strptime(bounds['end_exclusive'], '%H:%M') - timedelta(minutes=1)
        times = [bounds['start'], end.strftime('%H:%M')]
    result = {}
    planets = {'Sun', 'Moon', 'Mercury', 'Venus', 'Mars', 'Jupiter', 'Saturn', 'Uranus', 'Neptune', 'Pluto'}
    source = None
    for day in sorted(days):
        samples = []
        for local_time in times:
            cmd = [sys.executable, str(ROOT/'scripts/run.py'), 'astrology', '--date', birth['date'], '--time', local_time,
                   '--tz', location['timezone'], '--lat', str(location['latitude']), '--lon', str(location['longitude']),
                   '--confidence', 'approximate' if len(times)>1 else 'timed', '--reading-type', 'transit',
                   '--target-date', day, '--target-time', '12:00', '--target-tz', 'Asia/Taipei']
            data = json.loads(subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=90).stdout)
            source = data['source_commit']
            samples.append({(c['triggering_body'], c['aspect'], c['natal_body']): c['orb_degrees'] for c in data['data']['chart_data']['transit_chart']['natal_contacts']
                            if c['natal_body'] in planets and c['triggering_body'] in planets and c['orb_degrees'] <= 2})
        shared = set(samples[0]).intersection(*(set(s) for s in samples[1:]))
        ranked = sorted(shared, key=lambda k:(max(s[k] for s in samples), k))[:6]
        for index, key in enumerate(ranked):
            values = [s[key] for s in samples]
            result[f'{day}:{index}'] = dict(date=day, body=key[0], aspect=key[1], natal=key[2], orb_min=round(min(values),4), orb_max=round(max(values),4))
    return result, source, times, location


def markdown(report, item, evidence, source, times, location, config):
    lines = [f"{item['start']}–{item['end']}｜{item['kind']}｜西洋占星｜Asia/Taipei", '']
    for label in REPORT_LABELS:
        lines.extend([f'## {label}', report['sections'][label], ''])
    if report['date_notes']:
        lines.append('## 日期提醒')
        lines.extend(f"- {n['date']}：{n['text']}" for n in report['date_notes'])
    lines.append('## 計算依據')
    for key in report['evidence_ids']:
        e = evidence[key]
        lines.append(f"- {e['date']}：行運 {e['body']} {e['aspect']} 本命 {e['natal']}，容許度 {e['orb_min']}–{e['orb_max']}°。")
    lines.extend(['', '## 假設與限制', '本期逐日採台灣時間12:00單次行運抽樣，不能代表全天時序，亦非行動吉時。',
                  '出生取樣時刻：'+ '、'.join(times)+'；不解讀宮位或上升。',
                  f"出生位置／時區：{location}。" + config.get('birth_assumptions', {}).get('note', ''),
                  '內容是占星象徵性的反思提醒，不保證事件、收入或關係結果。幸運色與香氣是作者選的象徵搭配，不是星曆計算結果，沒有轉運效果。',
                  '來源版本：'+source])
    return '\n'.join(lines)+'\n'


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument('--date', type=date.fromisoformat)
    parser.add_argument('--draft-only', action='store_true')
    args = parser.parse_args()
    directory = ROOT/'reports'
    directory.mkdir(exist_ok=True, mode=0o700)
    lock = (directory/'generation.lock').open('a')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print('Another generation is running; skipped.')
        return
    target = args.date or (datetime.now(ZoneInfo('Asia/Taipei')).date()+timedelta(days=1))
    profile = json.loads((ROOT/'private/profile.json').read_text())
    config = json.loads((ROOT/'private/generation.json').read_text())
    prompt_base = (ROOT/'docs/generation-prompt.txt').read_text()
    revision = cache.fingerprint(ROOT)
    items = cache.plan(target, revision)
    missing = [i for i in items if cache.read_cached(directory/'cache', i) is None]
    if not missing:
        print('All periods cached; no model call.')
        return
    run = directory/'generation-runs'/datetime.now(ZoneInfo('UTC')).strftime('%Y%m%dT%H%M%S%fZ')
    run.mkdir(parents=True, mode=0o700)
    started = time.monotonic()
    days = set()
    for item in missing:
        day, end = date.fromisoformat(item['start']), date.fromisoformat(item['end'])
        while day <= end:
            days.add(str(day)); day += timedelta(days=1)
    evidence, source, times, location = evidence_for(days, profile, config)
    payload = {'periods':[{k:i[k] for k in ('kind','start','end')} for i in missing], 'evidence':evidence}
    (run/'evidence.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2))
    prompt = prompt_base+'\n'+json.dumps(payload, ensure_ascii=False, separators=(',',':'))
    (run/'prompt.txt').write_text(prompt)
    base = [str(Path.home()/'.local/bin/codex'), 'exec', '--ignore-user-config', '--ephemeral', '--skip-git-repo-check',
            '--sandbox', 'read-only', '--model', config['model'], '-c', 'model_reasoning_effort='+json.dumps(config['effort']), '--json']
    reports = None
    # One corrective retry, with a bounded total number of calls.
    with tempfile.TemporaryDirectory(prefix='fortune-codex-') as work:
        for attempt in range(2):
            output = run/f'output-{attempt}.json'
            cmd = base+['--cd', work, '-o', str(output), '-']
            r = subprocess.run(cmd,input=prompt,text=True,capture_output=True,timeout=300)
            (run/f'events-{attempt}.jsonl').write_text(r.stdout)
            (run/f'stderr-{attempt}.txt').write_text(r.stderr)
            if r.returncode:
                raise RuntimeError(f'Codex failed ({r.returncode}); see {run}')
            try:
                reports = validate_output(json.loads(output.read_text()), missing, evidence)
                break
            except (ValueError, TypeError, KeyError) as exc:
                (run/f'validation-{attempt}.txt').write_text(str(exc))
                if attempt: raise
                prompt += '\n上次輸出未通過程式檢查：'+str(exc)+'。重新輸出完整JSON，嚴格遵守格式。'
    # Stage every report before publishing any output.
    for report in reports:
        item = next(i for i in missing if i['kind']==report['kind'])
        cache.save(run/'validated', item, markdown(report,item,evidence,source,times,location,config),report['sections'])
    if cache.fingerprint(ROOT) != revision:
        raise RuntimeError('Inputs changed during generation; draft retained, not published')
    if not args.draft_only:
        archive = directory/'cache'/revision
        archive.parent.mkdir(exist_ok=True,mode=0o700)
        staged = run/'validated'/revision
        if not archive.exists():
            staged.rename(archive)
        else:
            for file in staged.glob('*.json'):
                os.link(file,archive/file.name)
        with connect(directory) as db:
            sync(db,directory)
    status = dict(target=str(target),revision=revision,model=config['model'],effort=config['effort'],generated=[i['kind'] for i in missing],
                  published=not args.draft_only,seconds=round(time.monotonic()-started,2),run=str(run))
    (run/'status.json').write_text(json.dumps(status,indent=2))
    print(json.dumps(status))


if __name__ == '__main__':
    main()
