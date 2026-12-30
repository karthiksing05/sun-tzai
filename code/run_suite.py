"""Resume stage by stage without sending credentials to Colab or publishing incomplete runs."""
from pathlib import Path
import sys,subprocess,json,os,time,shutil
from prepare import rows,corpus
from compare_controls import analyze
from audit import audit

DATA=Path('data')
STATE=Path('runs')
STATE.mkdir(exist_ok=True)
def call(*args):
    cmd=[sys.executable,'-u','code/'+args[0]+'.py',*args[1:]]
    print(time.strftime('%F %T'),*cmd,flush=True)
    subprocess.run(cmd,check=True)

def mark(stage,fn):
    marker=STATE/(stage+'.ok')
    if not marker.exists():
        fn()
        marker.write_text(str(time.time()))
        print('completed',stage,flush=True)

def ratings(input_name,output_name):
    call('engine','judge','--input',input_name,'--out',output_name)
    expected={(r['id'],r['section']) for r in rows(input_name)}
    actual={(r['id'],r['section']) for r in rows(output_name)}
    if expected!=actual: raise ValueError('Judge output misaligned')

def prepare():
    if len(rows('generations'))!=3*len(corpus()): raise ValueError('Incomplete teacher output')
    call('prepare')
    call('calibrate')
    call('engine','judge','--input','advice_checks','--out','advice_controls','--batch','1')
    diffs=analyze('advice_controls')
    facts=[r['score'] for r in rows('advice_controls') if r['id'].startswith('fact-')]
    print('factual checks, expected below threshold',facts,flush=True)
    if len(facts)!=8 or sum(x<3 for x in facts)<7: raise ValueError('Check factual controls')
    if sum(x>0 for x in diffs)<7: raise ValueError('Check judge calibration before training')

def datasets():
    call('split')
    audit()
    call('audit')
    call('retrieve')
    if not rows('rl'): raise ValueError('No eligible groups')

def score(label,split):
    return json.loads(Path('reports',label,split+'.json').read_text())

def best(labels):
    # Prespecify before running evaluation. Break ties by unassisted fidelity.
    def key(label):
        s=score(label,'validation')
        return (s['rank_hit'],s['raw_hit'],s['raw_is_quotation'])
    return max(labels,key=key)

def evaluate(label,adapter=None,final=False):
    flags=['--adapter',str(adapter)] if adapter else []
    if final: flags+=['--splits','test','unseen','challenge']
    call('evaluate','--label',label,*flags,*precision)

def fit(stage,start):
    extra=['--adapter',str(start)] if start else []
    if not Path('runs',stage,'epoch-2','adapter_model.safetensors').exists():
        call('train',stage,*extra,*precision)
    stages={}
    for ep in [1,2]:
        label=stage+str(ep)
        folder=Path('runs',stage,'epoch-'+str(ep))
        if not Path('reports',label,'validation.json').exists(): evaluate(label,folder)
        stages[label]=folder
    chosen=best(stages)
    print('selected',chosen,flush=True)
    return chosen,stages[chosen]

if __name__=='__main__':
    os.environ['HF_HUB_DISABLE_PROGRESS_BARS']='1'
    precision=['--quant'] if '--quant' in sys.argv else []
    from general import tasks
    if not (DATA/'generations.jsonl').exists() or len(rows('generations'))<3*len(corpus()):
        call('engine','teacher')
    if '--wait-general' in sys.argv:
        for i in range(1200):
            if len(rows('general_generations'))>=len(tasks()): break
            if 'Traceback (most recent call last)' in Path('general.log').read_text(): raise RuntimeError('Generation failed')
            time.sleep(15)
        else: raise TimeoutError('Teacher incomplete')
        time.sleep(10)
    if not (DATA/'general_generations.jsonl').exists() or len(rows('general_generations'))<len(tasks()):
        call('engine','general')
    mark('advice-prepare',prepare)
    mark('advice-pool',lambda:call('advice'))
    mark('advice-judge',lambda:ratings('advice_inputs','advice_scores'))
    mark('datasets',datasets)
    mark('theme-search',lambda:call('theme_search'))
    mark('reward',lambda:ratings('reward_inputs','rewards'))
    if '--data-only' in sys.argv: sys.exit(0)
    mark('base',lambda:evaluate('base'))
    sft,sp=fit('sft',None)
    rl,rp=fit('grpo',sp)
    selected=best([sft,rl])
    (STATE/'selection.json').write_text(json.dumps({'sft':sft,'grpo':rl,'selected':selected}))
    for label,adapter in [('base',None),(sft,sp),(rl,rp)]:
        mark(label+'-final',lambda:evaluate(label,adapter,True))
    for split in ['validation','test','challenge','unseen']: call('report','--split',split,'base',sft,rl)
    print('finished',selected,flush=True)
