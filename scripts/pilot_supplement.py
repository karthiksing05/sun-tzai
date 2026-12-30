"""Regrade changed text and match reviewed public prompts to specific source spans."""
from pathlib import Path
import json
from prepare import rows,save,corpus
from scope import STUDY_ONLY
from voice import has_frame

def inputs():
    src=corpus()
    original={x['section']:x['answer'] for x in json.loads(Path('data/giles_original.json').read_text())}
    changed={k for k in src if src[k]['answer']!=original[k]}
    review=[q for q in rows('candidates') if q['section'] in changed]
    by_web=[]
    for item in rows('community'):
        for s in item['sections']:
            assert s not in STUDY_ONLY and not has_frame(src[s]['answer'])
            by_web.append(dict(id=item['id'],question=item['question'],section=s,kind='life',turn=3))
    save('supplement',by_web+review)
    print(len(changed),'cleaned passages,',len(review),'targets to regrade,',len(by_web),'community pairs')

def matched():
    scores={(r['id'],r['section']):r['score'] for r in rows('supplement_scores')}
    if set(scores)!={(q['id'],q['section']) for q in rows('supplement')}:
        raise ValueError('Incomplete supplementary judging')
    accepted=[]
    for item in rows('community'):
        i=item['id']
        sec=max(item['sections'],key=lambda s:scores[i,s])
        if scores[i,sec]>=3:
            accepted.append(dict(id=i,question=item['question'],section=sec,kind='life',turn=3))
    return accepted,scores
if __name__=='__main__': inputs()
