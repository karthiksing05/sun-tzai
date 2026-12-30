import sys,json
sys.path[:0]=['persona','code']
from shared import *
sys.argv=['',0,0]
from accept import acc
edits={}
for line in Path('data/voice_revisions.txt').read_text().splitlines():
    i,*parts=line.split('|')
    assert len(parts)==4,i
    x=acc[int(i)]
    delta={k:a for k,a in zip(('other','changed','shared','opposite'),parts) if a}
    assert x['id'] not in edits
    edits[x['id']]=dict(original_hash=digest(x['shared']+x['opposite']),changes=delta)
    for a in ['shared','opposite']:
        value=delta.get(a,x[a])
        f=facts(value)
        assert not f['framed'] and not f['long_copy'] and f['complete'] and not f['repeated'],(i,value)
Path('data/voice_edits.json').write_text(json.dumps(edits,indent=2,ensure_ascii=False)+'\n')
print(len(edits),'selected',sum(bool(k['changes']) for k in edits.values()),'edited')
