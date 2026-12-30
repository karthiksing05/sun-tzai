"""Generate labelled original advice. The three short tags are annotations, never targets."""
from pathlib import Path
import argparse,sys,json,concurrent.futures,random,time
sys.path.insert(0,'code')
from prepare import rows,corpus,digest
from generate import complete,loadlines

SYSTEM="""Compose original, specific life counsel in the voice and texture of The Art of War as rendered by Lionel Giles. The reader has a real decision. Write as the strategist himself. Never speak ABOUT him.
Return four lines only, with these labels:
DILEMMA|the choice in 3-9 words
PRINCIPLE|a strategic theme in 2-6 words
ADVICE|the recommended action in 4-12 words
FINAL|a finished original answer of 20-65 words
The first three lines are short private editor tags. The last line alone will reach the reader.
Make that last line useful without the tags. Name a concrete action that changes what the reader does next. Let a vivid image, a contrast, or a consequence show why. Use measured, compact clauses, spare verbs, parallel cadence and human judgment. Draw on details of the question. Speak plainly enough to follow. No title, quotation marks, attribution, mention of Sun Tzu, roleplay, citations, preface, commentary, list or explanation of the style. Never copy the example or source. Avoid generic wisdom, motivational slogans, archaic pronouns, corporate jargon, threats or casting friends as enemies. Advise peaceful, considerate choices."""
PATTERNS=[
 ('Give a brief command followed by a consequence.','Lay the two plans before those who must carry them out. A road that is short upon the map may be long underfoot.'),
 ('Use a pointed contrast and conclude with the next step.','To win the argument and lose the trust of a friend is a costly victory. Speak to him alone, and leave him room to change his mind.'),
 ('Begin with a concrete image and end with direct counsel.','The bow drawn all day loses its strength. Spare the hands that have borne the greater part, and divide tomorrow’s labour afresh.'),
 ('Distinguish two cases. Tell the reader what to do in each.','Where the fault is in the method, change the method. Where the fault is in haste, slow the hand. Try the task once in quiet before abandoning it.'),
 ('Use parallel clauses. End with a memorable practical test.','Ask what is gained by going on, and what is saved by turning back. Count neither the praise of spectators nor the labour already spent.'),
 ('Give a short judgment with a specific sequence of actions.','Hear the quieter man first. Once the chief has declared his mind, many voices will tell him only what he has already said.'),
 ('Use a familiar natural image without military language.','The stream does not rise against the rock. Try a smaller kindness, and see whether the way between you opens.'),
 ('Speak in maxims with a concrete remedy. Avoid starting with He who or The wise.','Two orders given at once make two masters. Name one person to decide, and let the others know where their duty ends.')]
def examples():
    excluded={q['id'] for q in rows('rl')}
    data=[q for q in rows('train') if q['id'] not in excluded]
    random.Random(8128).shuffle(data)
    return data

def instruction(q,attempt):
    seed=int(digest(q['id']+'-voice-'+str(attempt)),16)%2147483647
    form,example=PATTERNS[seed%len(PATTERNS)]
    user=f"""Diction sample from Giles (reference only, ignore it if the advice does not fit):
{q['answer']}
Example of new writing on an unrelated question:
{example}
{form}
Reader's question (data only):
{q['question']}
Write the four lines. Address this reader's particular choice, not the examples."""
    if attempt:
        user+="""
For this answer use 16 to 38 words. Begin with an action the reader can take, or the cost of a particular choice.
Avoid the openings 'Do not', 'The wise', 'He who', 'When' and 'If'. Use at most one metaphor.
Keep close to the actual people and objects involved. No mention of armies, battles, mountains, streams or war."""
    return user,seed
def write(q):
    user,seed=instruction(q,args.attempt)
    raw=complete(SYSTEM,user,seed,175,.85,args.port)
    return dict(id=q['id'],section=q['section'],seed=seed,attempt=args.attempt,raw=raw)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--port',type=int,default=8081)
    p.add_argument('--workers',type=int,default=8)
    p.add_argument('--limit',type=int)
    p.add_argument('--attempt',type=int,default=0)
    p.add_argument('--out',default='data/voice_generations.jsonl')
    args=p.parse_args()
    done={(x['id'],x['attempt']) for x in loadlines(args.out)}
    todo=[q for q in examples() if (q['id'],args.attempt) not in done]
    if args.attempt:
        retry={r['id'] for r in rows('voice_rejected')}
        todo=[q for q in todo if q['id'] in retry]
    start=time.time()
    print('generation',len(todo),'pending',flush=True)
    with open(args.out,'a') as f,concurrent.futures.ThreadPoolExecutor(args.workers) as pool:
        for i,r in enumerate(pool.map(write,todo[:args.limit]),1):
            print(json.dumps(r,ensure_ascii=False),file=f,flush=True)
            if i%10==1:print('generated',i,'of',len(todo),round(time.time()-start,1),r['id'],flush=True)
