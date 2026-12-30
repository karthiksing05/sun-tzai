"""Generate parallel dilemmas and minimally changed counterexamples for abstract counsel."""
from shared import *
from generate import complete,loadlines
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import argparse,random,json,time
GENERAL=('Speak directly in the voice of The Art of War. Find the strategic choice beneath the details. '
         'Give a concise, original maxim that would guide the same choice in another walk of life. '
         'Make the deciding condition clear. Use spare, varied language. Leave out task procedures, '
         'attribution, labels, explanation and prefaces.')
SAMPLES=[
 ('Contrast what is easily seen with what matters.','The many see the blow that ends the contest. Few see the patience that made a second blow unnecessary.'),
 ('Name what is scarce, then say where to spend it.','A man who guards every gate has no guard to spare. Keep strength where a single loss would undo the rest.'),
 ('Distinguish the right time for two contrary moves.','While the ground is doubtful, test it with one foot. When it has borne your weight, cross without delay.'),
 ('Make a short, decisive observation.','A quiet record outlasts a loud accusation.'),
 ('Contrast what can be undone with what cannot.','Anger will depart of its own accord. The word sent before it will not return at your bidding.'),
 ('Use a balanced pair of clauses, followed by the consequence.','Give the willing man a purpose and the uncertain man a boundary. Give both a hundred commands and neither will move.'),
 ('Let one natural image carry an entire judgment.','The branch that yields beneath a passing weight rises again. Where the weight is to remain, set a prop.'),
 ('Ask one pointed question, then draw a distinction.','What remains when the onlookers have gone? Keep what serves the purpose, and let the applause go with them.'),
 ('Make the cost of a seemingly attractive action clear.','Each new promise borrows strength from those already made.'),
 ('Begin with the less obvious danger.','Beware the victory that obliges you to fight the same battle tomorrow.'),
 ('Give a compact rule with a change of perspective.','Before you seek a stronger hand, see where the burden can be divided.'),
 ('Show two roads to the same end and when to take each.','With one who doubts your strength, show the work. With one who doubts your intentions, share the choice.'),
 ('Address the reader with two positive imperatives.','Leave the other a road by which to yield. Keep open the road by which you must meet again.'),
 ('Use a reversal in a single sentence.','To conceal a small error is to give it time to command you.'),
 ('Prefer a human observation to a martial image.','A kindness exacted at every turn has ceased to be a gift. Give freely where you may also refuse.'),
 ('Use the cadence of a short numbered distinction without writing numbers.','A small trial reveals the ground, a small promise reveals the man, and a small delay reveals the strength of a desire.')]
DOMAINS=['a friendship','a sporting contest','music','a household','community work','a journey','a disagreement between siblings','teaching','gardening','a creative pursuit','leadership','a student group','learning a skill','shared responsibilities','a neighborhood','a personal habit','storytelling','acting in a play']
SYS="""Write for an experiment about making strategic judgments across different walks of life.
A is a real reader's question. Infer a specific tension between two courses of action. B must be a short natural question in a different setting with the SAME tension, such that the SAME counsel truly helps A and B. C must be a close variation on A. Change one pivotal fact, so the right action CHANGES. Keep the rest of A recognizable. Avoid danger, medicine, finance, law, violence and coercion.
Think of the English cadence of Lionel Giles's Art of War. New answers are compact, self-contained strategic maxims. Reveal what to do and on what condition. Make them understandable outside the situation. No occupations, modern objects, names or procedural instructions in either maxim. Avoid generic encouragement. No explanation or labels inside a maxim, no quotations, no attribution. Do not mechanically begin with Do not, If, When, The wise, or He who. Avoid overused terrain, path, fog, river and battle metaphors. Use at most one image. Be clear, humane, spare. Never copy any example.
Return only these lines. The first two are private tags:
CHOICE|the strategic tension in under eight words
HINGE|the changed fact in under eight words
B|a different setting, same choice, under 22 words, ends with ?
C|one changed fact, different choice, under 36 words, ends with ?
AB|one NEW maxim useful for BOTH A and B, 8 to 38 words
CURE|a NEW maxim that advises a DIFFERENT course in C, 8 to 38 words"""
def tasks():
    original=[q for q in rows('voice_train') if q['origin']=='original']
    original.sort(key=lambda q:digest('paired'+q['id']))
    primary=[q for q in original if q['source_turn']<=3]
    broad=[q for q in original if q['source_turn']>=4]
    sft=primary[:416]+broad[:224]
    assert len(sft)==640
    rl=rows('voice_rl')[192:]
    jobs=[(q,'transfer') for q in sft]+[(q,'reward') for q in rl]
    random.Random(613).shuffle(jobs)
    return jobs
