import unittest,sys
from shared import *
import torch
from learner import objective,supervised
from curate import parse
from write import examples
from benchmark import build
class Checks(unittest.TestCase):
    def test_cross(self):
        from cross import build as families
        from principles import tasks
        data=families()
        self.assertEqual(len(data),96)
        self.assertEqual(len(rows('voice_bridge')),24)
        self.assertEqual(len(rows('voice_contrast')),72)
        if Path('data/voice_train.jsonl').exists():
            jobs=tasks()
            self.assertEqual(len(set(q['id'] for q,k in jobs)),832)
            self.assertEqual(sum(k=='transfer' for q,k in jobs),640)
            self.assertTrue(set(q['question'] for q,k in jobs).isdisjoint(x['question'] for x in data))
    def test_transfer(self):
        from assessor import score,DIMENSIONS
        from principles import BAN
        high={k:4 for k in DIMENSIONS}
        line='A quiet record outlasts a loud accusation.'
        self.assertAlmostEqual(score(high,line),1.)
        self.assertLessEqual(score(dict(high,distinction=1),line),.3)
        self.assertLessEqual(score(dict(high,transfer=1),line),.3)
        self.assertTrue(BAN.search('Present the draft to your manager.'))
        self.assertFalse(BAN.search(line))
        self.assertEqual(score(high,'Sun Tzu said: '+line),0.)
    def test_frames(self):
        for case in ['Sun Tzu said: look.','If I were Sun Tzŭ, I would say ...','DILEMMA|my problem', 'Final: Stop.','Here is a response.','<thought>wait','As an AI, hello.']:
            self.assertTrue(framed(case))
        self.assertFalse(framed('Ask where the road divides.'))
    def test_reproduction(self):
        self.assertTrue(facts(corpus()['3.2']['answer'])['long_copy'])
        self.assertTrue(facts(corpus()['7.21']['answer'])['exact'])
        s={k:4 for k in FIELDS}
        self.assertEqual(reward(s,'Sun Tzu said: the answer lies within.'),0.)
        self.assertLess(reward(s,corpus()['3.2']['answer']),1.)
    def test_counts(self):
        self.assertEqual(len(examples()),2239)
        self.assertEqual(len(rows('rl')),384)
        build()
        self.assertEqual(len(rows('voice_test')),104)
    def test_markup(self):
        self.assertFalse(parse('I would say ...'))
        self.assertEqual(parse('DILEMMA|keep going\nPRINCIPLE|time\nADVICE|finish\nFINAL|Your work is done.')['final'],'Your work is done.')
    def test_pg(self):
        lp=torch.tensor([-.6,-.4],requires_grad=True)
        old=lp.detach().clone()
        for sign in [1,-1]:
            loss,k,c=objective(lp,old,old,sign)
            self.assertEqual(float(k),0.)
            self.assertEqual(float(c),0.)
            grad=torch.autograd.grad(loss,lp)[0]
            self.assertTrue((grad*sign<0).all())
        self.assertTrue(float(objective(lp+.8,old,old,1)[2])>0)
    def test_no_hidden_tags(self):
        from unittest.mock import patch
        class Mock:
            unk_token_id=100000
            def convert_tokens_to_ids(self,t):return 0
            def encode(self,t,**kw):return list(t.encode())
            def apply_chat_template(self,messages,**kw):return [1]
        target='Go to him where the others cannot hear.'
        with patch('learner.rows',return_value=[dict(response=target,question='What should I do?',id='a',origin='original',principle='hidden')]):
            for _,tokens in supervised(Mock()):self.assertEqual(bytes(tokens[:-1]).decode(),target)
if __name__=='__main__':unittest.main()
