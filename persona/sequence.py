"""Interleave principle-level SFT with two rounds of fresh on-policy generations."""
from shared import *
from run import fit,generate,assess,call,grade,blind,RUN,REPORT,DATA
from assessor import DIMENSIONS,BAN
from collections import Counter,defaultdict
import json,os,time,random,statistics
from pathlib import Path

def seen(name):
    f=DATA/(name+'.jsonl')
    return len(f.read_bytes().splitlines()) if f.exists() else 0
def rate(inp,out):
    if seen(out) and seen(inp)==seen(out):
        answers={x['id']:digest(x.get('response',x.get('shared',''))) for x in rows(inp)}
        if answers=={x['id']:x['response_hash'] for x in rows(out)}:return
    call('code/engine','assess','--input',inp,'--out',out)
    assert seen(inp)==seen(out)
def draft():
    call('persona/cross')
    if seen('voice_transfer_raw')<832:call('code/engine','transfer')
    call('persona/principles','--clean')
    rate('voice_transfer_pairs','voice_transfer_scores')
    call('persona/assessor','--select')
    (RUN/'voice-transfer.ok').write_text('ready')
def sample(label,adapter,split):
    n={'bridge':48,'contrast':144,'test':168,'roll2':768}[split]
    stem='voice_'+label+'_'+split
    if seen(stem)!=n:call('persona/infer',label,str(adapter),split,'--transfer')
    assert len({x['id'] for x in rows(stem)})==n==seen(stem)
    return stem
def metrics(group):
    n=len(group)
    common=Counter(tuple(words(x['response'])[:3]) for x in group).most_common(1)[0]
    return dict(n=n,**{k:round(statistics.mean(x[k] for x in group),4) for k in DIMENSIONS+['utility','word_count']},
        **{k:sum(bool(x[k]) for x in group) for k in ['framed','exact','long_copy','training_overlap','repeated','truncated','task_word']},
        strong=sum(min(x[k] for k in ['relevance','judgment','voice','directness','transfer','distinction'])>=3 and not (x['framed'] or x['truncated']) for x in group),
        distinct=len({x['response'] for x in group}),opening=common,opening_diversity=round(len({tuple(words(x['response'])[:3]) for x in group})/n,4))
def judge(phases,split,tag):
    pool={}
    for k,adapter in phases.items():
        source=sample(k,adapter,split)
        for x in rows(source):
            h=digest(x['question']+'\n'+x['response'])
            pool[h]=dict(id=h,question=x['question'],response=x['response'],other=x.get('other'),changed=x.get('changed'))
    name='voice_rubric_'+tag
    save(name,pool.values())
    rate(name,name+'_scores')
    scores={x['id']:x for x in rows(name+'_scores')}
    trained=[x['response'] for k in ('voice_train','voice_abstract_train') for x in rows(k) if x['origin']=='original']
    eight=set().union(*(ngrams(words(x),8) for x in trained))
    grading={}
    for label in phases:
        results=[]
        for x in rows(f'voice_{label}_{split}'):
            g=scores[digest(x['question']+'\n'+x['response'])]
            overlap=bool(ngrams(words(x['response']),8)&eight)
            utility=max(0.,g['reward']-.18*overlap-.25*x['truncated'])
            results.append(dict(x,**{k:g[k] for k in DIMENSIONS},utility=round(utility,5),training_overlap=overlap,task_word=bool(BAN.search(x['response']))))
        summary={}
        for key in ['guided','plain']:
            group=[r for r in results if r['condition']==key]
            summary[key]=metrics(group)
            if split in ('bridge','contrast'):
                grouped=defaultdict(dict)
                for x in group:grouped[x['family']][x['role']]=x
                summary[key]['families']=len(grouped)
                summary[key]['both_transfer']=sum(min(v['A']['transfer'],v['B']['transfer'])>=3 for v in grouped.values())
                summary[key]['both_distinguish']=sum(min(v['A']['distinction'],v['C']['distinction'])>=3 for v in grouped.values())
                summary[key]['unchanged_foil']=sum(tuple(words(v['A']['response']))==tuple(words(v['C']['response'])) for v in grouped.values())
        def score(m):
            return m['utility']-.20*max(0.,m['opening'][1]/m['n']-.10)-.10*(1-m['opening_diversity'])
        summary['selection']=round(.65*score(summary['guided'])+.35*score(summary['plain']),6)
        target=REPORT/(label+'-'+split)
        target.with_suffix('.json').write_text(json.dumps(summary,indent=2)+'\n')
        target.with_suffix('.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in results))
        print(label,split,summary['selection'],summary['guided'],flush=True)
        grading[label]=summary['selection']
    return grading
def main():
    REPORT.mkdir(exist_ok=True,parents=True)
    RUN.mkdir(exist_ok=True)
    if '--handoff' in sys.argv:
        while seen('voice_policy1_roll1_scores')<768:
            if 'Traceback' in Path('phase1.log').read_text():raise RuntimeError('First scoring failed')
            time.sleep(20)
        time.sleep(15)
    if not (RUN/'voice-prepared.ok').exists():call('persona/prepare_run')
    fit('sft')
    sfts={f'sft{i}':RUN/'voice_sft'/f'epoch-{i}' for i in [1,2]}
    val=assess({'base':'base',**sfts},'validation','voice_val_sft')
    base_label=max(sfts,key=val.get)
    anchor=sfts[base_label]
    r=generate('policy1',anchor,'roll1')
    grade(r,r+'_scores','--groups')
    first=fit('grpo1',anchor,anchor)
    if not (RUN/'voice-transfer.ok').exists():draft()
    aps={f'abstract{i}':RUN/'voice_abstract'/f'epoch-{i}' for i in [1,2]}
    if not (aps['abstract2']/'history.json').exists():
        call('persona/learner','abstract',str(first),'--transfer')
    v=judge({base_label:anchor,'grpo1':first,**aps},'bridge','bridge')
    name=max(aps,key=v.get)
    cur=aps[name]
    print('selected principle adapter',name,flush=True)
    second=sample('policy2',cur,'roll2')
    rate(second,second+'_scores')
    grpo=RUN/'voice_grpo2/epoch-1'
    if not (grpo/'history.json').exists():
        call('persona/learner','grpo2',str(cur),str(cur),'--transfer')
    v.update(judge({'grpo2':grpo},'bridge','bridge2'))
    best=max([name,'grpo2'],key=v.get)
    chosen=dict(sft=base_label,abstract=name,selected=best,validation=val,paired_validation=v)
    (RUN/'voice-selection.json').write_text(json.dumps(chosen,indent=2)+'\n')
    print('selected',best,flush=True)
    finalists={base_label:anchor,name:cur,'grpo2':grpo}
    judge(finalists,'contrast','contrast')
    judge(finalists,'test','heldout')
    blind(finalists)
    print('finished persona',best,flush=True)
if __name__=='__main__':main()
