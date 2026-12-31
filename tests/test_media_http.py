"""Synthetic HTTP tests for efficient local video delivery."""
from http.server import ThreadingHTTPServer
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from serve import handler_for


class MediaHTTPTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        root = Path(self.temporary.name)
        (root / 'web/assets').mkdir(parents=True)
        (root / 'web/index.html').write_text('<html>Synthetic test</html>')
        (root / 'web/assets/test-0123456789abcdef.mp4').write_bytes(b'0123456789')
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), handler_for(root / 'reports', web=root / 'web'))
        self.worker = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.worker.start()
        self.url = f'http://127.0.0.1:{self.server.server_port}/assets/test-0123456789abcdef.mp4'

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.worker.join()
        self.temporary.cleanup()

    def get(self, **headers):
        return urlopen(Request(self.url, headers=headers))

    def test_partial_open_ended_and_suffix_ranges(self):
        for requested, expected, content_range in [
                ('bytes=2-5', b'2345', 'bytes 2-5/10'),
                ('bytes=7-', b'789', 'bytes 7-9/10'),
                ('bytes=-3', b'789', 'bytes 7-9/10'),
                ('bytes=8-99', b'89', 'bytes 8-9/10')]:
            with self.subTest(requested=requested), self.get(Range=requested) as response:
                self.assertEqual(response.status, 206)
                self.assertEqual(response.headers['Content-Range'], content_range)
                self.assertEqual(response.read(), expected)

    def test_unsatisfiable_range_and_stale_if_range(self):
        for requested in ('bytes=10-', 'bytes=8-3', 'bytes=-0'):
            with self.subTest(requested=requested), self.assertRaises(HTTPError) as error:
                self.get(Range=requested)
            self.assertEqual(error.exception.code, 416)
            self.assertEqual(error.exception.headers['Content-Range'], 'bytes */10')
        with self.get(**{'Range': 'bytes=2-5', 'If-Range': '"old"'}) as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(response.read(), b'0123456789')

    def test_caching_head_and_fresh_api(self):
        with self.get() as response:
            etag = response.headers['ETag']
            self.assertIn('immutable', response.headers['Cache-Control'])
            self.assertEqual(response.headers['Accept-Ranges'], 'bytes')
            self.assertEqual(response.read(), b'0123456789')
        with self.assertRaises(HTTPError) as error:
            self.get(**{'If-None-Match': etag})
        self.assertEqual(error.exception.code, 304)
        with urlopen(Request(self.url, method='HEAD')) as response:
            self.assertEqual(response.headers['Content-Length'], '10')
            self.assertEqual(response.read(), b'')
        base = self.url.split('/assets/')[0]
        with urlopen(base + '/') as response:
            self.assertEqual(response.headers['Cache-Control'], 'no-cache')
        with urlopen(base + '/api/reports?date=2026-09-22') as response:
            self.assertEqual(response.headers['Cache-Control'], 'no-store')
