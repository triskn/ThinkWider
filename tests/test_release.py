"""Release checks for the English lesson, review access, and offline assets."""
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import struct
import unittest

import engine
import server

ROOT = Path(__file__).resolve().parents[1]
CJK = re.compile(r"[\u3400-\u9fff\u3000-\u303f\uff01-\uff60]")
FORBIDDEN = re.compile(r"\b(?:delve|leverage|utilize|empower|streamline|robust|supercharge|elevate|game changer)\b", re.I)


class Resources(HTMLParser):
    def __init__(self):
        super().__init__()
        self.lang = None
        self.assets = set()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == 'html':
            self.lang = values.get('lang')
        for field in ('src', 'href'):
            if field in values:
                self.assets.add(values[field])


class EnglishEdition(unittest.TestCase):
    def test_all_shipped_copy_and_branches_are_english(self):
        for file in [*server.WEB.iterdir(), ROOT/'engine.py', ROOT/'server.py', ROOT/'model_probe.py',
                     ROOT/'coach.py', ROOT/'curriculum.py', ROOT/'learning.py']:
            if file.suffix in ('.html', '.css', '.js', '.svg', '.py'):
                self.assertNotRegex(file.read_text(), CJK, file.name)
        for scene in engine.SCENES:
            for second in (0, 1):
                s = engine.fresh()
                engine.apply(s, {'type':'scene', 'scene':scene})
                for ix, selection in enumerate((2, second, 1, 2, 0)):
                    if ix:
                        engine.apply(s, {'type':'next' if ix < 3 else 'retry'})
                    if ix != 1:
                        engine.apply(s, {'type':'hint'})
                    qid = engine.view(s)['question']['id']
                    engine.apply(s, {'type':'answer', 'question_id':qid, 'choice':selection, 'confidence':'sure'})
                    raw = json.dumps(engine.view(s), ensure_ascii=False)
                    self.assertNotRegex(raw, CJK)
                    self.assertNotRegex(raw, FORBIDDEN)

    def test_review_shows_original_data_without_revealing_future_questions(self):
        for scene in engine.SCENES:
            for second in (0, 1):
                state = dict(engine.fresh(), scene=scene)
                history = []
                for ix, choice in enumerate((0, second, 0, 1, 2)):
                    if ix:
                        engine.apply(state, {'type':'next' if ix < 3 else 'retry'})
                    prompt = engine.view(state)
                    q = prompt['question']
                    self.assertIsNone(prompt['feedback'])
                    self.assertNotIn('solution', json.dumps(prompt))
                    engine.apply(state, {'type':'answer', 'choice':choice, 'confidence':'unknown',
                                         'question_id':q['id']})
                    answer = engine.view(state)['feedback']
                    history.append((q, choice, answer['answer']))
                    if ix < 2:
                        self.assertNotIn('reviews', answer)
                        continue
                    rows = answer['reviews']
                    self.assertEqual(len(rows), ix + 1)
                    for row, (old, picked, expected) in zip(rows, history):
                        self.assertEqual(row['prompt'], old['prompt'])
                        self.assertEqual(row['groups'], old['groups'])
                        self.assertEqual(row['choice'], old['options'][picked])
                        self.assertEqual(row['solution'], old['options'][expected])
                    self.assertEqual(engine.view(json.loads(json.dumps(state)))['feedback']['reviews'], rows)
                engine.apply(state, {'type':'restart', 'scene':scene})
                new = engine.view(state)
                self.assertEqual(len(new['previous_rounds'][0]['results']), 5)
                for private in ('reviews', 'solution', 'choice', 'explanation', 'selected', 'alternate'):
                    self.assertNotIn(f'"{private}"', json.dumps(new))

    def test_assets_work_under_a_prefix_and_match_both_recipes(self):
        doc = Resources()
        doc.feed((server.WEB/'index.html').read_text())
        self.assertEqual(doc.lang, 'en')
        self.assertEqual(doc.assets, {'./'+f for f in server.FILES if f not in ('index.html', 'OFL.txt')})
        recipe = (ROOT/'Dockerfile').read_text()
        ignored = (ROOT/'.dockerignore').read_text().splitlines()
        for name in server.FILES:
            self.assertIn('web/'+name, recipe)
            self.assertIn('!web/'+name, ignored)
        for file in ('app.js', 'art.js', 'index.html', 'app.css', 'learning.css', 'sampling.js'):
            self.assertNotRegex((server.WEB/file).read_text(), r'https?://|localStorage|sessionStorage|indexedDB')
        self.assertEqual((server.WEB/'dm-sans.woff2').read_bytes()[:4], b'wOF2')
        self.assertIn('SIL OPEN FONT LICENSE', (server.WEB/'OFL.txt').read_text())
        self.assertIn('tiiny-expand:'+server.VERSION, (ROOT/'compose.yaml').read_text())

    def test_store_icon_is_a_square_png(self):
        image = (ROOT/'icon.png').read_bytes()
        self.assertEqual(image[:8], b'\x89PNG\r\n\x1a\n')
        self.assertEqual(struct.unpack('>II', image[16:24]), (512,512))

    def test_agent_store_build_entry_and_runtime_settings(self):
        compose = (ROOT/'compose.yaml').read_text()
        self.assertIn('MIT License', (ROOT/'LICENSE').read_text())
        self.assertIn('!LICENSE', (ROOT/'.dockerignore').read_text().splitlines())
        self.assertIn(' LICENSE ', (ROOT/'Dockerfile').read_text())
        self.assertIn('build:\n      context: .\n      dockerfile: Dockerfile', compose)
        self.assertEqual(compose.count('tiiny.web.port'), 1)
        self.assertIn('labels:\n      tiiny.web.port: "8080"', compose)
        self.assertIn('EXPOSE 8080\n', (ROOT/'Dockerfile').read_text())
        self.assertIn('USER 10001:10001\n', (ROOT/'Dockerfile').read_text())
        self.assertIn('chmod 0755 /app/web', (ROOT/'Dockerfile').read_text())
        self.assertIn('chmod 0700 /data', (ROOT/'Dockerfile').read_text())
        for item in ('platform: linux/arm64', 'host.docker.internal:host-gateway',
                     'TIINY_BASE_URL: "${TIINY_BASE_URL:-http://host.docker.internal:8800/v1}"',
                     'TIINY_API_KEY: "${TIINY_API_KEY:-}"', 'expand-learning:/data'):
            self.assertIn(item, compose)
        for item in ('network_mode:', 'privileged:', 'ports:', 'pull_policy:', 'docker.sock'):
            self.assertNotIn(item, compose)


if __name__ == '__main__':
    unittest.main()
