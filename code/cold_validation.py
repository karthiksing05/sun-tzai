"""Five-fold section masking on validation only to test a fallback for sparse retrieval."""
from theme_search import similarities,order,BLEND,SLOTS
from prepare import rows,save,digest
import numpy as np,json
from pathlib import Path

def test():
    train=rows('train')
    valid=rows('validation')
    totals=np.zeros((2,2),dtype=int)
    for fold in range(5):
        def hidden(q):return int(digest(q['section']),16)%5==fold
        subset=[q for q in train if not hidden(q)]
        questions=[q for q in valid if hidden(q)]
        sections,theme,verse,nearest,center=similarities(questions,subset,fallback=False)
        unavailable=[s not in {q['section'] for q in subset} for s in sections]
        for k in [0,1]:
            if k:nearest[:,unavailable]=np.maximum(theme,verse)[:,unavailable]
            for q,c in zip(questions,order((sections,theme,verse,nearest,center),BLEND,SLOTS),strict=True):
                totals[k]+=[q['section'] in c,q['section']==c[0]]
        print(fold,totals.tolist(),flush=True)
    stats=dict(n=len(valid),original=totals[0].tolist(),with_theme_fallback=totals[1].tolist())
    Path('reports/cold-validation.json').write_text(json.dumps(stats,indent=2)+'\n')
if __name__=='__main__':test()
