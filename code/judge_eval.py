"""Secondary held-out relevance ratings for constrained replies, independent of target IDs."""
from pathlib import Path
import json,random,statistics,subprocess,sys
from prepare import rows,save,corpus

def evaluate():
    selection=json.loads(Path('runs/selection.json').read_text())
    phases=['base',selection['sft'],selection['grpo']]
    prompts={}
    answers={}
    for split in ['challenge','test','unseen']:
        subset=sorted(rows('theme_'+split),key=lambda x:x['id'])
        if split!='challenge':
            subset=random.Random(1921).sample(subset,min(100,len(subset)))
        byid={r['id']:r for r in subset}
        for q in subset:
            prompts[q['id']]=q['question']
            answers[q['id']]=dict(split=split,nearest=q['retrieval_first'])
        for label in phases:
            reports=[json.loads(x) for x in Path('reports',label,split+'.jsonl').read_text().splitlines()]
            assert byid.keys()<=set(r['id'] for r in reports)
            for r in reports:
                if r['id'] in byid:
                    answers[r['id']][label]=r['ranked']
    choices=['nearest']+phases
    pool=[dict(id=i,question=prompts[i],section=s) for i,entry in answers.items()
          for s in sorted(set(entry[k] for k in choices))]
    random.Random(2199).shuffle(pool)
    save('eval_pairs',pool)
    print('held-out relevance',len(pool),'pairs',flush=True)
    subprocess.run([sys.executable,'-u','code/engine.py','judge','--input','eval_pairs','--out','eval_scores'],check=True)
    grade={(q['id'],q['section']):q['score'] for q in rows('eval_scores')}
    assert len(grade)==len(pool)
    out={}
    for split in ['challenge','test','unseen']:
        out[split]={}
        for name in choices:
            scores=[grade[i,item[name]] for i,item in answers.items() if item['split']==split]
            out[split][name]={'count':len(scores),'mean':statistics.mean(scores),
                              'useful':sum(s>=3 for s in scores),'poor':sum(s<2 for s in scores)}
    Path('reports/heldout-relevance.json').write_text(json.dumps(out,indent=2)+'\n')
    print(out,flush=True)

if __name__=='__main__': evaluate()
