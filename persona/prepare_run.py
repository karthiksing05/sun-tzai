"""Complete both writing passes, evaluate the teacher and build the corpus."""
import sys,subprocess,time,json,os
from pathlib import Path
from shared import *
from write import examples
from benchmark import CALIBRATION

def call(script,*args):
    print(time.strftime('%F %T'),script,*args,flush=True)
    subprocess.run([sys.executable,'-u',script+'.py',*args],check=True)
def grade(inp,out,*args):
    if Path('data',out+'.jsonl').exists() and len(rows(inp))==len(rows(out)):
        if {q['id']:digest(q['response']) for q in rows(inp)}=={q['id']:q['response_hash'] for q in rows(out)}:return
    call('code/engine','critic','--input',inp,'--out',out,*args)
    assert len(rows(inp))==len(rows(out))

def prepare():
    if '--wait' in sys.argv:
        total=len(examples())
        while True:
            if len(Path('data/voice_generations.jsonl').read_bytes().splitlines())>=total:break
            if 'Traceback' in Path('persona-teacher.log').read_text():raise RuntimeError('teacher failed')
            time.sleep(15)
        time.sleep(12)
    elif not Path('data/voice_generations.jsonl').exists() or len(rows('voice_generations'))<len(examples()):
        call('code/engine','persona')
    call('persona/curate')
    if rows('voice_rejected') and not Path('runs/voice-retry.ok').exists():
        call('code/engine','persona','--attempt','1')
        call('persona/curate')
        Path('runs/voice-retry.ok').write_text('complete')
    call('persona/benchmark')
    grade('voice_controls','voice_control_scores','--groups')
    c={x['id']:x for x in rows('voice_control_scores')}
    wins=sum(quality(c[f'control-{j}-0'])>quality(c[f'control-{j}-1']) for j in range(len(CALIBRATION)))
    print('control wins',wins,flush=True)
    if wins<7:raise ValueError('Calibrate critic')
    grade('voice_originals','voice_teacher_scores')
    call('persona/curate','split')
    Path('runs/voice-prepared.ok').write_text('ready')
if __name__=='__main__':
    Path('runs').mkdir(exist_ok=True)
    prepare()
    print('persona data complete')
