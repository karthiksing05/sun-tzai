"""Second teacher pass. Broad dilemmas where the passage can stand on its own."""
import argparse, random, json, concurrent.futures, time, hashlib
from prepare import corpus
from generate import complete,loadlines
from scope import ADVICE

ANGLES=[
'Use short everyday questions about what I should do next. Convey what is at stake in a few words.',
'Ask whether to keep doing something or change course. Give both choices a fair hearing.',
'Write like a friend asking for help with a recurring personal struggle. Focus on a decision I can make.',
'Ask for advice about handling a difference with other people or making a choice together.',
'Ask what I can do about my own habits, doubts, expectations or mistakes.',
'Ask how to recognize when to act, wait, try something else, or let go.',
'Use short, casual questions a person would type when feeling stuck. Keep the dilemma clear.',
'Write reflective questions about what to value and how to choose when there is no perfect answer.',
]
def tasks():
    src=corpus()
    assert ADVICE<=set(src)
    order=sorted(ADVICE)
    random.Random(482).shuffle(order)
    return [(s,t) for t in range(len(ANGLES)) for s in order]

def write(job):
    s,t=job
    seed=int(hashlib.sha256(f'general-{s}-{t}'.encode()).hexdigest()[:7],16)
    system="""Write general life advice QUESTIONS. A fixed passage will be the entire answer.
Make each question useful to many people in different circumstances. Ask directly for guidance in the
first person, in plain modern English. One familiar human dilemma per question, in 6 to 18 words.
No settings, job titles, hobbies, named places, objects, events, activities, technical jargon, numbers
or backstories. Avoid specific tasks. Ask about choices, emotions, effort, goals, trust, mistakes, time,
friendship, responsibility, conflict or change. Avoid high stakes, health, money, law, harm or manipulation.
Do not mention the passage, its author, history, war, enemies or military metaphors. Do not quote the answer.
The passage should suggest a useful response without needing an explanation. Do not force an analogy.
Return up to six varied questions, each on its own line starting LIFE| and ending ? No explanations."""
    user='The entire answer is:\n'+index[s]['answer']+'\n\n'+ANGLES[t]+'\nIf this angle does not fit, use a better one or return SKIP.'
    raw=complete(system,user,seed,185,.93,args.port)
    return dict(section=s,turn=t+4,seed=seed,raw=raw)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--port',type=int,default=8081)
    p.add_argument('--workers',type=int,default=2)
    p.add_argument('--out',default='data/general_generations.jsonl')
    p.add_argument('--limit',type=int)
    args=p.parse_args()
    start=time.time()
    index=corpus()
    done={(r['section'],r['turn']-4) for r in loadlines(args.out)}
    todo=[v for v in tasks() if v not in done][:args.limit]
    print('pending',len(todo),flush=True)
    with open(args.out,'a') as f,concurrent.futures.ThreadPoolExecutor(args.workers) as pool:
        for i,r in enumerate(pool.map(write,todo),1):
            print(json.dumps(r,ensure_ascii=False),file=f,flush=True)
            if i%10==1: print(i,r['section'],round(time.time()-start,1),r['raw'][:90],flush=True)
