"""Validation-only choice of inference strength. Execute after sequence.py."""
import json,os,sys,shutil,statistics
from pathlib import Path
from shared import *
from run import blind,REPORT,RUN,call
from sequence import judge,seen

def locate(k):
    if k=='base':return 'base'
    if k.startswith('grpo'):return RUN/('voice_'+k)/'epoch-1'
    return RUN/('voice_'+k[:-1])/('epoch-'+k[-1])
def adjusted(label,k,alpha):
    if k=='base' or alpha==32:return locate(k)
    original=locate(k)
    root=RUN/'scales'/label
    root.mkdir(parents=True,exist_ok=True)
    cfg=json.loads((original/'adapter_config.json').read_text())
    assert cfg['r']==16 and cfg['lora_alpha']==32
    cfg['lora_alpha']=alpha
    (root/'adapter_config.json').write_text(json.dumps(cfg,indent=2)+'\n')
    shutil.copyfile(original/'adapter_model.safetensors',root/'adapter_model.safetensors')
    return root
def decode(k,adapter,split):
    n={'bridge':48,'contrast':144,'test':168}[split]
    if seen('voice_'+k+'_'+split)!=n:
        call('persona/infer',k,str(adapter),split,'--calibrated')
    assert seen('voice_'+k+'_'+split)==n
def main():
    prior=json.loads((RUN/'voice-selection.json').read_text())
    candidates={'control':('base',0),'supervised16':(prior['sft'],16),'supervised32':(prior['sft'],32),
                'strategy8':('grpo2',8),'strategy16':('grpo2',16),'strategy24':('grpo2',24),'strategy32':('grpo2',32)}
    adapters={k:adjusted(k,*spec) for k,spec in candidates.items()}
    for k,path in adapters.items():decode(k,path,'bridge')
    scores=judge(adapters,'bridge','calibration')
    eligible=[prior['sft'],prior['abstract'],'grpo2']+[k for k in candidates if k!='control']
    # Reuse the common rubric, with an explicit additional weight for getting BOTH cases right.
    rank={}
    for label in eligible+['control']:
        m=json.loads((REPORT/(label+'-bridge.json')).read_text())
        g=m['guided']
        both=(g['both_transfer']+g['both_distinguish'])/(2*g['families'])
        rank[label]=round(.80*m['selection']+.20*both,6)
    best=max(eligible,key=rank.get)
    model,alpha=candidates.get(best,(best,32))
    config=dict(selected=best,source=model,alpha=alpha,calibrated=best in candidates,
                candidates=candidates,rank=rank,validation=scores,initial=prior['selected'])
    (RUN/'voice-delivery.json').write_text(json.dumps(config,indent=2)+'\n')
    print('delivery selected',config,flush=True)
    finalists={k:locate(k) for k in [prior['sft'],prior['abstract'],'grpo2']}
    if best in candidates:
        for split in ['contrast','test']:
            decode(best,adapters[best],split)
            judge({best:adapters[best]},split,'delivery_'+split)
        finalists[best]=adapters[best]
    blind(finalists)
    print('finished calibration',best,flush=True)
if __name__=='__main__':main()
