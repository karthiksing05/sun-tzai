"""Gemma 4 LoRA SFT and one-step GRPO on a finite quotation action space."""
import argparse, json, random, time, math, hashlib
from torch.utils.checkpoint import checkpoint as recompute
from pathlib import Path
import torch, torch.nn.functional as F
from prepare import corpus,rows,save
from policy import STUDENT, REVISION, prompt, actions, branches, sft_examples, group_rewards

def load_student(stage,adapter=None,quant=False):
    from transformers import Gemma4ForConditionalGeneration, AutoTokenizer, BitsAndBytesConfig
    from peft import LoraConfig,get_peft_model,PeftModel
    tok=AutoTokenizer.from_pretrained(STUDENT,revision=REVISION)
    dtype=torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    opts={}
    if quant:
        opts['quantization_config']=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type='nf4',
            bnb_4bit_compute_dtype=dtype,bnb_4bit_use_double_quant=True)
    base=Gemma4ForConditionalGeneration.from_pretrained(STUDENT,revision=REVISION,
        dtype=dtype,device_map={'':0},**opts)
    if adapter:
        m=PeftModel.from_pretrained(base,adapter,is_trainable=stage!='eval')
    elif stage=='sft':
        config=LoraConfig(r=16,lora_alpha=32,lora_dropout=0.,bias='none',task_type='CAUSAL_LM',
             target_modules=r'.*language_model\.layers\.(2[4-9]|3[0-9]|4[01])\.self_attn\.(q_proj|o_proj)')
        m=get_peft_model(base,config)
    else: m=base
    if stage!='eval':
        m.print_trainable_parameters()
        assert any(p.requires_grad for p in m.parameters())
        for par in m.parameters():
            if par.requires_grad: par.data=par.data.float()
    m.eval()
    return m,tok

def logits(m,ids,keep):
    x=torch.tensor([ids],device='cuda',dtype=torch.long)
    return m(input_ids=x,use_cache=False,logits_to_keep=keep).logits[0].float()

def policy(m,ids,paths):
    # Exact log probability of each complete verse under a prefix-constrained decoder.
    # With only one valid next token its log probability is zero, so skip that forward.
    totals=[0.]*len(paths)
    nodes=list(branches(paths))
    for prefix,tokens,groups in nodes:
        def distribution(prefix=prefix,tokens=tokens):
            return logits(m,ids+prefix,1)[0,tokens].log_softmax(0)
        # With several shared prefixes, retain at most one forward's activations at once.
        lp=(recompute(distribution,use_reentrant=False,preserve_rng_state=False)
            if len(nodes)>1 and torch.is_grad_enabled() else distribution())
        for j,leaves in enumerate(groups):
            for leaf in leaves: totals[leaf]=totals[leaf]+lp[j]
    return torch.stack(totals)

def grpo_loss(logp,old,ref,sampled,reward,beta=.04):
    # Each sampled outcome is the complete token sequence of a source passage.
    returns=reward[sampled]
    advantage=(returns-returns.mean())/(returns.std(unbiased=False)+1e-5)
    ratio=(logp[sampled]-old[sampled]).exp()
    obj=torch.minimum(ratio*advantage,ratio.clamp(.8,1.2)*advantage).mean()
    kl=(logp.exp()*(logp-ref)).sum()
    return -obj+beta*kl,kl.detach()

def checkpoint(m,path,history):
    path.mkdir(parents=True,exist_ok=True)
    m.save_pretrained(path,safe_serialization=True)
    (path/'history.json').write_text(json.dumps(history,indent=2)+'\n')
    print('saved',path,flush=True)

def sft_batch(model,tok,batch):
    # Align all target ends. Equal weight per example, regardless of completion length.
    device=next(model.parameters()).device
    inputs=[ids+target[:-1] for ids,target in batch]
    width=max(map(len,inputs))
    keep=max(len(t) for _,t in batch)
    x=torch.tensor([[tok.pad_token_id]*(width-len(t))+t for t in inputs],device=device)
    mask=torch.tensor([[0]*(width-len(t))+[1]*len(t) for t in inputs],device=device)
    y=torch.tensor([[-100]*(keep-len(t))+t for _,t in batch],device=device)
    scores=model(input_ids=x,attention_mask=mask,use_cache=False,logits_to_keep=keep).logits.float()
    loss=F.cross_entropy(scores.flatten(0,1),y.flatten(),reduction='none').view_as(y)
    return (loss.sum(1)/(y!=-100).sum(1)).sum()

def microbatches(batch):
    ordered=sorted(batch,key=lambda pair:sum(map(len,pair)))
    chunk=[]
    for pair in ordered:
        # Bound sequence activations and projected vocabulary logits on a T4.
        if chunk and ((len(chunk)+1)*sum(map(len,pair))>750 or
                      (len(chunk)+1)*max(len(x[1]) for x in chunk+[pair])>160):
            yield chunk
            chunk=[]
        chunk.append(pair)
    if chunk:yield chunk

