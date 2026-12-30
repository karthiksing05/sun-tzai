"""Export the best transfer-stage adapter and the complete sequence of checkpoints."""
import sys,json,shutil,hashlib,struct,collections
from pathlib import Path
import numpy as np
from voice_notebook import build
repo='karthiksing05/the-art-of-when'
revision=Path('work/art-of-war-persona.verified').read_text().strip()
assert len(revision)==40
src=Path('work/checkpoints')
run=src/'runs'
results=src/'reports/voice'
out=Path('release/persona-grpo')
out.mkdir(parents=True,exist_ok=True)
paths=dict(grpo1=run/'voice_grpo1/epoch-1',abstract1=run/'voice_abstract/epoch-1',abstract2=run/'voice_abstract/epoch-2',grpo2=run/'voice_grpo2/epoch-1')
sel=json.loads((run/'voice-selection.json').read_text())
delivery=json.loads((run/'voice-delivery.json').read_text())
best=delivery['selected']
source=delivery['source']
assert delivery['alpha'] in (8,16,24,32)
paths[sel['sft']]=run/'voice_sft'/('epoch-'+sel['sft'][-1])
labels=[sel['sft'],sel['abstract'],'grpo2']
if best not in labels:labels.append(best)
assert delivery['rank'][best]==max(v for k,v in delivery['rank'].items() if k!='control')
hashes=json.loads(Path('work/trained-sha.json').read_text())
assert len(set(hashes.values()))==5
for file in ['adapter_config.json','history.json']:shutil.copyfile(paths[source]/file,out/file)
cfg=json.loads((out/'adapter_config.json').read_text())
assert cfg['lora_alpha']==32
cfg['lora_alpha']=delivery['alpha']
(out/'adapter_config.json').write_text(json.dumps(cfg,indent=2)+'\n')
(out/'SHA256SUMS').write_text(''.join(f'{v}  checkpoints/{k}/adapter_model.safetensors\n' for k,v in hashes.items())+hashes[source]+'  adapter_model.safetensors\n')
build(repo,out/'demo.ipynb',revision,True,delivery['calibrated'])
for f in ['ATTRIBUTION.md','OASST-LICENSE.txt']:shutil.copyfile(Path('release/persona-data',f),out/f)
shutil.copyfile('requirements.txt',out/'requirements.txt')
(out/'metrics').mkdir(exist_ok=True)
shutil.copyfile(run/'voice-selection.json',out/'metrics/selection.json')
shutil.copyfile(run/'voice-delivery.json',out/'metrics/delivery.json')
def read(label,split):
    file=f'{label}-{split}.json'
    m=json.loads((results/file).read_text())
    shutil.copyfile(results/file,out/'metrics'/file)
    data=[json.loads(x) for x in open(results/f'{label}-{split}.jsonl')]
    for c in ('guided','plain'):
        g=m[c]
        group=[x for x in data if x['condition']==c]
        assert g['n']==len(group)
        assert sum(x['framed'] for x in group)==g['framed']
        assert sum(x['truncated'] for x in group)==g['truncated']
        for k in ['voice','relevance','judgment','transfer','distinction']:
            assert abs(sum(x[k] for x in group)/len(group)-g[k])<.0001
    return m
for k in delivery['candidates']:read(k,'bridge')
for k in sel['paired_validation']:
    assert read(k,'bridge')['selection']==sel['paired_validation'][k]
