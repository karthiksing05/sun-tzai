"""Interactive interface with a cached text index. Returns one verified excerpt."""
import random
from prepare import corpus,rows,digest
from policy import prompt,actions
from scope import ELIGIBLE
from train import load_student,policy
from voice import has_frame
from theme_search import BLEND,SLOTS,order
from retrieve import MODEL,ENCODER_REVISION
from pathlib import Path

class VerseAdvisor:
    def __init__(self,adapter,quant=True):
        from transformers import AutoModel,AutoTokenizer
        import numpy as np
        self.src=corpus()
        self.encoder=AutoModel.from_pretrained(MODEL,revision=ENCODER_REVISION).eval()
        self.tok=AutoTokenizer.from_pretrained(MODEL,revision=ENCODER_REVISION)
        train=rows('train')
        theme=dict(s.split('|',1) for s in Path('data/themes.txt').read_text().splitlines())
        assert set(theme)==ELIGIBLE
        self.sections=list(theme)
        self.themes=self.embed(list(theme.values()))
        self.passages=self.embed([self.src[k]['answer'] for k in self.sections])
        self.examples=self.embed([x['question'] for x in train])
        self.groups=[[i for i,x in enumerate(train) if x['section']==k] for k in self.sections]
        self.center=np.stack([self.examples[g].mean(0) if g else self.themes[k] for k,g in enumerate(self.groups)])
        self.center/=np.linalg.norm(self.center,axis=1,keepdims=True)
        self.model,self.tokenizer=load_student('eval',adapter,quant)

    def embed(self,texts):
        import torch,numpy as np
        result=[]
        with torch.inference_mode():
            for i in range(0,len(texts),64):
                x=self.tok(texts[i:i+64],padding=True,truncation=True,max_length=256,return_tensors='pt')
                mask=x.attention_mask.unsqueeze(-1)
                hidden=(self.encoder(**x).last_hidden_state*mask).sum(1)/mask.sum(1)
                result.append(torch.nn.functional.normalize(hidden,dim=-1).numpy())
        return np.concatenate(result)

    def candidates(self,question):
        import numpy as np
        query=self.embed([question])
        theme=query@self.themes.T
        verse=query@self.passages.T
        sim=query@self.examples.T
        nearest=np.stack([sim[:,g].max(1) if g else np.maximum(theme[:,k],verse[:,k])
                          for k,g in enumerate(self.groups)],axis=1)
        return next(order((self.sections,theme,verse,nearest,query@self.center.T),BLEND,SLOTS))

    def __call__(self,question):
        import torch
        question=question.strip()
        if not question: raise ValueError('Please supply a question.')
        candidates=self.candidates(question)
        random.Random(digest('u-'+digest(question)+'-order')).shuffle(candidates)
        item=dict(question=question,candidates=candidates)
        with torch.inference_mode():
            probabilities=policy(self.model,prompt(self.tokenizer,item,self.src),actions(self.tokenizer,item,self.src))
        section=candidates[int(probabilities.argmax())]
        answer=self.src[section]['answer']
        assert section in ELIGIBLE and not has_frame(answer)
        return answer
