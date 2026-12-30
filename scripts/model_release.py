from pathlib import Path
import json,hashlib,sys,shutil,struct
from notebook import build
sys.path.insert(0,'code')
from prepare import corpus
from voice import has_frame

stage=sys.argv[1]
assert stage in ('sft','grpo')
base=Path('work/checkpoints')
stats=base/'reports'
run=base/'runs'
slug='art-of-war-gemma-4-e4b-'+stage
repo='karthiksing05/'+slug
out=Path('release')/stage
out.mkdir(exist_ok=True)
revision=Path('work/art-of-war-giles.verified').read_text().strip()
def metric(phase,name='validation'):
    return json.loads((stats/phase/(name+'.json')).read_text())
def choose(stage):
    return max([stage+'1',stage+'2'],key=lambda s:tuple(metric(s)[k] for k in ('rank_hit','raw_hit','raw_is_quotation')))
sft=choose('sft')
chosen=choose(stage)
steps=['base','sft1','sft2']+(['grpo1','grpo2'] if stage=='grpo' else [])
src=corpus()
def records(label,split):
    return list(map(json.loads,(stats/label/(split+'.jsonl')).read_text().splitlines()))
def check(label,split):
    m=metric(label,split)
    vals=records(label,split)
    assert len(vals)==m['n']
    assert all(x['quote']==src[x['ranked']]['answer'] and not has_frame(x['quote']) for x in vals)
    assert all(abs(sum(x['probabilities'])-1)<.002 for x in vals)
    for k in ('rank_hit','raw_hit','nearest_hit','raw_is_quotation'):
        assert round(sum(x[k] for x in vals)/len(vals),4)==m[k]
    return vals

def copy_epoch(n,folder):
    source=run/stage/('epoch-'+str(n))
    folder.mkdir(exist_ok=True,parents=True)
    for f in ['adapter_model.safetensors','adapter_config.json','history.json']:
        shutil.copyfile(source/f,folder/f)
    with (folder/'adapter_model.safetensors').open('rb') as f:
        h=json.loads(f.read(struct.unpack('<Q',f.read(8))[0]))
        h.pop('__metadata__',None)
        assert len(h)==72
        raw=f.read()
        assert len(raw)==2850816*4 and len(raw)==max(e['data_offsets'][1] for e in h.values())
    import numpy as np
    assert np.isfinite(np.frombuffer(raw,dtype='<f4')).all()
    cfg=json.loads((folder/'adapter_config.json').read_text())
    assert cfg['peft_type']=='LORA' and cfg['base_model_name_or_path']=='google/gemma-4-E4B-it'
    history=json.loads((folder/'history.json').read_text())
    assert history[-1]['epoch']==n
    return history
for n in [1,2]:
    copy_epoch(n,out/'checkpoints'/('epoch-'+str(n)))
history=copy_epoch(int(chosen[-1]),out)
build(repo,out/'demo.ipynb',revision)
for f in ['ATTRIBUTION.md','OASST-LICENSE.txt']:shutil.copyfile(Path('release/dataset',f),out/f)
shutil.copyfile('requirements.txt',out/'requirements.txt')
(out/'metrics').mkdir(exist_ok=True)
title='Supervised fine-tuning' if stage=='sft' else 'Group relative policy optimization'
desc=('Two epochs of supervised fine-tuning used 2,239 distinct questions. Each completion was an exact excerpt. We trained with a plain question, a short instruction and a list of eight options.' if stage=='sft' else
      f'Two epochs of GRPO started from supervised epoch {sft[-1]}. The 31B judge scored eight candidate verses for each of 384 separate training questions. The training run used the 380 groups with varying rewards. The policy sampled 16 complete verses with replacement and used two clipped updates with a KL penalty of 0.04 against the frozen supervised model. GRPO directly optimizes the constrained selection distribution.')
lines=[]
for phase in steps:
    vals=check(phase,'validation')
    def n(k):return sum(x[k] for x in vals)
    lines.append(f"| {phase} | {n('raw_is_quotation')} | {n('raw_hit')} | {n('nearest_hit')} | {n('rank_hit')} | {n('raw_framed')} |")
    shutil.copyfile(stats/phase/'validation.json',out/'metrics'/(phase+'-validation.json'))
