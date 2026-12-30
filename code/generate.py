"""Produce traceable questions. Only the indexed source can supply a final answer."""
import argparse, hashlib, json, random, time, concurrent.futures
from pathlib import Path
import requests

VOICES = [
    'casual language in a group chat, including short fragments',
    'a personal story with a specific awkward decision at the end',
    'a very concise question without backstory',
    'a skeptical person weighing two plausible alternatives',
    'a reflective person wondering what went wrong',
    'an experienced practitioner asking about an exception to a rule',
]
DOMAINS = ['community theatre','shared housing','studying','friendships','sports','music',
           'creative hobbies','event planning','research','mentoring','team leadership','volunteering',
           'a family reunion','learning a skill','collaboration','time management','a career change',
           'a neighborhood club','small business','a student organization','games','communication at work',
           'travel','household chores','professional development','teaching','a book club','a design project']
def prompts(row,turn):
    seed=int(hashlib.sha256((row['section']+'-'+str(turn)).encode()).hexdigest()[:8],16)%2147483647
    rng=random.Random(seed)
    domains=', '.join(rng.sample(DOMAINS,6))
    goal=('First write one question about the text itself for a reader studying the book. '
          'Prefix it with BOOK|. Then write up to four everyday questions.' if turn==0 else
          'Write up to six new everyday questions. Avoid academic questions and references to this book.')
    system="""You design questions for a literary advice collection. A fixed quotation is the entire answer.
Write natural, specific English questions varied in tone and structure. Do not give answers or explanations.
For everyday questions, the reader needs a decision that the exact quote helps with by analogy.
Do not quote, paraphrase too closely, mention war or name the principle. Use peaceful, low-stakes situations.
Exclude violence, intimidation, deception, privacy invasion, health, legal and financial advice.
If a line only works in military context or is a fragment, skip everyday questions. Never stretch an analogy.
Use one question per line ending in ? with prefix LIFE| for everyday questions. No numbering or markdown."""
    user=f"""Passage from {row['title']}:
{row['answer']}
{goal}
Try {VOICES[turn%len(VOICES)]}. Possible settings if useful: {domains}.
Use different settings for each question, under 45 words each. If none apply, return SKIP."""
    return system,user,seed

def complete(system,user,seed,limit,temp,port,grammar=None):
    prompt=f'<|turn>system\n{system}<turn|>\n<|turn>user\n{user}<turn|>\n<|turn>model\n<|channel>thought\n<channel|>'
    r=requests.post(f'http://127.0.0.1:{port}/completion',json=dict(prompt=prompt,temperature=temp,
        top_p=.94,top_k=55,seed=seed,n_predict=limit,stop=['<turn|>','<|turn>'],cache_prompt=True,
        **({'grammar':grammar} if grammar else {})),timeout=1800)
    r.raise_for_status()
    return r.json()['content'].strip()

def loadlines(p):
    return [json.loads(line) for line in Path(p).read_text().splitlines() if line.strip()] if Path(p).exists() else []

def work(item):
    row,turn=item
    system,user,seed=prompts(row,turn)
    raw=complete(system,user,seed,270,.88,args.port)
    return dict(section=row['section'],turn=turn,seed=seed,raw=raw)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--rounds',type=int,default=3)
    parser.add_argument('--port',type=int,default=8081)
    parser.add_argument('--workers',type=int,default=2)
    parser.add_argument('--out',default='data/generations.jsonl')
    parser.add_argument('--limit',type=int)
    args=parser.parse_args()
    rows=json.loads(Path('data/giles_original.json').read_text())
    # Stratify the queue across chapters so partial runs are useful for diagnosis.
    groups=[[r for r in rows if r['chapter']==n] for n in range(1,14)]
    rng=random.Random(42)
    for g in groups: rng.shuffle(g)
    order=[g[i] for i in range(max(map(len,groups))) for g in groups if i<len(g)]
    done={(r['section'],r['turn']) for r in loadlines(args.out)}
    todo=[(v,t) for t in range(args.rounds) for v in order if (v['section'],t) not in done][:args.limit]
    start=time.time()
    print('pending',len(todo),'already generated',len(done),flush=True)
    with open(args.out,'a') as out, concurrent.futures.ThreadPoolExecutor(args.workers) as pool:
        for i,result in enumerate(pool.map(work,todo),1):
            print(json.dumps(result,ensure_ascii=False),file=out,flush=True)
            print(i,result['section'],round(time.time()-start,1),result['raw'][:90],flush=True)
