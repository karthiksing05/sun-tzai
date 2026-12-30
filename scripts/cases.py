import json,sys
from pathlib import Path
src=Path('reports/voice')
def case(k,i):
    x=list(map(json.loads,open(src/(k+'.jsonl'))))[i]
    assert not x['framed'] and not x['truncated']
    return dict(question=x['question'],answer=x['response'],checkpoint=k,row=i+1)
if len(sys.argv)>1:items=[case(*[s.partition(':')[0],int(s.partition(':')[2])]) for s in sys.argv[1:]]
else:items=[case('abstract2-bridge',i) for i in [4,20,9,23,1,14]]+[case('sft2-validation',i) for i in [41,35,5]]
Path('release/space/examples.json').write_text(json.dumps(items,indent=2,ensure_ascii=False)+'\n')
