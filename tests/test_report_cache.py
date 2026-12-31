from datetime import date
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import io
import json

spec = importlib.util.spec_from_file_location('report_cache', Path(__file__).resolve().parents[1] / 'scripts/report_cache.py')
cache = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cache)


class ReportCacheTests(unittest.TestCase):
    def test_sunday_delivery_targets_next_week(self):
        items = cache.plan(date(2026, 9, 28), 'synthetic')
        self.assertEqual(items[1]['start'], '2026-09-28')
        self.assertEqual(items[1]['end'], '2026-10-04')

    def test_month_year_and_leap_boundaries(self):
        items = cache.plan(date(2027, 1, 1), 'synthetic')
        self.assertEqual(items[0]['end'], '2027-01-31')
        self.assertEqual(items[1]['start'], '2026-12-28')
        self.assertEqual(cache.plan(date(2028, 2, 1), 'synthetic')[0]['end'], '2028-02-29')

    def test_cache_reuse_and_revision_isolation(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            first = cache.plan(date(2026, 9, 22), 'version-a')[0]
            second = cache.plan(date(2026, 9, 23), 'version-a')[0]
            cache.save(directory, first, 'Synthetic report')
            self.assertEqual(cache.read_cached(directory, second)['markdown'], 'Synthetic report')
            self.assertEqual((directory / first['key']).stat().st_mode & 0o777, 0o600)
            with self.assertRaises(ValueError):
                cache.save(directory, first, 'Do not overwrite')
            changed = cache.plan(date(2026, 9, 22), 'version-b')[0]
            self.assertIsNone(cache.read_cached(directory, changed))

    def test_corrupt_report_is_not_a_cache_hit(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            item = cache.plan(date(2026, 9, 22), 'synthetic')[2]
            cache.save(directory, item, 'Synthetic report')
            (directory / item['key']).write_text('{}')
            with self.assertRaises(ValueError):
                cache.read_cached(directory, item)


class StructuredSaveTests(unittest.TestCase):
    def test_structured_cli_and_invalid_input(self):
        labels = ('總體', '工作／學業', '財運', '愛情', '人際', '注意事項', '幸運色')
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            payload = {'markdown': 'Synthetic report', 'sections': {label: 'Synthetic text' for label in labels}}
            args = ['report_cache.py', 'save', '--format', 'json', '--date', '2026-09-22', '--kind', 'day']
            with patch.object(cache, 'ROOT', root), patch.object(cache, 'fingerprint', return_value='synthetic'), patch('sys.argv', args):
                with patch('sys.stdin', io.StringIO(json.dumps(payload))):
                    cache.main()
                saved = json.loads((root / 'reports/cache/synthetic/day-2026-09-22.json').read_text())
                self.assertEqual(saved['sections'], payload['sections'])
                payload['sections'].pop('總體')
                with patch('sys.stdin', io.StringIO(json.dumps(payload))), self.assertRaises(ValueError):
                    cache.main()

    def test_structured_fragrance_save(self):
        from report_store import REPORT_LABELS
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            payload = {'markdown': 'Synthetic report', 'sections': {label: 'Synthetic text' for label in REPORT_LABELS}}
            args = ['report_cache.py', 'save', '--format', 'json', '--date', '2030-01-01', '--kind', 'day']
            with patch.object(cache, 'ROOT', root), patch.object(cache, 'fingerprint', return_value='synthetic'), patch('sys.argv', args), patch('sys.stdin', io.StringIO(json.dumps(payload))):
                cache.main()
            saved = json.loads((root / 'reports/cache/synthetic/day-2030-01-01.json').read_text())
            self.assertEqual(saved['sections'], payload['sections'])
