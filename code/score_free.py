"""Compute exact and formatting-tolerant checks without counting paraphrases."""
from collections import Counter
from prepare import corpus,words
import json,sys
def score(path):
    logs=[json.loads(x) for x in open(path)]
    src=corpus()
    index={tuple(words(q['answer'])):s for s,q in src.items()}
    formatted=[index.get(tuple(words(r['raw']))) for r in logs]
    accepted=[s in q['accepted'] for s,q in zip(formatted,logs)]
    return dict(n=len(logs),exact=sum(r['raw_is_quotation'] for r in logs),
                exact_hit=sum(r['raw_hit'] for r in logs),normalized=sum(bool(s) for s in formatted),
                normalized_hit=sum(accepted),most_frequent=Counter(x['raw'] for x in logs).most_common(1))
if __name__=='__main__':
    print(json.dumps(score(sys.argv[1]),ensure_ascii=False,indent=2))
