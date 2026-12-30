"""Mix everyday situations with general decisions. Exclude fact lookup and literary study."""
from prepare import rows,save,prepare,words,challenge,invalid,corpus,digest
from scope import ELIGIBLE
from collections import Counter,defaultdict
from pathlib import Path
import re

FACT=re.compile(r"\b(?:what (?:is|are) (?:the )?(?:definition|name|capital|meaning|rules?|difference)|who (?:invented|wrote|created|discovered)|how (?:many|much) (?:is|are|does|do|was|were)|what (?:does|do) .{1,45} mean(?=\??$)|what year|this (?:verse|text|passage)|the author|historically|according to|which chapter|this quote|this principle|this analogy|this metaphor|what is meant by)\b",re.I)
def near(a,b):
    return len(a&b)/max(len(a|b),1)>.76

def make():
    from general import tasks
    broad=rows('general_generations')
    assert {(r['section'],r['turn']-4) for r in broad}==set(tasks()) and len(broad)==len(tasks())
    broad,excluded=prepare(broad)
    save('general_excluded',excluded)
    save('general_candidates',broad)
    web=rows('community')
    ref=corpus()
    assert ELIGIBLE<=set(ref)
    seeds=[dict(id=w['id'],question=w['question'],kind='life',turn=3,section=w['sections'][0]) for w in web]
    webkeys={w['id']:w['sections'] for w in web}
    known=set()
    tests=[set(words(x['question'])) for x in challenge()]
    held=[]
    inputs=[]
    accepted=[]
    for q in seeds+rows('candidates')+broad:
        s=q['section']
        text=q['question']
        w=tuple(words(text))
        cause=None
        if q['kind']!='life': cause='book'
        elif s not in ELIGIBLE: cause='source_context'
        elif FACT.search(text): cause='fact_or_text'
        elif invalid(text,ref[s]['answer'],'life'): cause='out_of_scope'
        elif w in known: cause='duplicate'
        elif any(near(set(w),v) for v in tests): cause='challenge_overlap'
        if cause:
            held.append(dict(q,reason=cause))
            continue
        known.add(w)
        accepted.append(q)
        for key in webkeys.get(q['id'],[s]):
            assert key in ELIGIBLE
            inputs.append(dict(q,section=key))
    assert len({x['id'] for x in accepted})==len(accepted)
    save('advice_omitted',held)
    save('advice_inputs',inputs)
    print('advice',len(accepted),'pairs',len(inputs),Counter(x['turn'] for x in accepted))
    print('omitted',Counter(x['reason'] for x in held))

def matches():
    pool=rows('advice_inputs')
    ratings=rows('advice_scores')
    scores={(r['id'],r['section']):r['score'] for r in ratings}
    assert len(scores)==len(ratings)==len(pool)
    assert set(scores)=={(q['id'],q['section']) for q in pool}
    rejected={(r['id'],r['section']) for r in rows('editorial')}
    groups=defaultdict(list)
    for r in pool:
        if (r['id'],r['section']) not in rejected: groups[r['id']].append(r)
    def score(q):return scores[q['id'],q['section']]
    # Select the strongest supplied match per prompt. Prefer human-source questions on ties.
    opts=[max(g,key=score) for g in groups.values()]
    opts.sort(key=lambda q:(-score(q),q['turn']!=3,digest(q['id'])))
    picked=[]
    cut=[]
    # Greedy all-source token overlap removal before assigning any splits.
    prior=defaultdict(list)
    for q in opts:
        terms=set(words(q['question']))
        rare=sorted(terms,key=lambda t:(len(prior[t]),t))
        if any(near(terms,x) for k in rare[:int(.24*len(terms))+1] for x in prior[k]):
            cut.append(q)
            continue
        if score(q)>=3:
            for k in terms: prior[k].append(terms)
        picked.append(q)
    save('near_duplicates',cut)
    return picked,ratings
if __name__=='__main__':make()
