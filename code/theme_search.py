"""Optional assisted retrieval ablation. Only source spans can be emitted."""
from pathlib import Path
from prepare import corpus,rows,digest,save
from scope import ELIGIBLE
from retrieve import MODEL,ENCODER_REVISION
import random,json,numpy as np

def similarities(queries,train,device='cpu',fallback=True):
    from transformers import AutoModel,AutoTokenizer
    import torch
    torch.set_num_threads(min(torch.get_num_threads(),4))
    themes=dict(line.split('|',1) for line in Path('data/themes.txt').read_text().splitlines())
    assert themes.keys()==ELIGIBLE
    sections=list(themes)
    src=corpus()
    texts=[themes[s] for s in sections]+[src[s]['answer'] for s in sections]+[r['question'] for r in train]
    tok=AutoTokenizer.from_pretrained(MODEL,revision=ENCODER_REVISION)
    model=AutoModel.from_pretrained(MODEL,revision=ENCODER_REVISION).eval().to(device)
    @torch.inference_mode()
    def embed(data):
        parts=[]
        for i in range(0,len(data),64):
            batch=tok(data[i:i+64],padding=True,max_length=256,truncation=True,return_tensors='pt').to(device)
            mask=batch.attention_mask.unsqueeze(-1)
            vec=(model(**batch).last_hidden_state*mask).sum(1)/mask.sum(1)
            parts.append(torch.nn.functional.normalize(vec,dim=-1).cpu().numpy())
        return np.concatenate(parts)
    query=embed([x['question'] for x in queries])
    index=embed(texts)
    count=len(sections)
    theme=query@index[:count].T
    verse=query@index[count:2*count].T
    vec=index[2*count:]
    sim=query@vec.T
    byid={x['id']:n for n,x in enumerate(train)}
    for i,x in enumerate(queries):
        if x['id'] in byid:sim[i,byid[x['id']]]=-1
    groups=[[i for i,x in enumerate(train) if x['section']==s] for s in sections]
    nearest=np.stack([sim[:,g].max(1) if g else (np.maximum(theme[:,k],verse[:,k]) if fallback else verse[:,k]) for k,g in enumerate(groups)],axis=1)
    centroids=np.stack([vec[g].mean(0) if g else index[k] for k,g in enumerate(groups)])
    center=query@(centroids/np.linalg.norm(centroids,axis=1,keepdims=True)).T
    return sections,theme,verse,nearest,center

def order(sims,blend,slots):
    sections,theme,verse,nearest,center=sims
    source=np.maximum(theme,verse)
    weight_a,weight_b=blend
    joint=(1-weight_a-weight_b)*np.maximum(nearest,verse)+weight_a*source+weight_b*center
    ranks=np.argsort(-joint,axis=1)
    anchors=np.argsort(-source,axis=1)
    for row,extra in zip(ranks,anchors):
        chosen=list(row[:8-slots])
        for i in extra:
            if len(chosen)==8:break
            if i not in chosen: chosen.append(i)
        yield [sections[i] for i in chosen]

def validation():
    queries=rows('validation')
    sims=similarities(queries,rows('train'),fallback=False)
    results=[]
    for blend in [(0,0),(.15,.15),(.25,.2),(.4,.2),(.5,.25),(.7,.15),(1,0)]:
        for slots in [0,1,2]:
            choices=list(order(sims,blend,slots))
            hit=[c.index(q['section']) if q['section'] in c else None for c,q in zip(choices,queries)]
            out=dict(blend=blend,slots=slots,recall=sum(x is not None for x in hit)/len(hit),
                     first=sum(x==0 for x in hit)/len(hit))
            results.append(out)
            print(blend,slots,round(out['recall'],3),round(out['first'],3))
    Path('reports/theme-validation.json').write_text(json.dumps(results,indent=2)+'\n')


BLEND=(.4,.2)
SLOTS=0

def search(queries,train,device='cpu'):
    return list(order(similarities(queries,train,device),BLEND,SLOTS))

def prepare_eval():
    names=['validation','test','unseen','challenge']
    groups=[rows(n) for n in names]
    result=iter(search([x for g in groups for x in g],rows('train')))
    metrics={}
    for name,group in zip(names,groups):
        out=[]
        for q in group:
            candidates=next(result)
            first=candidates[0]
            keys=q['accepted'] if 'accepted' in q else [q['section']]
            hit=any(k in candidates for k in keys)
            random.Random(digest(q['id']+'-order')).shuffle(candidates)
            out.append(dict(q,candidates=candidates,retrieval_first=first,retrieved=hit))
        metrics[name]={}
        for method,items in [('nearest',rows('rank_'+name)),('theme',out)]:
            metrics[name][method]=dict(n=len(items),recall=sum(r['retrieved'] for r in items),
                first=sum(r['retrieval_first'] in (r['accepted'] if 'accepted' in r else [r['section']]) for r in items))
        print(name,metrics[name])
        save('theme_'+name,out)
    Path('reports/retrieval.json').write_text(json.dumps(metrics,indent=2)+'\n')

if __name__=='__main__':
    import sys
    if '--tune' in sys.argv: validation()
    else: prepare_eval()
