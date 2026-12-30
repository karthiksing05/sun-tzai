"""Synthetic checks. Never write test events into production counters."""
import unittest, json, sys
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'release/space/server'))
from topics import classify, record

class Topics(unittest.TestCase):
    def test_classifier(self):
        for text, expected in [
            ('My CO-WORKER took the credit', 'work'),('Do I trust my brother?', 'relationships'),
            ('How should I study for exams?', 'learning'), ('Can I change my habits and focus?', 'habits'),
            ('How can I end an argument?', 'conflict'),('Why am I afraid of failure?', 'confidence'),
            ('Should I stay or leave?', 'decisions'),('A new fork in the road', 'other')]:
            self.assertEqual(classify(text), expected)
    def test_aggregate_only(self):
        with TemporaryDirectory() as temp:
            p=Path(temp)/'topics.json'
            now=date(2026,12,30)
            record('Should I stay?',p,now-timedelta(days=30))
            record('I fear this',p,now-timedelta(days=29))
            record('I disagree with my coworker ALEX at 192.0.2.3',p,now)
            record('Nora asked me to be a manager',p,now)
            record('How can I apologize to my brother?',p,now)
            self.assertEqual(json.loads(p.read_text()),{'2026-12-01':{'confidence':1},'2026-12-30':{'work':2,'relationships':1}})
            self.assertEqual(list(p.parent.iterdir()),[p])

if __name__=='__main__':unittest.main()
