"""Build QA with a separate challenge set and a disjoint semantic generalization test."""
from collections import Counter,defaultdict
import random
from pathlib import Path
from prepare import challenge,corpus,rows,save,digest,words

def partition(candidates,ratings):
    src=corpus()
    gold=list(challenge())
    held_q={tuple(words(q['question'])) for q in gold}
    scores={(r['id'],r['section']):r['score'] for r in ratings}
    groups=defaultdict(list)
    archive=[]
    for q in candidates:
        score=scores[q['id'],q['section']]
        if tuple(words(q['question'])) in held_q: continue
        section=q['section']
        example=dict(q,answer=src[section]['answer'],judge_score=score)
        if score<3:
            archive.append(example)
            continue
        groups[section].append(example)
    # All questions attached to cold sections stay out of SFT, RL and retrieval examples.
    avoid=set(s for q in gold for s in q['accepted'])
    cold=set()
    for ch in range(1,14):
        options=sorted([s for s,g in groups.items() if src[s]['chapter']==ch and s not in avoid
                        and any(q['kind']=='life' for q in g)],key=digest)
        cold.update(options[:round(len(options)*.10)])
    out=defaultdict(list)
    for key,g in groups.items():
        if key in cold:
            out['unseen'].extend(g)
            continue
        for q in g:
            # Entire generation calls stay together: no sibling questions leak across partitions.
            h=int(digest(key+'-split-'+str(q['turn'])),16)%100
            split='train' if q['turn']==0 or h<62 else 'validation' if h<81 else 'test'
            if q['turn']==3:
                split='train' if h<80 else 'test'
            out[split].append(q)
    for g in out.values(): random.Random(1729).shuffle(g)
    assert not any(x['section'] in cold for x in out['train'])
    return out,archive

def balance(train):
    # Survey of raw teacher candidates identified four overrepresented settings.
    # Cap their frequency in training only. Keep the original evaluation distribution.
    settings=['community garden','group project','garden project','family reunion']
    life=sum(q['kind']=='life' for q in train)
    budget=max(1,int(.03*life))
    counts=Counter()
    omitted=set()
    for q in sorted(train,key=lambda q:(-q['judge_score'],digest(q['id']))):
        if q['kind']!='life': continue
        text=' '.join(words(q['question']))
        hits=[s for s in settings if s in text]
        if any(counts[s]>=budget for s in hits):
            omitted.add(q['id'])
        else:
            counts.update(hits)
    return [q for q in train if q['id'] not in omitted], [q for q in train if q['id'] in omitted]

if __name__=='__main__':
    from advice import matches
    inputs,ratings=matches()
    out,archive=partition(inputs,ratings)
    out['train'],omitted=balance(out['train'])
    save('repeated_settings',omitted)
    print('setting cap',len(omitted))
    for name,g in out.items():
        print(name,len(g),Counter(q['kind'] for q in g),len(set(q['section'] for q in g)))
        save(name,g)
    save('low_score',archive)
