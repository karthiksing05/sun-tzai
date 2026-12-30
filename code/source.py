"""Build the complete numbered corpus from the unannotated 1910 Giles text."""
import hashlib, json, re, urllib.request
from pathlib import Path
from voice import verse

URL = 'https://www.gutenberg.org/cache/epub/17405/pg17405.txt'
DIGEST = '7baddd4a5442fd7ec696d4b2316c534c64762a34982c761e07988f360b7076b2'
LENGTHS = [26,20,18,20,23,34,37,14,45,31,68,22,27]

def corpus():
    p=Path('work/plain.txt')
    if not p.exists():
        p.parent.mkdir(exist_ok=True)
        p.write_bytes(urllib.request.urlopen(URL,timeout=60).read())
    if hashlib.sha256(p.read_bytes()).hexdigest()!=DIGEST:
        raise ValueError('Upstream edition changed. Review before rebuilding.')
    s=p.read_text().split('*** END OF')[0]
    chapters=re.split(r'^[IVX]+\. ',s,flags=re.M)[1:]
    assert len(chapters)==13
    for n,chapter in enumerate(chapters,1):
        title,body=chapter.split('\n',1)
        parts=re.split(r'^(\d+(?:, \d+)?)\.\s+',body,flags=re.M)
        assert not parts[0].strip()
        found=[]
        for vs,text in zip(parts[1::2],parts[2::2]):
            found.extend(map(int,vs.split(', ')))
            section=f"{n}."+vs.replace(', ','-')
            text=' '.join(text.replace('_','').split())
            assert text and '[' not in text and ']' not in text
            yield dict(section=section,chapter=n,title=title,answer=text)
        assert found==list(range(1,LENGTHS[n-1]+1))

def build():
    rows=list(corpus())
    assert len(rows)==383 and len(set(x['section'] for x in rows))==383
    Path('data').mkdir(exist_ok=True)
    Path('data/giles_original.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False)+'\n')
    rows=[dict(x,answer=verse(x['section'],x['answer'])) for x in rows]
    Path('data/verses.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False)+'\n')
    print(len(rows),'paragraphs covering',sum(LENGTHS),'numbers')
    return rows
if __name__=='__main__':
    build()
