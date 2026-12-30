import sys,json,hashlib
from pathlib import Path
sys.path[:0]=['persona','code','release/space']
from infer import CADENCE
from principles import GENERAL
from adapter import export
stage=sys.argv[1]
assert stage in ('sft','grpo')
slug='the-art-of-when' if stage=='grpo' else 'art-of-war-gemma-4-e4b-persona-sft'
model=Path('release/persona-'+stage)
rev=Path('work/'+slug+'.verified').read_text().strip()
sha=json.loads(Path('work/trained-sha.json').read_text())[json.loads(Path('work/checkpoints/runs/voice-delivery.json').read_text())['source']] if stage=='grpo' else json.loads(Path('work/art-of-war-gemma-4-e4b-persona-sft.manifest').read_text())['adapter_model.safetensors']
cadence=stage=='sft' or json.loads(Path('work/checkpoints/runs/voice-delivery.json').read_text())['calibrated']
d=dict(repo='karthiksing05/'+slug,revision=rev,sha256=sha,instruction=CADENCE if cadence else GENERAL)
Path('release/space/edition.json').write_text(json.dumps(d,indent=2)+'\n')
print(stage,sha[:12],len(d['instruction']))