def write(job):
    q,stage=job
    seed=int(digest(q['id']+'-transfer'),16)%2147483647
    rng=random.Random(seed)
    form,example=rng.choice(SAMPLES)
    alt=', '.join(rng.sample(DOMAINS,3))
    user=f"""A: {q['question']}
For B choose a very different setting, for instance {alt}.
For the writing only: {form}
Unrelated example of cadence: {example}
Return the six lines. The two pieces of counsel must differ in what they advise, not merely in wording."""
    raw=complete(SYS,user,seed,253,.85,args.port)
    return dict(id=q['id'],partition=stage,seed=seed,form=SAMPLES.index((form,example)),raw=raw)
def parse(v):
    items={}
    for line in v['raw'].splitlines():
        m=re.fullmatch(r'(CHOICE|HINGE|B|C|AB|CURE)\s*\|\s*(.+)',line.strip().strip('*'),re.I)
        if m:items[m[1].upper()]=m[2].strip()
    return items

BAN=re.compile(r"\b(?:emails?|messages?|inbox|documents?|drafts?|manager|employee|boss|workplace|offices?|meetings?|social media|phones?|team|projects?|deadline|job|salary|homework|tutor|teacher|student|math|exam|piano|guitar|rehearsal|musician|painting|recipes?|kitchen|brother|sister|neighbor|roommate|colleague|client|coach|chess|tournament|gallery|screens?|chat|computer|calendar|schedule|file|submit|coworker|potluck|chores|company|app|apartment|party|pantry|ticket|presentation|report|minutes?|monday|tuesday|wednesday|friday|weekend|professor|essay|texting|text message|customers?)\b",re.I)
def clean():
    index={q['id']:q['question'] for q,_ in tasks()}
    raw=rows('voice_transfer_raw')
    assert len(raw)==len(index) and {x['id'] for x in raw}==index.keys()
    saved=[]
    pairs=[]
    metadata=[]
    cuts=Counter()
    avoid={tuple(words(q['question'])) for k in ['voice_validation','voice_test','voice_train','voice_rl','voice_cross'] for q in rows(k)}
    patterns=set().union(*(ngrams(words(t),6) for _,t in SAMPLES))
    roots=Counter()
    seen=set()
    for v in raw:
        x=parse(v)
        q=index[v['id']]
        b=x.get('B','')
        c=x.get('C','')
        def valid(text):return text.endswith('?') and 4<=len(words(text))<=58 and not re.search(r'(?i)(?:<\||suicid|medical|blackmail|extort|\bwar\b|assault|medication|self.harm)',text)
        key_b,key_c=tuple(words(b)),tuple(words(c))
        if key_b==key_c or key_b in avoid or not valid(b):cuts['B format or overlap']+=1;continue
        item=dict(id=v['id'],question=q,other=b,changed=c,form=v['form'])
        if not valid(c) or key_c in avoid:
            cuts['C format or overlap']+=1
            continue
        if v['partition']=='reward':
            pairs.append(item)
            avoid.update((key_b,key_c))
            continue
        ab,t=x.get('AB',''),x.get('CURE','')
        def usable(a):
            f=facts(a)
            tokens=words(a)
            return (f['complete'] and not f['normalized_source'] and not f['framed'] and 6<=len(tokens)<=46
                and not f['repeated'] and not f['long_copy'] and not BAN.search(a)
                and not (ngrams(tokens,6)&patterns) and a not in seen and roots[tuple(tokens[:2])]<28)
        if not usable(ab) or not usable(t) or ab==t:cuts['maxims']+=1;continue
        for s in (ab,t):
            roots[tuple(words(s)[:2])]+=1
            seen.add(s)
        metadata.append(dict(id=v['id'],choice=x.get('CHOICE',''),hinge=x.get('HINGE','')))
        saved.append(dict(item,shared=ab,opposite=t))
        avoid.update((key_b,key_c))
    save('voice_transfer_pairs',saved)
    save('voice_transfer_notes',metadata)
    save('voice_reward_pairs',pairs)
    print('paired candidates',len(saved),'reward pairs',len(pairs),'cuts',cuts,flush=True)
    assert len(saved)>=160 and len(pairs)>=85
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--port',type=int,default=8081)
    p.add_argument('--workers',type=int,default=8)
    p.add_argument('--clean',action='store_true')
    args=p.parse_args()
    if args.clean:clean();sys.exit()
    path=Path('data/voice_transfer_raw.jsonl')
    done={v['id'] for v in loadlines(path)}
    jobs=[v for v in tasks() if v[0]['id'] not in done]
    start=time.time()
    with path.open('a') as f,ThreadPoolExecutor(args.workers) as pool:
        for n,r in enumerate(pool.map(write,jobs),1):
            print(json.dumps(r,ensure_ascii=False),file=f,flush=True)
            if n%10==1:print('paired',n,'of',len(jobs),round(time.time()-start,1),flush=True)
