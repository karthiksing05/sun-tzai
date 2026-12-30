"""Generate blind review sheets and held-out comparison tables without disclosing phase labels."""
from pathlib import Path
from prepare import digest,save,rows
import argparse,json,random,statistics

def table(phases,split):
    replies={}
    for p in phases:
        path=Path('reports')/p/(split+'.jsonl')
        replies[p]={r['id']:r for r in (json.loads(x) for x in path.read_text().splitlines())}
    ids=sorted(replies[phases[0]])
    assert all(sorted(v)==ids for v in replies.values())
    rng=random.Random(1910)
    blind=[]
    reveal=[]
    for i in ids:
        first=replies[phases[0]][i]
        assert all(result[i]['question']==first['question'] for result in replies.values())
        answers={}
        for p in phases:
            for mode in ['raw','quote','bare']:
                response=replies[p][i].get(mode)
                if response is None: continue
                answers.setdefault(response,[]).append([p,mode])
        options=list(answers)
        rng.shuffle(options)
        for a in options:
            code=digest(str(rng.random())+i)
            blind.append(dict(id=code,question=first['question'],answer=a))
            reveal.append(dict(id=code,question_id=i,origins=answers[a]))
    Path('reports').mkdir(exist_ok=True)
    for kind,records in [('blind',blind),('key',reveal)]:
        Path('reports',split+'-'+kind+'.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in records))
    for p in phases:
        results=list(replies[p].values())
        print(p,len(results),{k:round(statistics.mean(int(x[k]) for x in results),3)
              for k in ['nearest_hit','retrieved','rank_hit','raw_is_quotation','raw_hit']})
    for p in phases[1:]:
        for metric in ['rank_hit','raw_is_quotation','raw_hit']:
            delta=[int(replies[p][i][metric])-int(replies[phases[0]][i][metric]) for i in ids]
            bootstrap=sorted(statistics.mean(rng.choices(delta,k=len(delta))) for j in range(2000))
            print(p,metric,'paired difference vs',phases[0],round(statistics.mean(delta),3),
                  '95% paired bootstrap interval',round(bootstrap[49],3),round(bootstrap[1949],3))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--split',default='challenge')
    p.add_argument('phases',nargs='+')
    a=p.parse_args()
    table(a.phases,a.split)
