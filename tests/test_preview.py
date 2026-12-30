"""Loopback launch checks with an isolated home directory and synthetic progress."""
from contextlib import closing, contextmanager
import http.client
import json
from pathlib import Path
import re
import select
import subprocess
import sys
import tempfile
import unittest

import server
from tools import build_image, stage_preview


class MacPreview(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.bundle = self.home / 'ThinkWider preview'
        stage_preview.stage(self.bundle)

    def test_allowlisted_files_only_and_never_replace_existing_folders(self):
        expected = {'LICENSE', 'server.py', 'engine.py', 'learning.py', 'curriculum.py', 'coach.py',
                    'Start-ThinkWider.command', 'Try-ThinkWider.command', 'Read Me.txt',
                    *('web/' + name for name in server.FILES)}
        files = [p for p in self.bundle.rglob('*') if p.is_file()]
        self.assertEqual({str(p.relative_to(self.bundle)) for p in files}, expected)
        for f in files:
            self.assertFalse(f.is_symlink())
            self.assertEqual(bool(f.stat().st_mode & 0o100), f.suffix == '.command')
        self.assertIn(server.VERSION, (self.bundle / 'Read Me.txt').read_text())
        self.assertIn(server.VERSION, build_image.TAG)
        with self.assertRaises(FileExistsError):
            stage_preview.stage(self.bundle)

    @contextmanager
    def launch(self, action):
        env = {'PATH': str(Path(sys.executable).parent) + ':/usr/bin:/bin', 'HOME': str(self.home),
               'TMPDIR': str(self.home)}
        cmd = [str(self.bundle / f'{action}-ThinkWider.command'), '--no-browser']
        with subprocess.Popen(cmd, cwd=self.home, env=env, stdout=subprocess.PIPE) as app:
            try:
                self.assertTrue(select.select([app.stdout], [], [], 10)[0], 'Launcher timed out')
                line = app.stdout.readline().decode()
                self.assertIn('Daily mode' if action == 'Start' else 'demo', line)
                url = app.stdout.readline().decode()
                match = re.search(r'http://127\.0\.0\.1:(\d+)/', url)
                self.assertIsNotNone(match)
                yield int(match[1])
            finally:
                app.terminate()
                app.wait(timeout=5)
            self.assertEqual(app.returncode, 0)

    @unittest.skipUnless(sys.platform == 'darwin', 'macOS launchers')
    def test_saved_record_survives_a_fresh_disposable_demo(self):
        def request(port, path, payload=None):
            with closing(http.client.HTTPConnection('127.0.0.1', port, timeout=5)) as connection:
                connection.request('POST' if payload else 'GET', path, json.dumps(payload) if payload else None,
                                   {'X-Lesson': '1', 'Content-Type': 'application/json'})
                response = connection.getresponse()
                self.assertEqual(response.status, 200)
                return json.loads(response.read())

        with self.launch('Start') as port:
            self.assertEqual(request(port, '/readyz')['version'], server.VERSION)
            result = request(port, '/api/action', {'revision': 0, 'request_id': 'b' * 16,
                                                   'action': {'type': 'hint'}})
            self.assertTrue(result['view']['hint'])
        data = self.home / 'Library/Application Support/ThinkWider/0.4-preview'
        self.assertEqual(data.stat().st_mode & 0o777, 0o700)
        self.assertEqual((data / 'learning.sqlite3').stat().st_mode & 0o077, 0)
        with self.launch('Try') as port:
            state = request(port, '/api/session')
            self.assertIsNone(state['view']['hint'])
            self.assertTrue(state['today']['preview'])
        self.assertFalse(list(self.home.glob('ThinkWider-demo-*')))
        with self.launch('Start') as port:
            state = request(port, '/api/session')
            self.assertFalse(state['today']['preview'])
            self.assertEqual(state['view']['hint'], result['view']['hint'])
