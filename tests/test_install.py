"""Exercise the source installer with synthetic archives and no network."""
import hashlib
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import fetch_sources


class InstallTests(unittest.TestCase):
    def test_restore_only_publishes_verified_files(self):
        source = {"name": "demo", "commit": "a" * 40,
                  "files": {"readme": hashlib.sha256(b"reviewed").hexdigest()}}
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "demo"
            for body, extra, error in [(b"unexpected", False, RuntimeError),
                                       (b"reviewed", True, ValueError),
                                       (b"reviewed", False, None)]:
                data = io.BytesIO()
                with zipfile.ZipFile(data, "w") as z:
                    z.writestr("demo-" + source["commit"] + "/readme", body)
                    if extra:
                        z.writestr("../unexpected", b"extra")
                with patch.object(fetch_sources, "download", return_value=data.getvalue()):
                    if error:
                        with self.assertRaises(error):
                            fetch_sources.restore(source, "test/demo", dest)
                        self.assertFalse(dest.exists())
                    else:
                        fetch_sources.restore(source, "test/demo", dest)
                        self.assertEqual((dest / "readme").read_bytes(), body)

    def test_mirror_reuses_pinned_commit_only_on_not_found(self):
        (repo, commit), mirror = next(iter(fetch_sources.MIRRORS.items()))
        missing = HTTPError("https://example.org", 404, "missing", {}, None)
        with patch("urllib.request.urlopen", side_effect=[missing, io.BytesIO(b"data")]) as request:
            self.assertEqual(fetch_sources.download(repo, commit), b"data")
            self.assertTrue(request.call_args.args[0].endswith(f"/{mirror}/zip/{commit}"))
        with patch("urllib.request.urlopen", side_effect=missing) as request:
            with self.assertRaises(HTTPError):
                fetch_sources.download(repo, "0" * 40)
            request.assert_called_once()

    def test_invalid_options_rejected_before_install(self):
        for args in [["--unknown"], ["--all", "--offline"]]:
            result = subprocess.run(["bash", str(ROOT / "install.sh"), *args], capture_output=True)
            self.assertEqual(result.returncode, 2)
