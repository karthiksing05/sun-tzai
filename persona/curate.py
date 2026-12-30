"""Curate distinct final-answer-only examples. Editor tags go to a separate file."""
from shared import *
from collections import Counter
from write import examples,PATTERNS
import json,random,sys
def parse(raw):
    lines=[l.strip().strip('*') for l in raw.splitlines() if l.strip()]
    parts={}
    for l in lines:
        m=re.fullmatch(r'(?i)(dilemma|principle|advice|final)\s*\|\s*(.+)',l)
        if not m:return {}
        k,v=m.groups()
        if k.lower() in parts:return {}
        parts[k.lower()]=v.strip()
    return parts if len(parts)==4 else {}

def candidates():
    population=examples()
    qs={x['id']:x for x in population}
    raw=rows('voice_generations')
    assert set(qs)=={x['id'] for x in raw}
    patterns=set().union(*(ngrams(words(t),8) for _,t in PATTERNS))
    seen=set()
    openings=Counter()
    starts=Counter()
    good={}
    rejected={}
    notes={}
    for v in raw:
        i=v['id']
        if i in good:continue
        q=qs[i]
        parts=parse(v['raw'])
        text=parts.get('final','')
        info=facts(text)
        tokens=words(text)
        opening=tuple(tokens[:4])
        why=None
        if not parts:why='format'
        elif info['framed']:why='frame'
        elif not info['complete'] or not 12<=len(tokens)<=80:why='length_or_cutoff'
        elif info['long_copy'] or info['copy5']>.19 or info['normalized_source']:why='source_copy'
        elif ngrams(tokens,8)&patterns:why='sample_copy'
        elif starts[tuple(tokens[:2])]>=190:why='common_opening'
        elif len(tokens)>59 and tokens[:2]==['do','not']:why='long_prohibition'
        elif info['repeated'] or text in seen or openings[opening]>=10:why='repetition'
        elif re.search(r'\b(?:kill|slay|bloodshed|blackmail|punish|revenge|destroy your|your (?:enemy|foe)|crush him|strike him|deceive)\b',text,re.I):why='risk'
        if why:
            rejected[i]=dict(id=i,reason=why)
            continue
        good[i]=dict(id=i,question=q['question'],response=text,section=q['section'],origin='original',
                     source_turn=q['turn'],attempt=v['attempt'])
        notes[i]=dict(id=i,dilemma=parts['dilemma'],principle=parts['principle'],intended_advice=parts['advice'])
        seen.add(text)
        openings[opening]+=1
        starts[tuple(tokens[:2])]+=1
        rejected.pop(i,None)
    save('voice_originals',good.values())
    save('voice_rejected',rejected.values())
    save('voice_notes',notes.values())
    print('originals',len(good),'rejects',Counter(x['reason'] for x in rejected.values()))
    return good
def split():
    options={x['id']:x for x in rows('voice_originals')}
    grades={x['id']:x for x in rows('voice_teacher_scores')}
    assert grades.keys()==options.keys()
    keep={}
    for i,x in options.items():
        g=grades[i]
        if min(g[k] for k in FIELDS)>=2 and min(g[k] for k in ('relevance','judgment','voice','directness'))>=3:
            keep[i]=x
    # Prefer rare historical excerpts that are self-contained and strong matches.
    # Exclude prompts where an excellent original would be lost when possible.
    by_section=Counter()
    pool=examples()
    pool.sort(key=lambda x:(x['id'] in keep,-x['judge_score'],x['turn']==3,digest(x['id'])))
    source=corpus()
    quotes={}
    target=max(1,round(.20*len(keep)))
    for q in pool:
        i,s=q['id'],q['section']
        a=source[s]['answer']
        if q['judge_score']!=4 or q['turn']==3 or by_section[s]>=5:continue
        if len(words(a))>65 or len(words(a))<6 or framed(a) or re.search(r'(?i)\b(?:kill|slain|death|execution|destruction|spies|betray|utterly destroyed)\b',a):continue
        quotes[i]=dict(id=i,question=q['question'],response=a,section=s,origin='giles',source_turn=q['turn'],attempt=-1)
        by_section[s]+=1
        if len(quotes)>=target:break
    keep.update(quotes)
    selected=list(keep.values())
    random.Random(914).shuffle(selected)
    rl=rows('rl')
    assert set(keep).isdisjoint(q['id'] for q in rl)
    assert len({tuple(words(x['question'])) for x in selected})==len(selected)
    assert len(selected)>600 and len(quotes)>20 and len(quotes)/len(selected)<.30
    assert all(not framed(x['response']) and (x['response']==source[x['section']]['answer'])==(x['origin']=='giles') for x in selected)
    save('voice_train',selected)
    save('voice_rl',[dict(id=q['id'],question=q['question']) for q in rl])
    print('sft',len(selected),Counter(x['origin'] for x in selected),'public',sum(x['source_turn']==3 for x in selected),
          'chapters',len(set(x['section'].split('.')[0] for x in selected)))
if __name__=='__main__':
    if 'split' in sys.argv:split()
    else:candidates()
