"""Shortlist passages from the complete source + training questions only."""
import argparse, random
from collections import Counter
from scope import ELIGIBLE
from prepare import corpus,rows,save,digest
MODEL='sentence-transformers/all-MiniLM-L6-v2'
ENCODER_REVISION='1110a243fdf4706b3f48f1d95db1a4f5529b4d41'
N_CANDIDATES=8

def shortlist(texts,refs,query_ids,query_texts,ref_ids,device,study):
    import numpy as np
    import torch,torch.nn.functional as F
    from transformers import AutoTokenizer,AutoModel
    tok=AutoTokenizer.from_pretrained(MODEL,revision=ENCODER_REVISION)
    encoder=AutoModel.from_pretrained(MODEL,revision=ENCODER_REVISION).eval().to(device)
    @torch.no_grad()
    def embed(items):
        result=[]
        for i in range(0,len(items),64):
            enc=tok(items[i:i+64],padding=True,truncation=True,max_length=256,return_tensors='pt').to(device)
            hs=encoder(**enc).last_hidden_state
            mask=enc.attention_mask.unsqueeze(-1)
            result.append(F.normalize((hs*mask).sum(1)/mask.sum(1),dim=-1).cpu().numpy())
        return np.concatenate(result,axis=0)
    vec=embed(texts)
    rep=embed(query_texts)
    byid={r:i for i,r in enumerate(ref_ids)}
    result=[]
    for offset in range(0,len(rep),512):
        sim=rep[offset:offset+512]@vec.T
        for i,scores in enumerate(sim):
            identity=query_ids[offset+i]
            if identity in byid: scores[byid[identity]]=-2
            found=[]
            for j in np.argsort(-scores):
                if refs[j] not in ELIGIBLE: continue
                if refs[j] not in found: found.append(refs[j])
                if len(found)==N_CANDIDATES: break
            result.append(found)
    return result

def search(queries,train,device):
    src=corpus()
    texts=[r['answer'] for r in src.values()]+[r['question'] for r in train]
    refs=list(src)+[r['section'] for r in train]
    ref_ids=['verse:'+s for s in src]+[r['id'] for r in train]
    return shortlist(texts,refs,[r['id'] for r in queries],[r['question'] for r in queries],ref_ids,device,[r.get('kind')=='book' for r in queries])

def make(device):
    names=['train','validation','test','unseen','challenge']
    allq={s:rows(s) for s in names}
    assert len({x['id'] for group in allq.values() for x in group})==sum(map(len,allq.values()))
    ranked=iter(search([q for s in names for q in allq[s]],allq['train'],device))
    randomizer=random.Random(8791)
    for name in names:
        result=[]
        for q in allq[name]:
            choices=next(ranked)
            matches=q['accepted'] if 'accepted' in q else [q['section']]
            hit=any(k in choices for k in matches)
            # Only inject target for supervised learning. Report natural recall separately.
            candidates=choices[:]
            if name=='train' and not hit: candidates[-1]=q['section']
            randomizer.shuffle(candidates)
            result.append(dict(q,candidates=candidates,retrieval_first=choices[0],retrieved=hit))
        print(name,len(result),'recall',sum(q['retrieved'] for q in result)/max(1,len(result)))
        save('rank_'+name,result)
    train=[q for q in rows('rank_train') if q['kind']=='life' and q['turn']!=3 and q['retrieved'] and q['judge_score']>=3]
    randomizer.shuffle(train)
    # Random allocation keeps both 3s and 4s available to each training stage.
    # Dedicate a subset to RL. SFT must exclude these question IDs.
    selected=train[:min(512,len(train)//3)]
    print('RL',len(selected))
    save('rl',selected)
    save('reward_inputs', [dict(id=q['id'],section=s,question=q['question']) for q in selected for s in q['candidates']])
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--device',default='cpu')
    make(p.parse_args().device)
