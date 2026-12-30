"""Build both final-answer dataset configs. Execute after scripts/persona_data.py."""
import sys,json,shutil
from pathlib import Path
from collections import Counter,defaultdict
sys.path[:0]=['persona','code']
from shared import *
from assessor import DIMENSIONS
src=Path('work/checkpoints')
out=Path('release/persona-data')
def get(k):
    return [json.loads(x) for x in (src/'data'/('voice_'+k+'.jsonl')).read_text().splitlines()]
def copy(f,d):
    (out/d).parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(f,out/d)
def write(d,items):
    (out/d).parent.mkdir(parents=True,exist_ok=True)
    (out/d).write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in items))
for k in ('abstract_train','bridge','contrast','cross','reward_pairs','transfer_pairs','transfer_scores'):
    p='data/voice_'+k+'.jsonl'
    copy(src/p,'suite/'+p)
copy('data/voice_cross.txt','suite/data/voice_cross.txt')
edits=json.loads(Path('data/voice_edits.json').read_text())
copy('data/voice_edits.json','suite/data/voice_edits.json')
index=corpus()
original={x['id']:x for x in get('train')}
seen={tuple(words(x['question'])) for k in ('rl','test','validation','cross') for x in get(k)}
assert len(seen)==384+104+64+96
records=get('abstract_train')
pairs={x['id']:x for x in get('transfer_pairs')}
grades={x['id']:x for x in get('transfer_scores')}
assert pairs.keys()==grades.keys()
families=defaultdict(set)
mix=[]
meta=[]
for x in records:
    q,a,k,view=x['question'],x['response'],x['family'],x['view']
    assert tuple(words(q)) not in seen
    seen.add(tuple(words(q)))
    assert not framed(a) and not re.search(r'(?i)(?:CHOICE|HINGE|CURE|DILEMMA|PRINCIPLE|FINAL|ADVICE)\s*\|',a)
    section=None
    if view==-1:
        section=original[k]['section']
        assert x['origin']=='giles' and index[section]['answer']==a
    else:
        families[k].add(view)
        p={**pairs[k],**edits[k]['changes']}
        assert (q,a)==(p[('question','other','changed')[view]],p['shared' if view<2 else 'opposite'])
        assert grades[k]['response_hash']==digest(pairs[k]['shared'])
        assert x['origin']=='original' and not facts(a)['normalized_source']
    mix.append(dict(id=x['id'],question=q,answer=a,messages=[dict(role='user',content=q),dict(role='assistant',content=a)]))
    meta.append(dict(id=x['id'],origin=x['origin'],quoted_section=section,family=k,view='ABC'[view] if view>=0 else 'quote',form=x['form'],source_prompt=k if view<=0 else None,answer_edited=view>=0 and ('shared' if view<2 else 'opposite') in edits[k]['changes']))
assert all(v=={0,1,2} for v in families.values())
n=len(records)
m=len(families)
quotes=n-3*m
assert len({x['id'] for x in mix})==n
write('advice/principles.jsonl',mix)
write('metadata/principles.jsonl',meta)
for split,k in [('validation','bridge'),('test','contrast')]:
    write('prompts/cross-'+split+'.jsonl',[dict(id=x['id'],question=x['question'],family=x['family'],role=x['role']) for x in get(k)])
rolls=[]
for i in [1,2]:
    k=f'policy{i}_roll{i}'
    if not (src/'data'/('voice_'+k+'_scores.jsonl')).exists():continue
    pool=get(k)
    scores={x['id']:x for x in get(k+'_scores')}
    if len(scores)<768: continue
    assert len(scores)==len(pool)==768 and all(scores[x['id']]['response_hash']==digest(x['response']) for x in pool)
    assert set(Counter(x['group'] for x in pool).values())=={4}
    assert {x['group'] for x in pool}=={x['id'] for x in get('rl')[192*(i-1):192*i]}
    for name in (k,k+'_scores'):copy(src/'data'/('voice_'+name+'.jsonl'),'scores/voice_'+name+'.jsonl')
    rolls.append(str(i))
for f in ('voice-review.md','voice-final-review.md','voice-transfer-review.md'):
    if Path('reports',f).exists():copy(Path('reports',f),'suite/reports/'+f)
for f in (src/'reports/voice').glob('*.json*'):
    if f.name.startswith('review-') and not Path('reports/voice-final-review.md').exists():continue
    copy(f,'suite/reports/voice/'+f.name)
