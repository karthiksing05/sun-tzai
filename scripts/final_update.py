"""Use a Hub LFS copy to promote calibrated weights without storing them locally."""
from huggingface_hub import HfApi,CommitOperationCopy,CommitOperationAdd
from pathlib import Path
import json,hashlib
slug='the-art-of-when'
repo='karthiksing05/'+slug
h=HfApi()
import sys
if sys.argv[1:] != ['--publish',repo] or h.whoami()['name']!='karthiksing05':
    raise SystemExit('Explicit --publish REPOSITORY and owner login required.')
sel=json.loads(Path('work/checkpoints/runs/voice-delivery.json').read_text())
hashes=json.loads(Path('work/trained-sha.json').read_text())
source=sel['source']
target=Path('release/persona-grpo')
prev=h.model_info(repo,files_metadata=True)
remote={s.rfilename:s.lfs.sha256 for s in prev.siblings if s.rfilename.endswith('.safetensors')}
assert all(remote['checkpoints/'+k+'/adapter_model.safetensors']==v for k,v in hashes.items())
ops=[CommitOperationAdd(path_in_repo=str(f.relative_to(target)),path_or_fileobj=str(f)) for f in sorted(target.rglob('*')) if f.is_file() and not f.is_symlink() and (f.suffix in {'.md','.json','.txt','.ipynb'} or f.name=='SHA256SUMS')]
if remote['adapter_model.safetensors']!=hashes[source]:
    ops.append(CommitOperationCopy(src_path_in_repo='checkpoints/'+source+'/adapter_model.safetensors',path_in_repo='adapter_model.safetensors'))
h.create_commit(repo_id=repo,commit_message='Publish validated delivery configuration, comparison, review and demo',operations=ops,parent_commit=prev.sha)
info=HfApi(token=False).model_info(repo,files_metadata=True)
actual={s.rfilename:s.lfs.sha256 for s in info.siblings if s.rfilename.endswith('.safetensors')}
assert actual['adapter_model.safetensors']==hashes[source]
assert not info.private
import requests
for f in ['adapter_config.json','demo.ipynb','README.md','metrics/delivery.json','REVIEW.md']:
    r=requests.get(f'https://huggingface.co/{repo}/resolve/{info.sha}/{f}',timeout=35);r.raise_for_status()
    assert (target/f).read_bytes()==r.content
Path('work',slug+'.verified').write_text(info.sha)
print(info.sha,sel['selected'],len(info.siblings))
