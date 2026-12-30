from calibrate import pairs
from prepare import rows
def analyze(name='check_scores'):
    values={(x['id'],x['section']):x['score'] for x in rows(name)}
    diffs=[]
    for n,(q,yes,no) in enumerate(pairs):
        positive,negative=(values[(f'control-{n}',s)] for s in [yes,no])
        diffs.append(positive-negative)
        print(yes,no,positive,negative,q[:48])
    print('Wins',sum(v>0 for v in diffs),'ties',sum(v==0 for v in diffs),'losses',sum(v<0 for v in diffs))
    return diffs
if __name__=='__main__': analyze()
