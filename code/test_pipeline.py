import unittest
import json
import torch
from prepare import corpus,challenge,prepare
from scope import STUDY_ONLY
from train import grpo_loss
from split import partition,balance
from policy import group_rewards, sft_examples
from train import policy
from unittest.mock import patch
from pathlib import Path
from voice import has_frame
from source import LENGTHS

class TestPipeline(unittest.TestCase):
    def test_coverage(self):
        src=corpus()
        self.assertEqual(len(src),383)
        self.assertEqual(len(set(x['answer'] for x in src.values())),383)
        self.assertFalse(STUDY_ONLY-set(src))
        for n,expected in enumerate(LENGTHS,1):
            numbers=[int(i) for r in src.values() if r['chapter']==n for i in r['section'].split('.')[1].split('-')]
            self.assertEqual(numbers,list(range(1,expected+1)))
    def test_challenge(self):
        qs=list(challenge())
        self.assertEqual(len(set(q['question'] for q in qs)),52)
        self.assertTrue(all(set(q['accepted']).issubset(corpus()) for q in qs))
        self.assertTrue(all(set(q['accepted'])-STUDY_ONLY for q in qs if q['kind']=='life'))
    def test_filters(self):
        kept,excluded=prepare([
            dict(turn=0,section='2.16',raw='LIFE|Should the children get a treat?'),
            dict(turn=0,section='7.21',raw='LIFE|Should I pause before sending this email?\nLIFE|Should I pause before sending this email?\nLIFE|Should I ponder and deliberate before you make a move?')
        ])
        self.assertEqual(len(kept),1)
        self.assertEqual({q['reason'] for q in excluded},{'quote_leak','duplicate','literary_context_only'})
    def test_split(self):
        candidates=[dict(id=s+'|'+str(t),kind='life',question='what about '+s+' '+str(t),turn=t,section=s) for s in corpus() for t in range(3)]
        out,_=partition(candidates,[dict(q,score=4) for q in candidates])
        self.assertEqual(sum(map(len,out.values())),len(candidates))
        self.assertFalse({q['section'] for q in out['unseen']} & {q['section'] for q in out['train']})
    def test_voice(self):
        old={x['section']:x['answer'] for x in json.loads(Path('data/giles_original.json').read_text())}
        src=corpus()
        self.assertEqual(sum(q['answer']!=old[k] for k,q in src.items()),28)
        for k,r in src.items():
            self.assertIn(r['answer'],old[k])
            self.assertFalse(has_frame(r['answer']))
        for text in ['Sun Tzŭ said: Stand still.','If I were Sun Tzu, I would say...','I should answer, Yes.','Here is the quote:', '“He wins.”']:
            self.assertTrue(has_frame(text))
    def test_policy(self):
        # Two valid replies have a shared prefix. Their branch splits only their joint mass.
        paths=[[2,4,9],[2,6,9],[5,9]]
        raw=torch.zeros((1,10),requires_grad=True)
        with patch('train.logits',return_value=raw):
            lp=policy(None,[0],paths)
            self.assertTrue(torch.allclose(lp.exp(),torch.tensor([.25,.25,.5])))
            (-lp[0]).backward()
            self.assertLess(raw.grad[0,2],0)
            self.assertLess(raw.grad[0,4],0)
    def test_only_verse_targets(self):
        class Tokenizer:
            unk_token_id=-1
            def apply_chat_template(self,*args,**kwargs): return [1]
            def convert_tokens_to_ids(self,x): return 0
            def encode(self,s,**kwargs): return list(s.encode())
        src=corpus()
        q=dict(question='What matters?',section='1.1',answer=src['1.1']['answer'],candidates=list(src)[:8])
        examples=sft_examples(Tokenizer(),[q],src)
        self.assertEqual(len(examples),3)
        from policy import messages
        self.assertEqual(messages(q,bare=True),[dict(role='user',content=q['question'])])
        for inputs,answer in examples:
            self.assertEqual(bytes(answer[:-1]).decode(),q['answer'])
    def test_advice(self):
        from scope import ELIGIBLE
        from advice import FACT,near
        from prepare import rows,words
        self.assertTrue(ELIGIBLE<=set(corpus()))
        self.assertTrue(all(set(q['accepted'])&ELIGIBLE for q in challenge()))
        self.assertTrue(FACT.search('What is the capital of Italy?'))
        self.assertTrue(FACT.search('What does the word mean?'))
        self.assertFalse(FACT.search('My sister stopped calling. Should I give her space?'))
        self.assertTrue(near(set(words('How should I handle this?')),set(words('How should I handle this!'))))
        self.assertEqual(len(rows('community')),86)
        for w in rows('community'):
            self.assertTrue(set(w['sections'])<=ELIGIBLE)
            self.assertEqual(w['adapted'],w['question']!=w['original_question'])
            self.assertTrue(w['url'] and w['license'] and w['author'])
    def test_balance(self):
        data=[dict(id=str(i),question='community garden' if i<10 else 'neighborhood show',kind='life',judge_score=3+(i==9)) for i in range(100)]
        kept,lost=balance(data)
        self.assertEqual(len(lost),7)
        self.assertTrue(data[9] in kept)
        self.assertEqual(kept,balance(data)[0])
    def test_reward_order(self):
        r=group_rewards([dict(id='A',candidates=['1.2','1.1'])],
                        [dict(id='A',section='1.1',score=4),dict(id='A',section='1.2',score=0)])
        self.assertEqual(r,[[0,1]])
    def test_microbatches(self):
        from train import sft_batch,microbatches
        from types import SimpleNamespace
        class Small(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.embedding=torch.nn.Embedding(10,10)
            def forward(self,input_ids,attention_mask,logits_to_keep,**kw):
                x=self.embedding(input_ids)*attention_mask.unsqueeze(-1)
                return SimpleNamespace(logits=x.cumsum(1)[:,-logits_to_keep:])
        model=Small()
        tok=SimpleNamespace(pad_token_id=0)
        batch=[([1,2],[3,4,5]),([5],[6]),([7,5,4,1],[3,1])]
        total=sum(sft_batch(model,tok,[item]) for item in batch)
        grad=torch.autograd.grad(total,model.embedding.weight)[0]
        batched=sum(sft_batch(model,tok,items) for items in microbatches(batch))
        self.assertTrue(torch.allclose(batched,total))
        self.assertTrue(torch.allclose(grad,torch.autograd.grad(batched,model.embedding.weight)[0]))
    def test_batched_policy(self):
        from evaluate import rank_batch
        from types import SimpleNamespace
        class Small(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.embedding=torch.nn.Embedding(10,10)
            def forward(self,input_ids,attention_mask,**kw):
                x=self.embedding(input_ids)*attention_mask.unsqueeze(-1)
                return SimpleNamespace(logits=x.sum(1,keepdim=True))
        model=Small()
        tok=SimpleNamespace(pad_token_id=0)
        batch=[dict(candidates=[1,2,3],ids=x) for x in [[1,2],[4],[6,8,3]]]
        paths=[[1,2,9],[1,4,9],[6,9]]
        def fake(m,ids,keep):
            return m.embedding(torch.tensor(ids)).sum(0,keepdim=True)
        with patch('evaluate.prompt',side_effect=lambda t,q,s:q['ids']),patch('evaluate.actions',return_value=paths),patch('train.logits',side_effect=fake):
            lp=rank_batch(model,tok,batch,{},chunk=2)
            for q,y in zip(batch,lp):
                self.assertTrue(torch.allclose(policy(model,q['ids'],paths),y))
    def test_grpo(self):
        for scores in [[1.,0.],[.5,.5]]:
            x=torch.zeros(2,requires_grad=True)
            logp=x.log_softmax(0)
            ref=logp.detach()
            loss,kl=grpo_loss(logp,ref,ref,torch.tensor([0,1,0,1]),torch.tensor(scores))
            loss.backward()
            self.assertEqual(kl.item(),0)
            self.assertTrue(torch.isfinite(x.grad).all())
            if scores[0]>scores[1]: self.assertLess(x.grad[0],x.grad[1])
            else: self.assertEqual(x.grad.abs().max(),0)

if __name__=='__main__': unittest.main()
