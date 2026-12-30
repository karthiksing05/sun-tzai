"""Fresh supervised adapter and sampled-token group-relative policy optimization."""
from shared import *
import json,random,math,time,sys,hashlib
from collections import defaultdict
import torch
import torch.nn.functional as F
from train import load_student,microbatches,sft_batch,checkpoint
from policy import answer_ids
from infer import padded

def supervised(tok,transfer=False):
    pool=[]
    for q in rows('voice_abstract_train' if transfer else 'voice_train'):
        completion=answer_ids(tok,q['response'])
        assert not framed(q['response'])
        # Bare prompts include the authentic quote component. Guided prompts teach invention.
        pool.append((ids(tok,q['question'],False),completion))
        if q['origin']=='original' and (q['view']==0 if transfer else int(digest(q['id']),16)%2==0):
            pool.append((ids(tok,q['question'],True),completion))
    return pool

def logprobs(model,tok,examples):
    # Retain the exact sampled token IDs, including the stop token where present.
    inputs=[prefix+completion[:-1] for prefix,completion in examples]
    x,mask=padded(inputs,tok)
    keep=max(len(c) for _,c in examples)
    y=torch.tensor([[0]*(keep-len(c))+c for _,c in examples],device=x.device)
    logits=model(input_ids=x,attention_mask=mask,use_cache=False,logits_to_keep=keep).logits
    token_logp=-F.cross_entropy(logits.float().flatten(0,1),y.flatten(),reduction='none').view_as(y)
    return [v[-len(t):] for v,(_,t) in zip(token_logp,examples,strict=True)]

def objective(logp,old,reference,advantage,beta=.035):
    ratio=(logp-old).exp()
    clipped=ratio.clamp(.8,1.2)
    pg=torch.minimum(advantage*ratio,advantage*clipped)
    r=(reference-logp).clamp(-12,12)
    kl=torch.expm1(r)-r
    return (-pg+beta*kl).mean(),kl.detach().mean(),((ratio.detach()-1).abs()>.2).float().mean()

def score_groups(prefix):
    pool=rows(prefix)
    grade={r['id']:r for r in rows(prefix+'_scores')}
    assert len(grade)==len(pool)==768
    groups=defaultdict(list)
    for q in pool:
        g=grade[q['id']]
        assert g['response_hash']==digest(q['response'])
        r=g['reward'] if not q['truncated'] else max(0.,g['reward']-.3)
        groups[q['group']].append((q,r))
    assert all(len(g)==4 for g in groups.values()) and len(groups)==192
    return list(groups.values())

def grouped(model,tok,prefix):
    data=[]
    groups=score_groups(prefix)
    for g in groups:
        values=torch.tensor([r for _,r in g],dtype=torch.float32)
        if values.max()==values.min():continue
        adv=(values-values.mean())/values.std(unbiased=False).clamp(min=.05)
        items=[]
        for (q,r),a in zip(g,adv.tolist(),strict=True):
            completion=q['token_ids']
            assert q['response']==tok.decode(completion,skip_special_tokens=True).strip()
            items.append((ids(tok,q['question']),completion,a,r))
        data.append(items)
    assert data
    print(len(data),'informative groups of',len(groups),flush=True)
    return data

@torch.no_grad()
def freeze_scores(model,tok,groups):
    logs={}
    pairs=[(p,c) for group in groups for p,c,_,_ in group]
    for i,sub in enumerate(microbatches(pairs)):
        for pair,lp in zip(sub,logprobs(model,tok,sub),strict=True):
            logs[id(pair[1])]=lp.detach().clone()
        if i%100==0:print('cached',len(logs),'of',len(pairs),flush=True)
    return logs