def table(split):
    if split=='test':
        lines=['| Stage | Prompt | N | Relevant | Sound | Voice | Direct | Original | Transfer | Distinction | Strong |','|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    else:
        lines=['| Stage | Prompt | Pairs | Both transfer | Both distinguish | Identical A/C | Unique openings |','|---|---|---:|---:|---:|---:|---:|']
    for lab in labels:
        m=read(lab,split)
        for condition in ['guided','plain']:
            g=m[condition]
            if split=='test':
                lines.append(f"| {lab} | {condition} | {g['n']} | {g['relevance']:.2f} | {g['judgment']:.2f} | {g['voice']:.2f} | {g['directness']:.2f} | {g['originality']:.2f} | {g['transfer']:.2f} | {g['distinction']:.2f} | {g['strong']} |")
            else:
                lines.append(f"| {lab} | {condition} | {g['families']} | {g['both_transfer']} | {g['both_distinguish']} | {g['unchanged_foil']} | {g['opening_diversity']:.0%} |")
    return '\n'.join(lines)
mix=[json.loads(x) for x in open(src/'data/voice_abstract_train.jsonl')]
counts=collections.Counter(r['origin'] for r in mix)
families=counts['original']//3
report=Path('reports/voice-final-review.md')
if report.exists():shutil.copyfile(report,out/'REVIEW.md')
showcase=Path('reports/voice-showcase.md')
examples=showcase.read_text() if showcase.exists() else ''
why=f"The first comparison between the selected transfer epoch and the second GRPO round favored **{sel['selected']}**. The additional validation selected weights from **{source}**, with LoRA alpha {delivery['alpha']} at rank 16 and the {'two- or three-sentence' if delivery['calibrated'] else 'original transfer'} instruction."
links='[Qualitative review](REVIEW.md) · ' if report.exists() else ''
usage=''.join(json.loads((out/'demo.ipynb').read_text())['cells'][2]['source'])
test=table('test')
paired=table('contrast')
g=read(best,'test')['guided']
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
- grpo
- creative-writing
---
# The Art of When · The Art of War

Ask a detailed question about an everyday choice. The model aims to give a brief principle that also works in another walk of life. It composes new lines in a voice inspired by Lionel Giles's English translation of *The Art of War*. Treat outputs as contemporary imitations. Never attribute them to the historical author.

[GitHub](https://github.com/karthiksing05/the-art-of-when) · **[Ask the live model](https://huggingface.co/spaces/karthiksing05/the-art-of-when)** · [GPU notebook](demo.ipynb) · {links}[Training data and scripts](https://huggingface.co/datasets/karthiksing05/art-of-war-persona) · [Credits](ATTRIBUTION.md)

{examples}

## Run the selected adapter

The public Space uses Q4_K_M on CPU, so wording may vary from NF4 evaluation. Use the notebook in Colab, or install `requirements.txt` alongside CUDA PyTorch. The code loads a pinned student and inference scripts, with just the selected LoRA adapter. There is no reference text, passage retrieval or judge at inference. The wrapper adds a short instruction and resamples up to three times if the response is malformed. It returns the answer alone.

```python
{usage}
print(ask("My friend and I are both waiting for the other to apologize. Should I go first?"))
```

## Checkpoint and training

**The root contains {best}.** {why} The complete delta is relative to [Gemma 4 E4B IT](https://huggingface.co/google/gemma-4-E4B-it). Load only one adapter. The [checkpoints](checkpoints) directory contains the initial SFT winner, GRPO round one, both subsequent supervised epochs and GRPO round two. [Stage validation](metrics/selection.json) and [delivery calibration](metrics/delivery.json) document both decisions. No held-out scores enter either choice.

The student has about 4.5B effective parameters and 7.94B total. Colab T4 training used NF4 and rank-16 LoRA on query and output projections of the last 18 text layers, with 2,850,816 trainable parameters. Gemma 4 26B A4B IT wrote examples. Gemma 4 31B IT graded them. Brief planning annotations stay private and outside the loss.

1. [Initial SFT](https://huggingface.co/karthiksing05/art-of-war-gemma-4-e4b-persona-sft) used 1,703 original responses and 232 verified Giles excerpts. Its selected epoch was {sel['sft']}.
2. GRPO round one sampled four replies to each of 192 questions. The critic scored the actual responses for relevance, judgment, voice, directness and originality.
3. Transfer training used {families} families, each with one maxim for two different situations and a contrasting maxim for a changed fact. After a coding assistant screened the drafts and revised 225 of 320 maxims, the {counts['original']:,} original-answer rows were mixed with {counts['giles']} verified examples. The selected epoch was {sel['abstract']}.
4. GRPO round two sampled four replies to each of 192 further questions, adding two criteria for transfer and sensitivity to context. Both rounds used per-token clipped likelihood ratios, a KL coefficient of 0.035 against the policy at the start of that round and two updates per four informative groups.

The later validation panel covers eight families. Stage selection weights guided utility 65% and plain utility 35%, with penalties for repetitive openings. The additional selection reserves 20% of the aggregate for the two guided paired success rates. Seven extra configurations tested the base as a control, SFT at half and full strength and GRPO at four strengths under a two- or three-sentence instruction. The extra comparison was planned after inspecting initial validation. Its small size makes it prone to overfitting. The original SFT validation uses a different rubric. See [the protocol](https://huggingface.co/datasets/karthiksing05/art-of-war-persona/blob/main/suite/README.md).

## Held-out choices

{test}

Each quality score is a judge mean from 0 to 4. Strong counts require 3 or higher on every criterion except originality, with no detected framing or truncation. The first three stages share a short guided instruction. An additional row, if present, uses the calibrated instruction and scale. This compares delivered configurations and cannot isolate the effects of training alone. Plain omits the instruction on a subset of the same questions. These are unconstrained first attempts. The selected model's {g['n']} guided replies included {g['framed']} frame flags, {g['truncated']} truncations, {g['long_copy']} nine-word source matches and {g['training_overlap']} eight-word matches to original training answers.

## Held-out changes of context

{paired}

For each of 24 families, A and B pose the same strategic choice in different situations. C changes a pivotal fact in A. Each question is answered in isolation. The two counts require at least 3 for transfer on both A and B, or for distinction on both A and C. The judge rates individual replies with the related prompts in view. It does not directly compare two answers. The final column counts distinct three-word beginnings as a fraction of replies.

These are small diagnostic panels. The grader belongs to the same family as the student and also supplied rewards. It can overrate stylish language and miss wrong advice. A repeated metaphor can make two incompatible choices sound equally wise. Use only for low-stakes reflection.
"""
(out/'README.md').write_text(card)
print(repo,best,hashes[source],revision)
