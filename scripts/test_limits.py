"""Test the shared start limit without creating a sandbox or starting the model."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'release/space/server'))
from answer import reserve

class TestLimits(unittest.TestCase):
    def test_window(self):
        with TemporaryDirectory() as d:
            ledger=Path(d)/'starts.json'
            for i in range(12):
                self.assertEqual(reserve(ledger,1000+i),0)
            self.assertEqual(reserve(ledger,1012),3588)
            self.assertEqual(reserve(ledger,4599),1)
            self.assertEqual(json.loads(ledger.read_text()),list(range(1000,1012)))
            self.assertEqual(reserve(ledger,4600),0)
            self.assertEqual(reserve(ledger,4600),1)
            self.assertEqual(reserve(ledger,9600),0)
            self.assertEqual(json.loads(ledger.read_text()),[9600])

if __name__=='__main__':unittest.main()
