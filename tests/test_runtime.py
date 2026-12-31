from __future__ import annotations
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from audit import verify_source


class RuntimeTests(unittest.TestCase):
    def run_cli(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(ROOT / "scripts/run.py"), *args],
                              cwd=ROOT, text=True, capture_output=True, timeout=90)

    def test_unknown_command_is_rejected(self) -> None:
        result = self.run_cli("bazi-classic")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("invalid choice", result.stderr)

    def test_arbitrary_output_path_is_rejected(self) -> None:
        result = self.run_cli("tarot", "--output", "/tmp/unrequested-report.json")
        self.assertNotEqual(result.returncode, 0)

    def test_tarot_replay_and_no_duplicates(self) -> None:
        args = ("tarot", "--spread", "celtic", "--seed", "42", "--time-factor", "night")
        first, second = self.run_cli(*args), self.run_cli(*args)
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(first.stdout, second.stdout)
        data = json.loads(first.stdout)["data"]
        self.assertEqual(len(data["cards"]), 10)
        self.assertEqual(len({c["card"] for c in data["cards"]}), 10)
        self.assertEqual(data["question"], "")
        self.assertIn("not uniform", data["sampling_note"])

    def test_integrity_rejects_changes_extras_and_symlinks(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            file = base / "example.py"
            source = {"name": "example", "files": {file.name: hashlib.sha256(b"reviewed").hexdigest()}}
            file.write_bytes(b"reviewed")
            self.assertFalse(verify_source(source, base))
            file.write_bytes(b"modified")
            self.assertTrue(verify_source(source, base))
            file.write_bytes(b"reviewed")
            (base / "extra.py").write_text("unexpected")
            self.assertTrue(verify_source(source, base))
            (base / "extra.py").unlink()
            file.unlink()
            (base / "original").write_bytes(b"reviewed")
            file.symlink_to(base / "original")
            self.assertTrue(any("symlink" in e for e in verify_source(source, base)))

    def test_bazi_invalid_date_fails(self) -> None:
        result = self.run_cli("bazi", "--solar", "1990-02-30", "--hour", "15", "--gender", "male", "--birthplace", "台北")
        self.assertNotEqual(result.returncode, 0)

    def test_bazi_and_ziwei_synthetic_charts(self) -> None:
        for name, key in (("bazi", "pillars"), ("ziwei", "palaces")):
            with self.subTest(name=name):
                result = self.run_cli(name, "--solar", "1990-05-15", "--hour", "15", "--minute", "30", "--gender", "male", "--birthplace", "台北")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(key, json.loads(result.stdout)["data"])

    def test_astrology_has_angles_and_ten_planets(self) -> None:
        result = self.run_cli("astrology", "--date", "1990-05-15", "--time", "15:30", "--tz", "Asia/Taipei", "--lat", "25.033", "--lon", "121.5654")
        self.assertEqual(result.returncode, 0, result.stderr)
        chart = json.loads(result.stdout)["data"]["chart_data"]
        self.assertIn("ascendant", chart)
        bodies = {p["body"] for p in chart["placements"]}
        self.assertTrue({"Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto"} <= bodies)

    def test_invalid_timezone_fails(self) -> None:
        result = self.run_cli("astrology", "--date", "1990-05-15", "--time", "15:30", "--tz", "Invalid/Timezone", "--lat", "25.033", "--lon", "121.5654")
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
