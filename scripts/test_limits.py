"""Test the shared start limit without creating a sandbox or starting the model."""
import json, os, io, fcntl
from contextlib import redirect_stdout
from unittest.mock import patch
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'release/space/server'))
import answer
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

    def test_worker_rejects_busy_and_full_before_inference(self):
        wd=Path.cwd()
        with TemporaryDirectory() as d, patch.object(answer,'root',Path(d)), patch.object(sys,'argv',['answer.py']), patch('subprocess.Popen') as spawn:
            def invoke():
                with patch.object(sys,'stdin',io.TextIOWrapper(io.BytesIO(b'What should I study today?'))), redirect_stdout(io.StringIO()) as output:
                    answer.main()
                    return json.loads(output.getvalue())
            try:
                with (Path(d)/'request.lock').open('w') as lock:
                    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                    self.assertEqual(invoke(),{'error':'busy'})
                self.assertFalse((Path(d)/'starts.json').exists())
                (Path(d)/'starts.json').write_text(json.dumps([1000]*12))
                with patch.object(answer.time,'time',return_value=1100):
                    self.assertEqual(invoke(),{'error':'capacity','retry':3500})
                spawn.assert_not_called()
                self.assertFalse((Path(d)/'topics.json').exists())
            finally:
                os.chdir(wd)

if __name__=='__main__':unittest.main()
