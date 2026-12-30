from pathlib import Path
import os,json,urllib.request,tempfile,shutil,re,hashlib
from adapter import export
os.chdir(Path(__file__).resolve().parent)
cfg=json.loads(Path('new.json').read_text())
assert re.fullmatch('karthiksing05/(art-of-war-gemma-4-e4b-persona-sft|the-art-of-when)',cfg['repo'])
assert re.fullmatch('[a-f0-9]{40}',cfg['revision'])
with tempfile.TemporaryDirectory() as d:
    for name in ['adapter_config.json','adapter_model.safetensors']:
        url='https://huggingface.co/'+cfg['repo']+'/resolve/'+cfg['revision']+'/'+name
        with urllib.request.urlopen(url,timeout=70) as source,open(Path(d,name),'wb') as f:shutil.copyfileobj(source,f)
    assert export(d,'new.gguf')==cfg['sha256']
    os.replace('new.gguf','counsel.gguf')
    os.replace('new.json','edition.json')
print('pinned',cfg['repo'],cfg['revision'])
