#!/usr/bin/env python3
"""Serve the Fortune dashboard and a read-only API using the standard library."""
import argparse
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import re
from pathlib import Path
from urllib.parse import parse_qs, urlsplit, unquote
from zoneinfo import ZoneInfo
from report_store import connect, snapshot, sync

ROOT = Path(__file__).resolve().parents[1]


def handler_for(directory, web=ROOT / 'web/dist'):
    class Handler(BaseHTTPRequestHandler):
        def do_HEAD(self):
            self.do_GET()

        def do_GET(self):
            url = urlsplit(self.path)
            if url.path == '/api/reports':
                try:
                    query = parse_qs(url.query)
                    target = query.get('date', [datetime.now(ZoneInfo('Asia/Taipei')).date().isoformat()])[0]
                    revision = query.get('revision', [None])[0]
                    db = connect(directory)
                    try:
                        result = sync(db, directory)
                        payload = snapshot(db, target, revision)
                    finally:
                        db.close()
                    payload['sync'] = result
                    return self.send_content(200, json.dumps(payload, ensure_ascii=False).encode(), 'application/json; charset=utf-8')
                except ValueError:
                    return self.send_content(400, b'{"error":"Invalid date; use YYYY-MM-DD"}', 'application/json')
                except Exception:
                    return self.send_content(503, b'{"error":"Report storage unavailable"}', 'application/json')
            if url.path == '/healthz':
                return self.send_content(200, b'{"status":"ok"}', 'application/json')
            # Only the built entrypoint and files inside assets are publicly readable.
            resource = unquote(url.path)
            if resource == '/':
                path = web / 'index.html'
            elif resource.startswith('/assets/'):
                path = web / resource.lstrip('/')
                if not path.resolve().is_relative_to((web / 'assets').resolve()):
                    return self.send_content(404, b'Not found', 'text/plain')
            else:
                return self.send_content(404, b'Not found', 'text/plain')
            if not path.is_file():
                return self.send_content(404, b'Not found', 'text/plain')
            mime = mimetypes.guess_type(path.name)[0] or 'application/octet-stream'
            return self.send_file(path, mime)

        def common_headers(self):
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Referrer-Policy', 'no-referrer')
            self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; font-src 'self'; img-src 'self' data:; media-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'")

        def send_file(self, path, mime):
            # Assets carry content hashes; HTML and API responses must remain fresh.
            stat = path.stat()
            size = stat.st_size
            etag = f'"{stat.st_mtime_ns:x}-{size:x}"'
            hashed = bool(re.search(r'-[A-Za-z0-9_-]{8,}\.[a-z0-9]+$', path.name))
            cache = 'public, max-age=31536000, immutable' if hashed else 'no-cache'
            if self.headers.get('If-None-Match') == etag:
                self.send_response(304)
                self.send_header('ETag', etag)
                self.send_header('Cache-Control', cache)
                self.common_headers()
                self.end_headers()
                return
            start, end, status = 0, size - 1, 200
            requested = self.headers.get('Range')
            if requested and self.headers.get('If-Range', etag) == etag:
                match = re.fullmatch(r'bytes=(\d*)-(\d*)', requested.strip())
                if match:
                    first, last = match.groups()
                    try:
                        if not size or not (first or last):
                            raise ValueError('Empty range')
                        if first:
                            start = int(first)
                            end = min(int(last), size - 1) if last else size - 1
                        else:
                            count = int(last)
                            if count <= 0:
                                raise ValueError('Empty suffix')
                            start = max(0, size - count)
                        if start >= size or end < start:
                            raise ValueError('Unsatisfiable range')
                    except ValueError:
                        self.send_response(416)
                        self.send_header('Content-Range', f'bytes */{size}')
                        self.send_header('Content-Length', '0')
                        self.common_headers()
                        self.end_headers()
                        return
                    status = 206
                # Unsupported/multipart ranges fall back to the full representation.
            self.send_response(status)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(max(0, end - start + 1)))
            self.send_header('Accept-Ranges', 'bytes')
            self.send_header('ETag', etag)
            self.send_header('Cache-Control', cache)
            if status == 206:
                self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
            self.common_headers()
            self.end_headers()
            if self.command == 'HEAD':
                return
            try:
                with path.open('rb') as stream:
                    stream.seek(start)
                    remaining = end - start + 1
                    while remaining > 0:
                        chunk = stream.read(min(128 * 1024, remaining))
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                        remaining -= len(chunk)
            except (BrokenPipeError, ConnectionResetError):
                pass  # Normal when a browser cancels an inactive background request.

        def send_content(self, status, body, mime):
            self.send_response(status)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.common_headers()
            self.end_headers()
            if self.command != 'HEAD':
                try:
                    self.wfile.write(body)
                except (BrokenPipeError, ConnectionResetError):
                    pass

        def log_message(self, format, *args):
            # Do not log report contents or query parameters.
            pass
    return Handler


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', default='0.0.0.0')
    parser.add_argument('--port', type=int, default=8787)
    parser.add_argument('--data', '--reports', dest='data', type=Path, default=ROOT / 'data')
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), handler_for(args.data))
    print(f'Fortune listening on {args.host}:{args.port}', flush=True)
    server.serve_forever()