def train(stage,initial=None,sft=None):
    torch.manual_seed(843)
    rng=random.Random(843)
    transfer=stage=='abstract'
    is_sft=stage in ('sft','abstract')
    if stage in ('abstract','grpo2') and '--transfer' in sys.argv:
        import shared
        from principles import GENERAL
        shared.GUIDE=GENERAL
    model,tok=load_student('sft' if stage=='sft' else 'grpo',initial if transfer else None if is_sft else sft,True)
    out=Path('runs')/('voice_'+stage)
    out.mkdir(exist_ok=True,parents=True)
    model.eval()
    if is_sft:
        items=supervised(tok,transfer)
        epochs,accum,updates,rate=2,8,1,4.5e-5 if transfer else 7e-5
    else:
        which='1' if stage=='grpo1' else '2'
        items=grouped(model,tok,'voice_policy'+which+'_roll'+which)
        anchor=freeze_scores(model,tok,items)
        if initial==sft: old=anchor
        else:
            from peft import set_peft_model_state_dict
            from safetensors.torch import load_file
            tensors=load_file(str(Path(initial)/'adapter_model.safetensors'))
            assert len(tensors)==72
            result=set_peft_model_state_dict(model,tensors,adapter_name='default')
            assert not result.unexpected_keys
            old=freeze_scores(model,tok,items)
        epochs,accum,updates,rate=1,4,2,3e-6
    params=[p for p in model.parameters() if p.requires_grad]
    assert sum(p.numel() for p in params)==2850816
    opt=torch.optim.AdamW(params,lr=rate,weight_decay=.01)
    scaler=torch.amp.GradScaler('cuda',enabled=not torch.cuda.is_bf16_supported(),init_scale=64.)
    total=epochs*math.ceil(len(items)/accum)
    step=0
    history=[]
    index=out/'resume.pt'
    fingerprint=hashlib.sha256(Path('data/voice_train.jsonl').read_bytes())
    if transfer:
        fingerprint.update(Path('data/voice_abstract_train.jsonl').read_bytes())
        fingerprint.update((Path(initial)/'adapter_model.safetensors').read_bytes())
    if not is_sft:
        for path in [Path(initial)/'adapter_model.safetensors',Path(sft)/'adapter_model.safetensors',
                Path('data/voice_policy'+which+'_roll'+which+'.jsonl'),Path('data/voice_policy'+which+'_roll'+which+'_scores.jsonl')]:
            fingerprint.update(path.read_bytes())
    current=fingerprint.hexdigest()
    completed=0
    if index.exists():
        saved=torch.load(index,weights_only=True,map_location='cpu')
        assert saved['fingerprint']==current
        for p,v in zip(params,saved['params'],strict=True):p.data.copy_(v)
        opt.load_state_dict(saved['opt'])
        scaler.load_state_dict(saved['scaler'])
        history=saved['history']
        completed=history[-1]['step']
        del saved
    start=time.time()-(history[-1]['elapsed'] if history else 0)
    print('training',stage,len(items),'steps',total,'resuming',completed,flush=True)
    for epoch in range(epochs):
        rng.shuffle(items)
        for i in range(0,len(items),accum):
            step+=1
            if step<=completed:continue
            batch=items[i:i+accum]
            if is_sft:pairs=batch
            else:
                actions=[x for group in batch for x in group]
                pairs=[(p,c) for p,c,_,_ in actions]
                advantages={id(c):a for _,c,a,_ in actions}
            for u in range(updates):
                opt.zero_grad(set_to_none=True)
                kl=clipped=value=0.
                for sub in microbatches(pairs):
                    if is_sft:loss=sft_batch(model,tok,sub)
                    else:
                        terms=[]
                        for (_,c),lp in zip(sub,logprobs(model,tok,sub),strict=True):
                            loss_k,k,clip=objective(lp,old[id(c)],anchor[id(c)],advantages[id(c)])
                            terms.append(loss_k)
                            kl+=float(k)
                            clipped+=float(clip)
                        loss=torch.stack(terms).sum()
                    if not loss.isfinite():raise FloatingPointError('nonfinite loss')
                    value+=loss.detach().item()
                    scaler.scale(loss/len(pairs)).backward()
                scaler.unscale_(opt)
                norm=torch.nn.utils.clip_grad_norm_(params,1.)
                lr=rate*min(1,step/min(20,max(1,total*.05)))*(.25+.75*.5*(1+math.cos(math.pi*(step-1)/total)))
                for g in opt.param_groups:g['lr']=lr
                scaler.step(opt)
                scaler.update()
                stats=dict(epoch=epoch+1,step=step,update=u,loss=value/len(pairs),lr=lr,
                    grad_norm=float(norm) if norm.isfinite() else None,elapsed=round(time.time()-start,1))
                if not is_sft:stats.update(kl=kl/len(pairs),clip_fraction=clipped/len(pairs),
                    rollout_reward=sum(x[3] for x in actions)/len(actions))
                history.append(stats)
                if step%5==1:print(json.dumps(stats),flush=True)
            if step%(50 if is_sft else 10)==0:
                torch.save(dict(params=[p.detach().cpu() for p in params],opt=opt.state_dict(),
                    history=history,scaler=scaler.state_dict(),fingerprint=current),index.with_suffix('.part'))
                index.with_suffix('.part').replace(index)
        folder=out/f'epoch-{epoch+1}'
        if step>completed or not (folder/'history.json').exists():checkpoint(model,folder,history)

if __name__=='__main__':train(*(a for a in sys.argv[1:] if a!='--transfer'))
