"""Validate teacher rows and keep a record of every exclusion."""
from scope import STUDY_ONLY
from voice import verse
from collections import Counter, defaultdict
from pathlib import Path
import hashlib, json, re, unicodedata
from difflib import SequenceMatcher

DATA=Path('data')
def rows(name):
    return [json.loads(x) for x in (DATA/(name+'.jsonl')).read_text().splitlines() if x.strip()]

def save(name,records):
    (DATA/(name+'.jsonl')).write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in records))

def corpus():
    return {x['section']:dict(x,answer=verse(x['section'],x['answer']))
            for x in json.loads((DATA/'verses.json').read_text())}

def words(text):
    return re.findall(r"[a-z0-9]+",unicodedata.normalize('NFKD',text.casefold()))

def digest(s): return hashlib.sha256(s.encode()).hexdigest()[:16]

def challenge():
    for l in (DATA/'challenge.txt').read_text().splitlines():
        refs,q=l.split('|')
        yield dict(id='c-'+digest(q),question=q,accepted=refs.split(','),kind='book' if 'history reading group' in q else 'life')

def invalid(q,answer,kind):
    if not 4<=len(words(q))<=65 or not q.endswith('?') or '<|' in q: return 'format'
    if kind=='life':
        if re.search(r'\b(war|warfare|enemy|enemies|tzu|soldiers?|spies|espionage|assault|stalk|blackmail|sabotage|extort|violence|self.harm|suicide|medical|medication|divorce|lawyer|invest(?:ing|ment)?|debt|diagnos\w*)\b',q,re.I): return 'topic'
        if SequenceMatcher(None,words(q),words(answer),autojunk=False).find_longest_match().size>=5: return 'quote_leak'
    return ''

def prepare(records):
    src=corpus()
    kept,cut=[],[]
    known=set()
    buckets=defaultdict(list)
    for rec in sorted(records,key=lambda r:(r['turn'],r['section'])):
        sec=rec['section']
        for ln in rec['raw'].splitlines():
            m=re.match(r'^\W*(?:\d+[.)]\s*)?[* ]*(LIFE|BOOK)\s*\|\s*(.*)$',ln,re.I)
            if not m: continue
            kind,q=m.group(1).lower(),m.group(2).strip(' *“”"')
            key=' '.join(words(q))
            reason=invalid(q,src[sec]['answer'],kind)
            if kind=='life' and sec in STUDY_ONLY: reason='literary_context_only'
            if key in known: reason='duplicate'
            tokens=set(words(q))
            if not reason and any(len(tokens&b)/len(tokens|b)>.72 for b in buckets[sec]): reason='near_duplicate'
            result=dict(id=digest(sec+'|'+q),section=sec,question=q,kind=kind,turn=rec['turn'])
            if reason: cut.append(dict(result,reason=reason))
            else:
                known.add(key)
                buckets[sec].append(tokens)
                kept.append(result)
    assert len(kept)==len(set(x['id'] for x in kept))
    return kept,cut

if __name__=='__main__':
    records=rows('generations')
    kept,cut=prepare(records)
    save('candidates',kept)
    save('excluded',cut)
    save('challenge',challenge())
    print('kept',Counter(x['kind'] for x in kept),'rejected',Counter(x['reason'] for x in cut))
    for kind in ['book','life']:
        keys={x['section'] for x in kept if x['kind']==kind}
        print(kind,len(keys),'sections',list(corpus().keys()-keys)[:15])
