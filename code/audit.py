"""Audit cardinality, target provenance, duplicates and exact challenge overlap."""
from collections import Counter
from prepare import corpus,rows,words,challenge
from scope import ELIGIBLE
from voice import has_frame
from pathlib import Path
import json

def audit(require_complete=True):
    index=corpus()
    g=rows('generations')
    seen={(r['section'],r['turn']) for r in g}
    assert len(seen)==len(g)
    missing=[(s,t) for t in range(3) for s in index if (s,t) not in seen]
    if require_complete and missing: raise ValueError(f'{len(missing)} teacher jobs still pending')
    report={'source_sections':len(index),'teacher_jobs':len(g),'pending':len(missing)}
    banned={tuple(words(q['question'])) for q in challenge()}
    if require_complete:
        encountered=set()
        groups=set()
        cold=set()
        for split in ['unseen','train','validation','test']:
            qs=rows(split)
            local_groups={(q['section'],q['turn']) for q in qs}
            assert not groups&local_groups
            groups.update(local_groups)
            for q in qs:
                qid=tuple(words(q['question']))
                assert qid not in encountered and qid not in banned
                encountered.add(qid)
                assert q['judge_score']>=3 and q['answer']==index[q['section']]['answer']
                assert not has_frame(q['answer'])
                assert q['kind']=='life' and q['section'] in ELIGIBLE
                if split=='unseen': cold.add(q['section'])
                else: assert q['section'] not in cold
            report[split]={'size':len(qs),'community':sum(q['turn']==3 for q in qs),'broad':sum(q['turn']>=4 for q in qs),'situational':sum(q['turn']<3 for q in qs),'sections':len({x['section'] for x in qs}),
                           'kind':dict(Counter(x['kind'] for x in qs)),
                           'chapters':dict(Counter(index[x['section']]['chapter'] for x in qs))}
        assert len(report['train']['chapters'])==13
    print(json.dumps(report,indent=2))
    return report
if __name__=='__main__':
    Path('reports').mkdir(exist_ok=True)
    Path('reports/coverage.json').write_text(json.dumps(audit(),indent=2)+'\n')