for name in ['voice-selection.json','voice-delivery.json']:
    if (src/'runs'/name).exists():copy(src/'runs'/name,'suite/reports/'+name)
card=(out/'README.md').read_text()
assert 'config_name: principles' not in card
card=card.replace('- config_name: prompts','''- config_name: principles
  data_files:
  - split: train
    path: advice/principles.jsonl
- config_name: transfer_test
  data_files:
  - split: validation
    path: prompts/cross-validation.jsonl
  - split: test
    path: prompts/cross-test.jsonl
- config_name: prompts''')
card=card.replace('Everyday questions with **','The first supervised pass contains **').replace('often with an image, a consequence and a concrete action','with an image or contrast when it clarifies the decision')
card=card.replace('## Where the writing comes from',f"""## Advice that travels across settings

The second supervised pass has **{n:,} examples** in `principles`. In each of {m} families A and B share a strategic tension across two situations. Both receive the same answer. A changed fact in C calls for different counsel. The pass has {3*m:,} original-answer rows, {2*m:,} paired maxim slots, and {quotes} verified excerpts. A and the excerpts revisit questions from the first pass. Do not add the two row counts to estimate unique questions. [Provenance](metadata/principles.jsonl) links each family to the earlier prompt. A and excerpt IDs can be joined to [the original credits](metadata/training.jsonl).

The 26B teacher attempted 640 teaching families across 16 rhetorical prompts. After structural checks, the 31B critic evaluated [the {len(pairs)} surviving candidates](suite/data/voice_transfer_pairs.jsonl) using [seven scores](suite/data/voice_transfer_scores.jsonl). Both transfer and sensitivity to the changed fact must score at least 3 out of 4. The coding assistant then [reviewed all 217 passing candidates](suite/reports/voice-transfer-review.md), omitted 57 families and edited 155 of the remaining 160 to clarify the strategic distinction, improve the language or change the setting. See the [edit manifest](suite/data/voice_edits.json) and the answer-level flags in the metadata. Of {2*m} maxim slots, {sum(k in x['changes'] for x in edits.values() for k in ('shared','opposite'))} were revised. Grades belong to teacher drafts before editing. A further {len(get('reward_pairs'))} structurally usable pairs from 192 attempts supply the judge with extra context in reinforcement learning. Auxiliary questions can misrepresent the choice. The critic may still accept a weak analogy. Planning tags are excluded.

```python
principles = load_dataset("karthiksing05/art-of-war-persona", "principles", split="train")
paired = load_dataset("karthiksing05/art-of-war-persona", "transfer_test", split="test")
```

The separate `transfer_test` configuration contains 8 validation and 24 held-out families, each written independently of the teacher. Present one question at a time, without showing its companions. The [evaluation files](suite/reports/voice) contain free generations and grader scores. [Training samples and rewards](scores) cover GRPO round{'s' if len(rolls)>1 else ''} {' and '.join(rolls)}. These raw evaluation and reinforcement examples include failures. Only the two supervised configurations are positive targets.

## Where the writing comes from""")
card=card.replace('touch runs/voice-prepared.ok\npython -u persona/run.py','touch runs/voice-prepared.ok runs/voice-transfer.ok\npython -u persona/sequence.py\npython -u persona/calibrate.py').replace('Omit the marker','Omit the markers').replace('Use the default `advice` configuration for the persona dataset.','Use `advice` for the initial supervised stage and `principles` for the transfer stage.')
if Path('reports/voice-final-review.md').exists():
    card+='\n## Results\n\n[GitHub](https://github.com/karthiksing05/the-art-of-when) · [Space](https://huggingface.co/spaces/karthiksing05/the-art-of-when) · [Selected model and GPU demo](https://huggingface.co/karthiksing05/the-art-of-when) · [First supervised model](https://huggingface.co/karthiksing05/art-of-war-gemma-4-e4b-persona-sft) · [Qualitative review](suite/reports/voice-final-review.md)\n'
(out/'README.md').write_text(card)
for f in out.rglob('*'):
    assert not any(t in f.name for t in ('voice_notes','voice_generations','voice_transfer_raw','voice_transfer_notes','resume.pt','__pycache__','.DS_Store')), f
print(m,'families',quotes,'anchors',n,'rows',len(seen),'heldout+rl+paired',rolls)
