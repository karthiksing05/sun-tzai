from shared import *
def build():
    triples=Path('data/voice_cross.txt').read_text().splitlines()
    assert len(triples)==32
    result=[]
    for i,line in enumerate(triples):
        a,b,c=line.split('|')
        for j,(q,second,foil) in enumerate([(a,b,c),(b,a,c),(c,'',a)]):
            result.append(dict(id=f'cross{i:02d}'+str(j),question=q,other=second,changed=foil,role='ABC'[j],panel='pair-validation' if i<8 else 'pair-test',family=i))
    assert len({tuple(words(x['question'])) for x in result})==len(result)
    assert {tuple(words(x['question'])) for x in result}.isdisjoint(tuple(words(x['question'])) for x in rows('train'))
    save('voice_cross',result)
    for split,name in [('pair-validation','bridge'),('pair-test','contrast')]:
        save('voice_'+name,[x for x in result if x['panel']==split])
    return result
if __name__=='__main__':build()
