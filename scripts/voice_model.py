import sys,json,shutil,hashlib,struct,collections
from pathlib import Path
from voice_notebook import build
import numpy as np
stage=sys.argv[1]
assert stage == 'sft', 'Use final_model.py for the multi-stage release'
modelroot='art-of-war-gemma-4-e4b-persona-'
repo='karthiksing05/'+modelroot+stage
revision='55ac0a9c777cef4c1f16795afda480f6fd5e99de'
src=Path('work/checkpoints')
run=src/'runs'
results=src/'reports/voice'
out=Path('release')/('persona-'+stage)
out.mkdir(parents=True,exist_ok=True)
def score(label,part='validation'):
    return json.loads((results/f'{label}-{part}.json').read_text())
def winner(k):return max([k+'1',k+'2'],key=lambda label:score(label)['selection'])
def path(k,n):
    if k=='sft': return run/'voice_sft'/('epoch-'+str(n))
    return run/('voice_grpo'+str(n))/'epoch-1'
sft=winner('sft')
selected=winner(stage)
def export(p,dest):
    dest.mkdir(parents=True,exist_ok=True)
    config=json.loads((p/'adapter_config.json').read_text())
    assert config['base_model_name_or_path']=='google/gemma-4-E4B-it'
    with (p/'adapter_model.safetensors').open('rb') as f:
        h=json.loads(f.read(struct.unpack('<Q',f.read(8))[0]))
        h.pop('__metadata__',None)
        b=f.read()
        assert len(h)==72 and len(b)==2850816*4 and np.isfinite(np.frombuffer(b,dtype='<f4')).all()
    for f in ['adapter_config.json','adapter_model.safetensors','history.json']:
        shutil.copyfile(p/f,dest/f)
    return hashlib.sha256(b).hexdigest()
