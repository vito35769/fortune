import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import urlopen
from http.server import ThreadingHTTPServer

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
import report_store as store
from serve import handler_for


class ReportStoreTests(unittest.TestCase):
    def write_report(self, root, revision='a', kind='day', start='2026-09-22', end='2026-09-22', created='2026-09-21T12:00:00+00:00'):
        path = root / 'reports' / store.PERIOD_DIR[kind] / revision / f'{kind}-{start}.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        value = dict(revision=revision, kind=kind, start=start, end=end,
                     created_at=created, markdown='總體：合成測試\n財運：保持節奏')
        path.write_text(json.dumps(value), encoding='utf-8')
        return path

    def test_import_is_idempotent_and_versions_do_not_mix(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.write_report(root)
            self.write_report(root, kind='month', start='2026-09-01', end='2026-09-30')
            self.write_report(root, revision='b', created='2026-09-22T12:00:00+00:00')
            db = store.connect(root)
            self.assertTrue((root / 'cache/fortune.sqlite3').is_file())
            try:
                self.assertEqual(store.sync(db, root), {'imported': 3, 'errors': 0})
                self.assertEqual(store.sync(db, root)['imported'], 0)
                data = store.snapshot(db, '2026-09-22')
                self.assertEqual(data['revision'], 'b')
                self.assertEqual(len(data['reports']), 1)
                self.assertEqual(len(store.snapshot(db, '2026-09-22', 'a')['reports']), 2)
                self.assertEqual(store.snapshot(db, '2026-09-23')['reports'], [])
            finally:
                db.close()

    def test_bad_archive_is_reported_and_other_reports_survive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.write_report(root)
            path = self.write_report(root, revision='bad')
            path.write_text('{}')
            db = store.connect(root)
            try:
                self.assertEqual(store.sync(db, root), {'imported': 1, 'errors': 1})
                self.assertEqual(len(store.snapshot(db, '2026-09-22')['reports']), 1)
            finally:
                db.close()

    def test_sections_and_original_text_are_preserved(self):
        markdown = '## 總體\n合成文字\n- **財運**：測試\n## 計算依據\n不應併入財運'
        self.assertEqual(store.sections_from_markdown(markdown), {'總體': '合成文字', '財運': '測試'})

    def test_legacy_table_sections(self):
        markdown = '| 項目 | 提醒 |\n| --- | --- |\n| 總體運勢 | 合成內容 |\n| 人際關係 | 傾聽 |\n| 幸運色（趣味） | 藍色 |'
        self.assertEqual(store.sections_from_markdown(markdown), {'總體': '合成內容', '人際': '傾聽', '幸運色': '藍色'})

    def test_fragrance_and_legacy_archives(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            legacy = self.write_report(root)
            path = self.write_report(root, revision='new', created='2026-09-23T12:00:00+00:00')
            value = json.loads(path.read_text())
            value['sections'] = {key: '合成測試' for key in store.REPORT_LABELS}
            value['sections']['幸運香氣'] = '茶香木質調，作為沉穩的象徵。'
            path.write_text(json.dumps(value))
            original = legacy.read_bytes()
            with store.connect(root) as db:
                self.assertEqual(store.sync(db, root), {'imported': 2, 'errors': 0})
                self.assertEqual(store.snapshot(db, '2026-09-22')['reports'][0]['sections']['幸運香氣'], value['sections']['幸運香氣'])
                self.assertNotIn('幸運香氣', store.snapshot(db, '2026-09-22', 'a')['reports'][0]['sections'])
                self.assertEqual(legacy.read_bytes(), original)

    def test_fragrance_markdown_heading_and_table(self):
        for text in ['## 幸運香氣（趣味）\n茶香木質調\n## 計算依據\n來源', '| 幸運香氣（趣味） | 茶香木質調 |']:
            self.assertEqual(store.sections_from_markdown(text), {'幸運香氣': '茶香木質調'})

    def test_no_login_api_refresh_and_file_isolation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            web = root / 'web'
            (web / 'assets').mkdir(parents=True)
            (web / 'index.html').write_text('<html>Synthetic page</html>')
            (web / 'assets/app.js').write_text('/* synthetic bundle */')
            (web / 'assets/escape.js').symlink_to(web / 'index.html')
            server = ThreadingHTTPServer(('127.0.0.1', 0), handler_for(root, web=web))
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            base = f'http://127.0.0.1:{server.server_port}'
            def get(path):
                return urlopen(base + path)
            try:
                with get('/') as response:
                    self.assertEqual(response.status, 200)
                    self.assertIsNone(response.headers.get('WWW-Authenticate'))
                with get('/api/reports?date=2026-09-22') as response:
                    self.assertEqual(json.load(response)['reports'], [])
                with get('/assets/app.js') as response:
                    self.assertEqual(response.status, 200)
                    self.assertIn('javascript', response.headers['Content-Type'])
                self.write_report(root)
                with get('/api/reports?date=2026-09-22') as response:
                    self.assertEqual(len(json.load(response)['reports']), 1)
                for path, status in [('/assets/%2e%2e/index.html', 404), ('/assets/escape.js', 404), ('/src/App.tsx', 404), ('/data/profiles/me.json', 404), ('/data/cache/fortune.sqlite3', 404), ('/private/profile.json', 404), ('/../reports/fortune.sqlite3', 404), ('/api/reports?date=bad', 400)]:
                    with self.assertRaises(HTTPError) as exc:
                        get(path)
                    self.assertEqual(exc.exception.code, status)
            finally:
                server.shutdown()
                server.server_close()
                worker.join()
