"""Separate natural generation fidelity, retrieval recall and answer choice accuracy."""
import argparse, json, os
from pathlib import Path
import torch
from prepare import words,rows,corpus
from policy import actions,prompt,branches
from voice import has_frame
from train import load_student,policy

def measure(log):
    n=len(log)
    if n==0: return {}
    additional=['bare_is_quotation','bare_hit','bare_framed'] if log[0].get('bare') is not None else []
    return dict(n=n,**{k:round(sum(bool(x[k]) for x in log)/n,4) for k in additional+
           ['retrieved','nearest_hit','rank_hit','raw_is_quotation','raw_hit','normalized_quote','normalized_hit','raw_framed']},
           distinct_ranked=len(set(x['ranked'] for x in log)),
           distinct_raw=len(set(x['raw'] for x in log)))

def batch_generate(model,tok,items,bare=False):
    encoded=[prompt(tok,q,bare=bare) for q in items]
    width=max(map(len,encoded))
    x=torch.tensor([[tok.pad_token_id]*(width-len(t))+t for t in encoded],device='cuda')
    mask=torch.tensor([[0]*(width-len(t))+[1]*len(t) for t in encoded],device='cuda')
    y=model.generate(input_ids=x,attention_mask=mask,max_new_tokens=192,
                     do_sample=False,pad_token_id=tok.pad_token_id)
    return [a.strip() for a in tok.batch_decode(y[:,width:],skip_special_tokens=True)]

def rank_batch(model,tok,items,src,chunk=8):
    # Batching all branching nodes is equivalent to scoring each prefix separately.
    prompts=[prompt(tok,q,src) for q in items]
    work=[(i,prompts[i]+prefix,tokens,groups) for i,q in enumerate(items)
          for prefix,tokens,groups in branches(actions(tok,q,src))]
    work.sort(key=lambda x:len(x[1]))
    totals=[[0.]*len(q['candidates']) for q in items]
    position=0
    while position<len(work):
        batch=work[position:position+chunk]
        width=max(len(r[1]) for r in batch)
        device=next(model.parameters()).device
        x=torch.tensor([[tok.pad_token_id]*(width-len(t))+t for _,t,_,_ in batch],device=device)
        mask=torch.tensor([[0]*(width-len(t))+[1]*len(t) for _,t,_,_ in batch],device=device)
        try:
            scores=model(input_ids=x,attention_mask=mask,use_cache=False,logits_to_keep=1).logits[:,0].float()
        except torch.cuda.OutOfMemoryError:
            if chunk==1: raise
            chunk=max(1,chunk//2)
            torch.cuda.empty_cache()
            continue
        for row,(i,_,tokens,groups) in enumerate(batch):
            lp=scores[row,tokens].log_softmax(0)
            for j,leaves in enumerate(groups):
                for leaf in leaves: totals[i][leaf]=totals[i][leaf]+lp[j]
        position+=len(batch)
    return [torch.stack(v) for v in totals]

@torch.inference_mode()
def evaluate(model,tok,group,src,test_bare=False):
    refs={v['answer']:k for k,v in src.items()}
    normalized={tuple(words(t)):k for t,k in refs.items()}
    size=int(os.getenv('EVAL_BATCH','32'))
    i=0
    while i<len(group):
        batch=group[i:i+size]
        try:
            free=batch_generate(model,tok,batch)
            bare=batch_generate(model,tok,batch,bare=True) if test_bare else [None]*len(batch)
        except torch.cuda.OutOfMemoryError:
            if size<=1: raise
            size//=2
            torch.cuda.empty_cache()
            continue
        lps=rank_batch(model,tok,batch,src)
        for q,raw,plain,lp in zip(batch,free,bare,lps,strict=True):
            choice=q['candidates'][int(lp.argmax())]
            acceptable=q['accepted'] if 'accepted' in q else [q['section']]
            norm=normalized.get(tuple(words(raw)))
            yield dict(id=q['id'],question=q['question'],accepted=acceptable,
                       retrieved=q['retrieved'],nearest_hit=q['retrieval_first'] in acceptable,
                       ranked=choice,quote=src[choice]['answer'],rank_hit=choice in acceptable,
                       raw=raw,raw_framed=has_frame(raw),raw_is_quotation=raw in refs,raw_hit=refs.get(raw) in acceptable,
                       normalized_quote=bool(norm),normalized_hit=norm in acceptable,
                       bare=plain,bare_is_quotation=plain in refs,bare_framed=has_frame(plain or ''),
                       bare_hit=refs.get(plain) in acceptable,
                       raw_section=refs.get(raw),probabilities=lp.exp().tolist(),candidates=q['candidates'])
        i+=len(batch)
        print('evaluated',i,'of',len(group),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--adapter')
    p.add_argument('--label',required=True)
    p.add_argument('--limit',type=int)
    p.add_argument('--quant',action='store_true')
    p.add_argument('--splits',nargs='+',default=['validation'])
    args=p.parse_args()
    student,tok=load_student('eval',args.adapter,args.quant)
    target=Path('reports')/args.label
    target.mkdir(exist_ok=True,parents=True)
    for name in args.splits:
        answers=[]
        with (target/(name+'.jsonl')).open('w') as f:
            for x in evaluate(student,tok,rows('theme_'+name)[:args.limit],corpus(),test_bare=name=='challenge'):
                answers.append(x)
                print(json.dumps(x,ensure_ascii=False),file=f,flush=True)
        print(name,measure(answers),flush=True)
        (target/(name+'.json')).write_text(json.dumps(measure(answers),indent=2)+'\n')
    # Separate qualitative panel, never used in checkpoint selection or headline metrics.
    if 'validation' in args.splits and Path('data/field.jsonl').exists():
        items=[dict(q,accepted=[],retrieved=False,retrieval_first=None) for q in rows('field')]
        with (target/'field.jsonl').open('w') as f:
            for x in evaluate(student,tok,items,corpus(),test_bare=True):
                for k in ['nearest_hit','accepted','retrieved','raw_hit','normalized_hit','bare_hit','rank_hit']:
                    x.pop(k,None)
                print(json.dumps(x,ensure_ascii=False),file=f,flush=True)
