"""Publishable research set. Omit all teacher planning metadata and raw teacher calls."""
from pathlib import Path
import json,sys,shutil,statistics,collections
sys.path[:0]=['persona','code']
from shared import *
from curate import split
src=Path('work/checkpoints')
out=Path('release/persona-data')
for folder in ['advice','prompts','metadata','suite/code','suite/persona','suite/data','suite/reports','scores']:
    (out/folder).mkdir(exist_ok=True,parents=True)
def write(path,r):
    (out/path).write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in r))
def copy(name,dest):
    (out/dest).parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(name,out/dest)
inputs=['voice_originals','voice_rejected','voice_train','voice_test','voice_validation','voice_rl','voice_teacher_scores','voice_controls','voice_control_scores']
for name in inputs:
    f='data/'+name+'.jsonl'
    shutil.copyfile(src/f,f)
    copy(f,'suite/'+f)
expected=rows('voice_train')
split()
assert rows('voice_train')==expected
index=corpus()
sel={q['id'] for q in expected}
scores={q['id']:q for q in rows('voice_teacher_scores')}
source={q['id']:q for q in rows('community')}
mixed=[]
records=[]
for q in expected:
    r=q['response']
    k=q['id']
    user=q['question']
    assert not framed(r)
    if q['origin']=='giles':
        assert r==index[q['section']]['answer']
    else:
        assert not facts(r)['normalized_source']
    mixed.append(dict(id=k,question=user,answer=r,messages=[dict(role='user',content=user),dict(role='assistant',content=r)]))
    records.append(dict(id=k,origin=q['origin'],quoted_section=q['section'] if q['origin']=='giles' else None,
        prompt_source='community' if k in source else 'broad' if q['source_turn']>=4 else 'situational',
        style_reference=q['section'],source_url=source[k]['url'] if k in source else None,
        author=source[k]['author'] if k in source else None,license=source[k]['license'] if k in source else None,
        original_grades={f:scores[k][f] for f in FIELDS} if q['origin']=='original' else None))
n=len(mixed)
qcount=sum(x['origin']=='giles' for x in records)
count=sum(x['prompt_source']=='community' for x in records)
guided=sum(q['origin']=='original' and int(digest(q['id']),16)%2==0 for q in expected)
ch=len({x['style_reference'].split('.')[0] for x in records})
write('advice/train.jsonl',mixed)
write('metadata/training.jsonl',records)
assert len(sel)==n
seen=set(tuple(words(x['question'])) for x in expected)
for part in ['rl','validation','test']:
    panel=[dict(id=q['id'],question=q['question'],panel=q.get('panel','rl')) for q in rows('voice_'+part)]
    assert not seen&{tuple(words(x['question'])) for x in panel}
    seen.update(tuple(words(x['question'])) for x in panel)
    write('prompts/'+part+'.jsonl',panel)
copy('OASST-LICENSE.txt','OASST-LICENSE.txt')
(out/'ATTRIBUTION.md').write_text(Path('ATTRIBUTION.md').read_text().replace('](data/community.jsonl)','](suite/data/community.jsonl)'))
for f in ['README.md','requirements.txt','reports/voice-teacher-review.md','data/community.jsonl','data/train.jsonl','data/test.jsonl','data/validation.jsonl','data/rl.jsonl','data/field.jsonl','data/verses.json','data/voice_fresh.txt']:
    copy(f,'suite/'+f)
for f in ['engine','generate','prepare','scope','setup_teacher','train','voice','policy','source']:
    copy('code/'+f+'.py','suite/code/'+f+'.py')
for f in Path('persona').glob('*.py'):copy(f,'suite/'+str(f))
for name in ['voice_controls','voice_control_scores','voice_teacher_scores','voice_originals','voice_rejected']:
    copy('data/'+name+'.jsonl','scores/'+name+'.jsonl')