summary='\n'.join(lines)
guide=f"""---
base_model: google/gemma-4-E4B-it
library_name: peft
language:
- en
datasets:
- karthiksing05/art-of-war-giles
tags:
- lora
- gemma4
- sun-tzu
- {stage}
---
# The Art of War · {title}

A LoRA adapter for [Gemma 4 E4B IT](https://huggingface.co/google/gemma-4-E4B-it) that answers everyday choices with passages from Lionel Giles's 1910 English translation. This repository contains the validation-selected **{stage.upper()} epoch {chosen[-1]}** adapter and both epoch snapshots. Load the adapter on the base directly. It contains the complete update for its stage.

[Interactive Colab notebook](demo.ipynb) · [Training data and code](https://huggingface.co/datasets/karthiksing05/art-of-war-giles) · [Question credits](ATTRIBUTION.md)

## Try a question

Use a Colab GPU. Install the packages in `requirements.txt` and run the following in a fresh Python session. The first call downloads the public 4-bit training dependencies and base weights.

```python
from huggingface_hub import snapshot_download
import os, sys
from pathlib import Path
root = Path(snapshot_download("karthiksing05/art-of-war-giles", repo_type="dataset",
    revision="{revision}", allow_patterns=["suite/code/*.py", "suite/data/verses.json",
    "suite/data/train.jsonl", "suite/data/themes.txt"])) / "suite"
os.chdir(root)
sys.path.insert(0, str(root / "code"))
from demo import VerseAdvisor
advisor = VerseAdvisor("{repo}")
print(advisor("Someone insulted me in front of my friends. Should I reply right away?"))
```

The interface emits only a verified excerpt. The passage constraint is part of the application. Calling an unconstrained generation API can produce a fabricated quote, an irrelevant passage or commentary. Use this as literature for reflection. The military imagery can be harsh and is inappropriate for emergencies or professional advice.

## Training

{desc}

The student has 2,850,816 trainable parameters on the final 18 text layers. Training uses rank 16, alpha 32, query and output projections, and a 4-bit NF4 base. The generator was Gemma 4 26B A4B IT and the grader was Gemma 4 31B IT. All three are members of the same family. The [base model](https://huggingface.co/google/gemma-4-E4B-it) is released under Apache 2.0. See the dataset's separate attribution and license information for community questions.

## Validation

Counts out of 687. The selection criterion is reference hits among the eight search results after reranking. Ties use unaided reference hits and then unaided exact excerpt counts. Search found the reference somewhere in 383 lists. These labels can miss alternative good answers.

| Phase | Unaided exact verse | Unaided reference hit | Search alone | Reranked reference hit | Framing flags |
|---|---:|---:|---:|---:|---:|
{summary}

The historical passages used in serving contain no added attribution or citation. Every constrained answer was verified in full against the corpus. The search descriptions were written after seeing the benchmark, so the retrieval-assisted challenge is a diagnostic. Unseen-section performance is limited by retrieval. Consult the full experiment for the original search baseline and split design.
"""
if (stats/chosen/'challenge.json').exists():
    guide+='\n## Held-out results\n\n| Set | Questions | Unaided exact | Unaided reference hit | Search alone | Reranked reference hit |\n|---|---:|---:|---:|---:|---:|\n'
    for split in ['test','unseen','challenge']:
        vals=check(chosen,split)
        guide+=f"| {split} | {len(vals)} | {n('raw_is_quotation')} | {n('raw_hit')} | {n('nearest_hit')} | {n('rank_hit')} |\n"
        shutil.copyfile(stats/chosen/(split+'.json'),out/'metrics'/(chosen+'-'+split+'.json'))
    lines=records(chosen,'challenge')
    guide+='\n## Samples from the broad challenge\n\nThe following questions were selected by position, including possible misses.\n'
    for i in [5,20,31,45]:
        q=lines[i]
        guide+='\n**'+q['question']+'**\n\n> '+q['quote']+'\n'
(out/'README.md').write_text(guide)
print(chosen,len(history),summary)
print(repo)
