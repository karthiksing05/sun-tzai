"""Colab orchestrator. No credentials. Separate subprocesses release GPU memory between roles."""
from prepare_run import call,grade
from shared import *
import json,time,os,statistics,sys,random
from collections import Counter,defaultdict
from pathlib import Path
DATA=Path('data')
RUN=Path('runs')
REPORT=Path('reports/voice')
SPLIT_COUNTS={'validation':88,'test':168,'roll1':768,'roll2':768}
os.environ['HF_HUB_DISABLE_PROGRESS_BARS']='1'
os.environ['PYTORCH_ALLOC_CONF']='expandable_segments:True'

def generate(label,adapter,split):
    name=f'voice_{label}_{split}'
    path=DATA/(name+'.jsonl')
    if not path.exists() or len(rows(name))<SPLIT_COUNTS[split]:
        call('persona/infer',label,str(adapter),split)
    complete=rows(name)
    assert len(complete)==len({r['id'] for r in complete})==SPLIT_COUNTS[split]
    return name

def fit(stage,*args):
    end=RUN/('voice_'+stage)/('epoch-2' if stage=='sft' else 'epoch-1')
    if not (end/'history.json').exists():
        call('persona/learner',stage,*map(str,args))
    assert (end/'adapter_model.safetensors').exists()
    return end

def assess(phases,split,name):
    opts={}
    for label,folder in phases.items():
        data=rows(generate(label,folder,split))
        for x in data:
            h=digest(x['question']+'\n'+x['response'])
            opts[h]=dict(id=h,question=x['question'],response=x['response'])
    save(name,opts.values())
    grade(name,name+'_scores','--groups')
    judged={x['id']:x for x in rows(name+'_scores')}
    overview={}
    trained=[x['response'] for x in rows('voice_train') if x['origin']=='original']
    eight=set().union(*(ngrams(words(x),8) for x in trained))
    for label in phases:
        reports=[]
        summary={}
        for x in rows(f'voice_{label}_{split}'):
            rec=judged[digest(x['question']+'\n'+x['response'])]
            score=rec['reward']
            if x['truncated']:score=max(0.,score-.3)
            if ngrams(words(x['response']),8)&eight:
                x['training_overlap']=True
                score=max(0.,score-.18)
            else:x['training_overlap']=False
            reports.append(dict(x,**{k:rec[k] for k in FIELDS},utility=round(score,5)))
        for mode in ['guided','plain']:
            group=[x for x in reports if x['condition']==mode]
            starts=Counter(tuple(words(x['response'])[:3]) for x in group)
            n=len(group)
            summary[mode]=dict(n=n,**{k:round(statistics.mean(x[k] for x in group),4) for k in FIELDS+['utility','copy5','word_count']},
                **{k:sum(bool(x[k]) for x in group) for k in ['framed','truncated','repeated','exact','long_copy','training_overlap']},
                distinct=len({x['response'] for x in group}),most_common_opening=starts.most_common(1)[0],
                strong=sum(min(x[k] for k in FIELDS[:4])>=3 and not (x['truncated'] or x['framed']) for x in group))
        common=summary['guided']['most_common_opening'][1]/summary['guided']['n']
        summary['selection']=round(.75*summary['guided']['utility']+.25*summary['plain']['utility']-.2*max(0.,common-.12),6)
        target=REPORT/(label+'-'+split)
        target.with_suffix('.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in reports))
        target.with_suffix('.json').write_text(json.dumps(summary,indent=2)+'\n')
        print(label,split,summary['selection'],summary['guided'],flush=True)
        overview[label]=summary['selection']
    return overview

def blind(phases):
    groups=defaultdict(dict)
    for label in phases:
        for x in map(json.loads,open(REPORT/(label+'-test.jsonl'))):
            if x['condition']=='guided' and x['panel'] in ['general','detailed','review']:
                groups[x['question']].setdefault(x['response'],[]).append(label)
    rng=random.Random(38496)
    items=list(groups.items())
    rng.shuffle(items)
    blind=[]
    key=[]
    for j,(q,replies) in enumerate(items):
        options=list(replies)
        rng.shuffle(options)
        for k,a in enumerate(options):
            i=str(j+1)+chr(65+k)
            blind.append(dict(id=i,question=q,response=a))
            key.append(dict(id=i,origins=replies[a]))
    for f,data in [('review-blind',blind),('review-key',key)]:
        (REPORT/(f+'.jsonl')).write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in data))
def main():
    REPORT.mkdir(exist_ok=True,parents=True)
    RUN.mkdir(exist_ok=True)
    if '--wait' in sys.argv:
        while not (RUN/'voice-prepared.ok').exists():
            if 'Traceback' in Path('prep.log').read_text():raise RuntimeError('preparation failed')
            time.sleep(20)
    if not (RUN/'voice-prepared.ok').exists():call('persona/prepare_run')
    fit('sft')
    sfts={f'sft{i}':RUN/'voice_sft'/f'epoch-{i}' for i in [1,2]}
    first=assess({'base':'base',**sfts},'validation','voice_val_sft')
    label=max(sfts,key=first.get)
    anchor=sfts[label]
    print('selected',label,flush=True)
    current=anchor
    rls={}
    for i in [1,2]:
        tag=f'grpo{i}'
        prefix=generate(f'policy{i}',current,f'roll{i}')
        grade(prefix,prefix+'_scores','--groups')
        current=fit(tag,current,anchor)
        rls[tag]=current
        generate(tag,current,'validation')
    second=assess(rls,'validation','voice_val_grpo')
    val={**first,**second}
    best_rl=max(rls,key=val.get)
    best=max([label,best_rl],key=val.get)
    (RUN/'voice-selection.json').write_text(json.dumps(dict(sft=label,grpo=best_rl,selected=best,validation=val),indent=2))
    finalists={'base':'base',label:anchor,best_rl:rls[best_rl]}
    assess(finalists,'test','voice_heldout')
    blind(finalists)
    print('finished persona',best,flush=True)
if __name__=='__main__':main()
