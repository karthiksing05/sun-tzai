from pathlib import Path
import sys,shutil,json
sys.path.insert(0,'code')
from prepare import rows,corpus,words
from audit import audit
from voice import has_frame
from scope import ELIGIBLE
from collections import Counter
from split import partition,balance
from advice import matches
p=Path('release/dataset')
public=p/'advice'
public.mkdir(exist_ok=True)
ranked=p/'ranking'
ranked.mkdir(exist_ok=True)
qa=['train','validation','test','unseen']
src=corpus()
report=audit()
assert len(rows('advice_scores'))==len(rows('advice_inputs'))==7418
reference=partition(*matches())[0]
reference['train']=balance(reference['train'])[0]
web={r['id']:r for r in rows('community')}
rl={r['id'] for r in rows('rl')}
assert not rl&set(web)
assert len(rl)==384
assert rl<={q['id'] for q in rows('train')}
assert all(q['retrieved'] for q in rows('rl'))
def annotate(x,split):
    attr=web.get(x['id'],{})
    source='community' if attr else 'general' if x['turn']>=4 else 'situational'
    return dict(x,source=source,training_stage=('grpo' if x['id'] in rl else 'sft') if split=='train' else 'evaluation',
        source_url=attr.get('url',''),source_author=attr.get('author',''),source_profile=attr.get('profile',''),
        prompt_license=attr.get('license',''),prompt_adapted=attr.get('adapted',False))
for split in qa:
    data=rows(split)
    assert data==reference[split],split
    assert all(x['answer']==src[x['section']]['answer'] and not has_frame(x['answer']) and x['section'] in ELIGIBLE for x in data)
    (public/(split+'.jsonl')).write_text(''.join(json.dumps(annotate(x,split),ensure_ascii=False)+'\n' for x in data))
for name in ['advice_scores','near_duplicates','low_score','repeated_settings','editorial']:
    shutil.copyfile('data/'+name+'.jsonl',p/'provenance'/(name+'.jsonl'))
for name in ['rl','reward_inputs']+['rank_'+s for s in qa+['challenge']]+['theme_'+s for s in qa[1:]+['challenge']]:
    shutil.copyfile('data/'+name+'.jsonl',ranked/(name+'.jsonl'))
for f in ['coverage.json','retrieval-first.json','theme-validation.json','cold-validation.json','retrieval.json']:
    if Path('reports',f).exists():shutil.copyfile(Path('reports',f),p/'suite'/'reports'/f)
for f in ['themes.txt','editorial.jsonl']:
    shutil.copyfile('data/'+f,p/'suite/data'/f)
for f in ['train','validation','test','unseen','rl','rank_train']:
    shutil.copyfile('data/'+f+'.jsonl',p/'suite/data'/(f+'.jsonl'))
card=p/'README.md'
new=card.read_text().replace('configs:\n- config_name: corpus\n  default: true','''configs:
- config_name: advice
  default: true
  data_files:
  - split: train
    path: advice/train.jsonl
  - split: validation
    path: advice/validation.jsonl
  - split: test
    path: advice/test.jsonl
  - split: unseen
    path: advice/unseen.jsonl
- config_name: corpus''')
start='## Provenance'
new=new.replace(start,'''## Start with `advice`

The main set contains **4,106 question–verse pairs** scored at least 3/4 by Gemma 4 31B IT. A row asks for everyday guidance and ends in the exact words of an excerpt. No answer has a source label, a preamble or an explanation. Use `section` to look up the reference separately.

| Split | Questions | Broad | Situational | Community | Sections |
|---|---:|---:|---:|---:|---:|
| Train | 2,623 | 1,404 | 1,175 | 44 | 146 |
| Validation | 687 | 432 | 255 | 0 | 98 |
| Test | 650 | 410 | 222 | 18 | 102 |
| Unseen sections | 146 | 75 | 70 | 1 | 7 |

Of the 2,623 training prompts, 2,239 are for supervised learning and 384 are reserved for GRPO. Select `training_stage` if reproducing that separation. All training prompts, including RL questions, are indexed for search. The unseen split contains seven complete sections withheld from training. Related passages can still appear in other partitions. All 13 chapters contribute training examples.

```python
from datasets import load_dataset
advice = load_dataset("karthiksing05/art-of-war-giles", "advice")
sft = advice["train"].filter(lambda x: x["training_stage"] == "sft")
assert len(sft) == 2239
```

The 31B judge rated [7,418 pairs](provenance/advice_scores.jsonl) representing 7,290 unique questions. It preferred the stronger answer in all eight control pairs and assigned zero to all eight factual controls. These are simple checks. Some scored analogies remain weak. The coding assistant made [16 additional exclusions](provenance/editorial.jsonl) after reviewing a sample. The [review notes](suite/reports/teacher-review.md) explain disagreements. The [ranking files](ranking) distinguish unassisted retrieval from supervised candidate lists, which may include an inserted target. Test labels are never inserted into retrieval results.

'''+start)
card.write_text(new)
print('eligible public',Counter(x['source'] for x in map(json.loads,(public/'train.jsonl').read_text().splitlines())))
print('total',sum(report[n]['size'] for n in qa))
