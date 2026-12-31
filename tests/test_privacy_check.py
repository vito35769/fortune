"""Exercise the publication check with artificial data in an isolated repository."""
import contextlib
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts import privacy_check as privacy


class PrivacyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        root = patch.object(privacy, 'ROOT', self.root)
        root.start()
        self.addCleanup(root.stop)

    def test_data_tree_is_private(self):
        for path in ('data/profiles/me.json', 'data/reports/daily/a/file.json', 'data/runtime/logs/a'):
            self.assertTrue(privacy.forbidden(Path(path)))

    def test_replaced_screenshot_is_blocked(self):
        path = Path('docs/images/fortune-home.jpg')
        (self.root / path).parent.mkdir(parents=True)
        (self.root / path).write_bytes(b'\xff\xd8synthetic')
        self.assertEqual(privacy.check(path), 'unreviewed screenshot')

    def test_block_forced_add_without_printing_filename_or_value(self):
        def git(*args):
            subprocess.run(['git', *args], cwd=self.root, check=True)

        git('init', '-q')
        (self.root / '.gitignore').write_text('private/\n')
        (self.root / 'private').mkdir()
        path = self.root / 'private' / 'confidential.json'
        path.write_text('synthetic value')
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(privacy.main(), 0)
            git('add', '-f', 'private')
            with contextlib.redirect_stderr(io.StringIO()) as errors:
                self.assertEqual(privacy.main(), 1)
        self.assertIn('private or generated path', errors.getvalue())
        self.assertNotIn(path.name, errors.getvalue())
        self.assertNotIn(path.read_text(), errors.getvalue())

    def test_identifiers_and_binary(self):
        path = Path('example')
        for data in [
            'person' + '@example.org', '192.168.' + '1.1', '/home/' + 'person/doc',
            'C:\\Users\\' + 'person\\doc', 'ghp_' + 'x' * 40, '\0',
        ]:
            with self.subTest(kind=data[:3]):
                (self.root / path).write_text(data)
                self.assertIsNotNone(privacy.check(path))
        (self.root / path).write_text('http://127.0.0.1:8787')
        self.assertIsNone(privacy.check(path))