hashes=[]
for n in (1,2): hashes.append(export(path(stage,n),out/'checkpoints'/('stage-'+str(n))))
assert hashes[0]!=hashes[1]
assert export(path(stage,int(selected[-1])),out)==hashes[int(selected[-1])-1]
build(repo,out/'demo.ipynb',revision)
for f in ['ATTRIBUTION.md','OASST-LICENSE.txt']:shutil.copyfile(Path('release/persona-data',f),out/f)
shutil.copyfile('requirements.txt',out/'requirements.txt')
(out/'metrics').mkdir(exist_ok=True)
def metrics_table(labels,split):
    lines=['| Stage | Prompt | N | Relevant | Sound | Voice | Direct | Original | Strong | Frame flags | Source overlap |','|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for lab in labels:
        m=score(lab,split)
        file=f'{lab}-{split}.json'
        shutil.copyfile(results/file,out/'metrics'/file)
        r=[json.loads(x) for x in open(results/f'{lab}-{split}.jsonl')]
        for condition in ['guided','plain']:
            g=m[condition]
            group=[x for x in r if x['condition']==condition]
            assert g['n']==len(group)
            assert sum(x['framed'] for x in group)==g['framed']
            lines.append(f"| {lab} | {condition} | {g['n']} | {g['relevance']:.2f} | {g['judgment']:.2f} | {g['voice']:.2f} | {g['directness']:.2f} | {g['originality']:.2f} | {g['strong']} | {g['framed']} | {g['long_copy']} |")
    return '\n'.join(lines)
phases=['base','sft1','sft2']+(['grpo1','grpo2'] if stage=='grpo' else [])
val=metrics_table(phases,'validation')
title='Supervised adapter' if stage=='sft' else 'Generative GRPO adapter'
training=('The supervised run used 1,703 new answers and 232 verified Giles excerpts. Each appears with a plain question. A further 878 examples teach original writing with a short system instruction. The 704 training updates span two epochs, a peak learning rate of 0.00007 and batches of eight.' if stage=='sft' else f'The run started from [supervised epoch {sft[-1]}](https://huggingface.co/karthiksing05/{modelroot}sft). The root contains the entire LoRA update relative to the base. Load it without stacking another adapter. Each of two rounds sampled four free-form responses for each of 192 distinct questions. The judge scored complete generated replies on five criteria. The student optimized the actual sampled tokens with clipped ratios, two updates per batch and KL coefficient 0.035 against the frozen SFT policy. Round two sampled from round one. No passage list, fixed answer key or constrained vocabulary was used.')
card=f"""---
base_model: google/gemma-4-E4B-it
library_name: peft
language:
- en
datasets:
- karthiksing05/art-of-war-persona
tags:
- gemma4
- lora
- {stage}
- creative-writing
---
# The Art of When · {title}

This adapter writes advice for everyday choices in a voice inspired by Lionel Giles's English translation of *The Art of War*. It generates its own words. Treat each result as new writing unless verified against the book. It can invent aphorisms, repeat training language or give misguided counsel.

**[Try it in a GPU notebook](demo.ipynb)** · [Dataset and code](https://huggingface.co/datasets/karthiksing05/art-of-war-persona) · [Credits](ATTRIBUTION.md)

## Use

Run `demo.ipynb` on a Colab GPU or install `requirements.txt` in an environment with CUDA PyTorch. Inference loads no corpus, search index, reference answers or editor tags. The wrapper adds a short instruction, generates directly and resamples a malformed reply up to three times. No classifier or judge is needed to run it.

```python
from huggingface_hub import snapshot_download
from pathlib import Path
import os, sys
root = Path(snapshot_download("karthiksing05/art-of-war-persona", repo_type="dataset",
    revision="{revision}", allow_patterns=["suite/code/*.py", "suite/persona/*.py"])) / "suite"
os.chdir(root)
sys.path.insert(0, str(root / "persona"))
from infer import Advisor
ask = Advisor("{repo}")
print(ask("What should I do when I'm afraid to start again?"))
```

## Training and checkpoint selection

The base is [Gemma 4 E4B IT](https://huggingface.co/google/gemma-4-E4B-it), with about 4.5B effective parameters and 7.94B total in the loaded model. Rank-16 LoRA targets query and output projections in the final 18 text layers. The adapter has 2,850,816 trainable parameters. Colab used a T4 and 4-bit NF4. Gemma 4 26B A4B IT wrote the original examples. Gemma 4 31B IT graded them. Neither the planning tags nor attributions enter the completion loss.

{training}

The selected checkpoint is **{selected}**. Both checkpoints are in `checkpoints/`. Validation weights guided replies 75% and plain ones 25%, with a penalty for excessive repetition of three-word openings. The [scoring implementation](https://huggingface.co/datasets/karthiksing05/art-of-war-persona/tree/main/suite/persona) defines response utility and selection.

## Validation

{val}

Five quality columns are judge means from 0 to 4. Strong counts require at least 3 in relevance, judgment, voice and directness with no detected frame or truncation. Source overlap counts replies sharing a run of at least nine normalized words with Giles. The frame detector is heuristic. Guided means a short system instruction plus the question. Plain means the question alone. These are first-pass results, before any retries. Plain questions are a subset. Scores measure a single judge's preferences, with shared model-family and reward biases.

This is literary advice for low-stakes reflection. It can overuse metaphors, be excessively stern or miss the social context. Avoid using it for emergencies or professional advice.
"""
if (results/f'{selected}-test.json').exists():
    labels=['base',sft]+([selected] if stage=='grpo' else [])
    card+='\n## Held-out questions\n\n'+metrics_table(labels,'test')+'\n'
    card+='\nThe held-out set contains 104 questions including 52 new dilemmas, 12 review prompts and 40 dataset examples. The plain condition uses the 64 prompts outside the original dataset.\n'
    if Path('reports/voice-showcase-'+stage+'.md').exists():
        card+='\n'+Path('reports/voice-showcase-'+stage+'.md').read_text()
(out/'README.md').write_text(card)
print(repo,selected,hashes[int(selected[-1])-1][:12])
