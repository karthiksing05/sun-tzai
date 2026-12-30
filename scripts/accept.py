import sys,json,collections
from pathlib import Path
def read(name):return [json.loads(x) for x in open('data/voice_'+name+'.jsonl')]
s=read('transfer_scores')
p={x['id']:x for x in read('transfer_pairs')}
acc=[p[x['id']] for x in s if min(x[k] for k in ['relevance','judgment','voice','directness','transfer','distinction'])>=3 and x['originality']>=2]
print(len(s),len(acc),collections.Counter(x['distinction'] for x in s))
for i,x in enumerate(acc[int(sys.argv[1]):int(sys.argv[2])],int(sys.argv[1])):
 print(i,x['question'][:140],'/',x['other'][:120],'/',x['changed'][:135])
 print(x['shared'],'/',x['opposite'])
