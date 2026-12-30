"""Small qualitative panel outside the checkpoint-selection benchmark."""
from pathlib import Path
from prepare import rows,save,words,digest
import random
if __name__=='__main__':
    from theme_search import search
    questions=[dict(question=q,id='u-'+digest(q)) for q in Path('data/field.txt').read_text().splitlines()]
    training=rows('train')
    assert {tuple(words(x['question'])) for x in questions}.isdisjoint(tuple(words(x['question'])) for x in training)
    for q,c in zip(questions,search(questions,training),strict=True):
        random.Random(digest(q['id']+'-order')).shuffle(c)
        q['candidates']=c
    save('field',questions)