card=f"""---
language:
- en
pretty_name: The Art of When · Original strategic counsel
configs:
- config_name: advice
  default: true
  data_files:
  - split: train
    path: advice/train.jsonl
- config_name: prompts
  data_files:
  - split: train
    path: prompts/rl.jsonl
  - split: validation
    path: prompts/validation.jsonl
  - split: test
    path: prompts/test.jsonl
tags:
- synthetic
- text-generation
- sun-tzu
- conversational
---
# The Art of When · Original strategic counsel

[Model](https://huggingface.co/karthiksing05/the-art-of-when) · [Live Space](https://huggingface.co/spaces/karthiksing05/the-art-of-when) · [GitHub](https://github.com/karthiksing05/the-art-of-when)

Everyday questions with **{n:,} final answers** for generative persona training. A reader asks for help making a choice. The answer uses compact strategic language, often with an image, a consequence and a concrete action. The task requires the student to write an answer to an unfamiliar dilemma without a list of verses.

**Most answers are original model writing. Do not attribute them to Sun Tzu.** The [provenance file](metadata/training.jsonl) identifies the {qcount} verified excerpts, keyed by ID. The model-facing answer contains no labels or citations.

| Material | Count |
|---|---:|
| Original Gemma 4 26B answers | {n-qcount:,} |
| Giles excerpts from the 1910 translation | {qcount:,} |
| Distinct supervised questions | {n:,} |
| Reserved generative GRPO questions | 384 |
| Validation questions | 64 |
| Held-out test questions | 104 |

```python
from datasets import load_dataset
advice = load_dataset("karthiksing05/art-of-war-persona", "advice", split="train")
print(advice[0]["messages"])
```

## Where the writing comes from

The earlier [Giles dataset](https://huggingface.co/datasets/karthiksing05/art-of-war-giles) supplied source material and decision questions, with all 13 chapters represented in the reference. The supervised set draws on {ch} chapters. The public subset includes {count} questions from the community collection. See [individual attribution and changes](ATTRIBUTION.md), the [machine-readable original prompts](suite/data/community.jsonl), [Apache 2.0 for OpenAssistant](OASST-LICENSE.txt) and [CC BY-SA 4.0 for Stack Exchange material](https://creativecommons.org/licenses/by-sa/4.0/). We omitted the original replies.

Gemma 4 26B A4B IT produced 2,239 drafts and 492 retries. Brief planning annotations were separated before training and remain private. The [2,238 candidate originals](scores/voice_originals.jsonl) passed structural checks. Gemma 4 31B IT [rated the final text](scores/voice_teacher_scores.jsonl) for relevance, practical judgment, voice, directness and originality. The critic preferred the stronger response in all eight [calibration pairs](scores/voice_controls.jsonl). It can still reward ornate but impractical answers. See the [reviewer's notes](suite/reports/voice-teacher-review.md).

One target is kept per question. Excerpts must match the checked source and receive the highest original passage-relevance grade. The historical passage provided to the writer is style context. Only `quoted_section` establishes an exact match. The dataset contains no hidden annotations in the message targets.

## Experiments and limitations

The [suite](suite/README.md) contains the writer, grader, fresh SFT, generative GRPO, tests and evaluation scripts. SFT uses each plain pair once per epoch, plus {guided:,} guided examples from the original set. Generative GRPO samples the full token sequence. There are no answer options or retrieval index in this training path.

To reproduce training from the published split in a fresh GPU runtime, run the following inside `suite` with PyTorch available.

```bash
python -m pip install -r requirements.txt
python persona/tests.py
mkdir -p runs
touch runs/voice-prepared.ok
python -u persona/run.py
```

Omit the marker in a clean run to regenerate and regrade synthetic examples. Use a fresh directory and clear existing `voice_*.jsonl` outputs when changing the teacher. The scripts retain raw planning data locally and publish only final answers and audit metadata. The underlying `suite/data/train.jsonl` file is an input from the earlier experiment. Use the default `advice` configuration for the persona dataset.

This is creative writing for ordinary reflection. The teacher and grader belong to the same family, and the language may be repetitive, overly adversarial or confidently mistaken. Avoid high-stakes applications.
"""
(out/'README.md').write_text(card)
assert not any(any(t in f.name for t in ('voice_notes','voice_generations','resume.pt')) for f in out.rglob('*'))
print('voice corpus',n,'original',n-qcount,'giles',qcount,'community',count,'guided',guided,'chapters',ch)
