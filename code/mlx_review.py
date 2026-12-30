"""Smoke-test a Colab PEFT checkpoint on the separately quantized MLX base."""
import json,sys,time
from pathlib import Path
import mlx.core as mx
import mlx.nn as nn
from mlx_lm import load,generate
from huggingface_hub import snapshot_download
from local_baseline import MODEL,REV
from policy import prompt,branches,actions
from prepare import rows,corpus
from voice import has_frame

class WithLoRA(nn.Module):
    def __init__(self,layer,a,b,scale):
        super().__init__()
        self.original=layer
        self.a=a.T
        self.b=b.T
        self.scale=scale
    def __call__(self,x):
        y=self.original(x)
        return y+((x.astype(mx.float32)@self.a@self.b)*self.scale).astype(y.dtype)

def attach(model,path):
    config=json.loads((path/'adapter_config.json').read_text())
    scale=config['lora_alpha']/config['r']
    assert not config['use_rslora']
    weights=mx.load(str(path/'adapter_model.safetensors'))
    for i in range(24,42):
        attn=model.layers[i].self_attn
        for proj in ['q_proj','o_proj']:
            key=f'base_model.model.model.language_model.layers.{i}.self_attn.{proj}.'
            a,b=[weights.pop(key+name+'.weight') for name in ['lora_A','lora_B']]
            setattr(attn,proj,WithLoRA(getattr(attn,proj),a,b,scale))
    assert not weights

def choose(model,tok,q,src):
    ids=prompt(tok,q,src)
    paths=actions(tok,q,src)
    score=[0.]*len(paths)
    for prefix,tokens,groups in branches(paths):
        logits=model(mx.array([ids+prefix]))[0,-1,tokens].astype(mx.float32)
        lp=(logits-mx.logsumexp(logits)).tolist()
        for j,leaves in enumerate(groups):
            for leaf in leaves: score[leaf]+=lp[j]
    return q['candidates'][score.index(max(score))]

if __name__=='__main__':
    label=sys.argv[1]
    mx.set_cache_limit(320*1024*1024)
    model,tok=load(snapshot_download(MODEL,revision=REV,allow_patterns=['*.safetensors','*.json','*.model','*.jinja']))
    if len(sys.argv)>2: attach(model,Path(sys.argv[2]))
    model.eval()
    src=corpus()
    by_answer={r['answer']:s for s,r in src.items()}
    with Path('reports',f'field-{label}.jsonl').open('w') as f:
        for q in rows('field'):
            s=choose(model,tok,q,src)
            d=dict(q,ranked=s,quote=src[s]['answer'])
            for mode in ['bare','direct']:
                raw=generate(model,tok,prompt=prompt(tok,q,bare=mode=='bare'),max_tokens=192,verbose=False).strip()
                d.update({mode:raw,mode+'_section':by_answer.get(raw),mode+'_framed':has_frame(raw)})
            print(json.dumps(d,ensure_ascii=False),file=f,flush=True)
            print(d['id'],d['bare_section'],d['direct_section'],d['ranked'],flush=True)