def train(args):
    if args.stage=='grpo' and not args.adapter: raise ValueError('supply --adapter with SFT path')
    torch.manual_seed(args.seed)
    rng=random.Random(args.seed)
    model,tok=load_student(args.stage,args.adapter,args.quant)
    src=corpus()
    params=[p for p in model.parameters() if p.requires_grad]
    scaler=torch.amp.GradScaler('cuda',enabled=not torch.cuda.is_bf16_supported(),init_scale=64.)
    optim=torch.optim.AdamW(params,lr=args.lr,weight_decay=.01)
    rl=rows('rl')
    if args.stage=='sft':
        excluded={q['id'] for q in rl}
        items=sft_examples(tok,[q for q in rows('rank_train') if q['id'] not in excluded],src)
    else:
        scores=group_rewards(rl,rows('rewards'))
        items=[(prompt(tok,q,src),actions(tok,q,src),r) for q,r in zip(rl,scores) if len(set(r))>1]
        # The exact frozen reference is cheap to cache for this finite policy.
        with torch.no_grad():
            items=[(ids,paths,torch.tensor(rew,device='cuda'),policy(model,ids,paths).detach())
                   for ids,paths,rew in items]
    if not items: raise ValueError('No usable training examples')
    history=[]
    resume=Path(args.out)/'resume.pt'
    tracked=['verses.json','rl.jsonl','rank_train.jsonl']
    if args.stage=='grpo': tracked.append('rewards.jsonl')
    fingerprint=hashlib.sha256(json.dumps(vars(args),sort_keys=True).encode())
    for f in tracked: fingerprint.update((Path('data')/f).read_bytes())
    if args.adapter:
        fingerprint.update((Path(args.adapter)/'adapter_model.safetensors').read_bytes())
    signature=fingerprint.hexdigest()
    resume_step=0
    if resume.is_file():
        saved=torch.load(resume,weights_only=True,map_location='cpu')
        if saved['signature']!=signature: raise ValueError('Training configuration or inputs changed')
        for param,v in zip(params,saved['params'],strict=True): param.data.copy_(v)
        optim.load_state_dict(saved['optimizer'])
        scaler.load_state_dict(saved['scaler'])
        torch.cuda.set_rng_state(saved['rng'])
        history=saved['history']
        resume_step=history[-1]['step']
        del saved
        print('Resuming after step',resume_step,flush=True)
    start=time.time()-(history[-1]['elapsed'] if history else 0)
    total=args.epochs*math.ceil(len(items)/args.accum)
    step=0
    # Keep dropout off so the rollout policy and the differentiable pass agree.
    model.eval()
    for epoch in range(args.epochs):
        rng.shuffle(items)
        for offset in range(0,len(items),args.accum):
            if step<resume_step:
                step+=1
                continue
            batch=items[offset:offset+args.accum]
            groups=[]
            if args.stage=='grpo':
                with torch.no_grad():
                    for ids,paths,reward,ref in batch:
                        old=policy(model,ids,paths).detach()
                        draws=torch.multinomial(old.exp(),args.group,replacement=True)
                        groups.append((ids,paths,old,ref,draws,reward))
            for update in range(1 if args.stage=='sft' else 2):
                optim.zero_grad(set_to_none=True)
                loss_sum=0.
                kl_sum=0.
                for item in groups or microbatches(batch):
                    if args.stage=='sft':
                        loss=sft_batch(model,tok,item)
                    else:
                        ids,paths,old,ref,draws,reward=item
                        loss,kl=grpo_loss(policy(model,ids,paths),old,ref,draws,reward,args.beta)
                        kl_sum+=kl.item()
                    if not loss.isfinite(): raise FloatingPointError('nonfinite loss')
                    loss_sum+=loss.detach().item()
                    scaler.scale(loss/len(batch)).backward()
                scaler.unscale_(optim)
                norm=torch.nn.utils.clip_grad_norm_(params,1.0)
                lr=args.lr*min(1,(step+1)/min(20,max(1,total*.05)))*(.25+.75*.5*(1+math.cos(math.pi*step/total)))
                for group in optim.param_groups: group['lr']=lr
                scaler.step(optim)
                scaler.update()
                h=dict(epoch=epoch+1,step=step+1,update=update,lr=lr,loss=loss_sum/len(batch),
                       grad_norm=norm.item() if torch.isfinite(norm) else None,elapsed=round(time.time()-start,1))
                if groups:
                    h.update(kl=kl_sum/len(batch),reward=sum(r[d].mean().item() for _,_,_,_,d,r in groups)/len(groups),
                             informative=sum(int(r[d].min()!=r[d].max()) for _,_,_,_,d,r in groups))
                history.append(h)
                if step%5==0: print(json.dumps(h),flush=True)
            step+=1
            if step%50==0:
                checkpoint(model,Path(args.out)/'latest',history)
                torch.save(dict(signature=signature,params=[p.detach().cpu() for p in params],
                                optimizer=optim.state_dict(),scaler=scaler.state_dict(),history=history,
                                rng=torch.cuda.get_rng_state()),resume.with_suffix('.part'))
                resume.with_suffix('.part').replace(resume)
            if args.max_steps and step>=args.max_steps: break
        if step>resume_step or not (Path(args.out)/f'epoch-{epoch+1}'/'history.json').exists():
            checkpoint(model,Path(args.out)/f'epoch-{epoch+1}',history)
        if args.max_steps and step>=args.max_steps: break
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('stage',choices=['sft','grpo'])
    parser.add_argument('--adapter')
    parser.add_argument('--quant',action='store_true')
    parser.add_argument('--epochs',type=int,default=2)
    parser.add_argument('--max-steps',type=int)
    parser.add_argument('--lr',type=float)
    parser.add_argument('--accum',type=int,default=8)
    parser.add_argument('--group',type=int,default=16)
    parser.add_argument('--beta',type=float,default=.04)
    parser.add_argument('--seed',type=int,default=873)
    parser.add_argument('--out')
    a=parser.parse_args()
    a.lr=a.lr or (1e-4 if a.stage=='sft' else 5e-6)
    a.out=a.out or 'runs/'+a.stage
    train(a)
