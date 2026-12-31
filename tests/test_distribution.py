"""Check release metadata and the pull-only deployment contract."""
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


class DistributionTests(unittest.TestCase):
    def test_version(self):
        version = (ROOT / 'VERSION').read_text().strip()
        self.assertRegex(version, r'^\d+\.\d+\.\d+$')
        for name in ('package.json', 'package-lock.json'):
            self.assertEqual(json.loads((ROOT / 'web' / name).read_text())['version'], version)
        self.assertIn('FORTUNE_VERSION=v' + version, (ROOT / 'env.example').read_text().splitlines())

    def test_pull_only(self):
        compose = (ROOT / 'compose.yaml').read_text()
        self.assertNotRegex(compose, re.compile(r'^\s*build\s*:', re.M))
        self.assertIn('FORTUNE_IMAGE', compose)
        self.assertIn('FORTUNE_VERSION', compose)
        self.assertIn('127.0.0.1', compose)
        self.assertNotIn('--build', (ROOT / 'start.sh').read_text())

    def test_examples_contain_no_personal_data(self):
        profile = json.loads((ROOT / 'profile.example.json').read_text())
        for key in ('date', 'local_time', 'city', 'latitude', 'longitude'):
            self.assertIsNone(profile['birth'][key])

    def test_engine_distribution(self):
        recipe = (ROOT / 'Dockerfile.engine').read_text()
        self.assertNotIn('install.sh --all', recipe)
        self.assertIn('USER 1000:1000', recipe)
        self.assertNotRegex(recipe, r'(?m)^COPY (?:vendor|private|reports|\. )')
        workflow = (ROOT / '.github/workflows/ci.yml').read_text()
        self.assertIn('docker build -f Dockerfile.engine', workflow)
        self.assertIn('docker push "$FORTUNE_IMAGE-engine:$FORTUNE_VERSION"', workflow)
        self.assertLess(workflow.index('scripts/run.py astrology'), workflow.index('docker push'))

    def test_offline_calculator(self):
        compose = (ROOT / 'compose.yaml').read_text()
        engine = compose.split('  engine:\n', 1)[1].split('  fortune:\n', 1)[0]
        self.assertIn('network_mode: none', engine)
        self.assertIn('condition: service_completed_successfully', engine)
        self.assertIn('sources:/app/vendor:ro', engine)
        self.assertIn('astro:/app/.venv-astro:ro', engine)
        self.assertNotIn('reports', engine)
        self.assertNotIn('private', engine)

    def test_web_mounts_only_archives_and_index(self):
        web = (ROOT / 'compose.yaml').read_text().split('  fortune:\n', 1)[1]
        self.assertEqual(re.findall(r'source: (.*)', web), ['./data/reports', './data/cache'])
        self.assertIn('target: /data/reports\n        read_only: true', web)
        self.assertIn('target: /data/cache', web)
