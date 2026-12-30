"""Fetch pinned GGUF weights and verify an official llama.cpp distribution."""
from pathlib import Path
import hashlib, os, tarfile, requests, subprocess, json, sys
from huggingface_hub import hf_hub_download
MODELS = {
    'teacher': ('unsloth/gemma-4-26B-A4B-it-GGUF', 'gemma-4-26B-A4B-it-UD-Q4_K_M.gguf', 'c099eb48e663fd284577b04978a94ffccb261841'),
    'judge': ('unsloth/gemma-4-31B-it-GGUF', 'gemma-4-31B-it-Q4_K_M.gguf', 'c1ac76e99d5513b141e8adde7288b85c3f9c32ec')
}
def get(role):
    repo,file,rev=MODELS[role]
    path=hf_hub_download(repo,file,revision=rev)
    Path(role+'.path').write_text(path)
    print('ready',role,file,flush=True)

def install(version='b13792',gpu=False):
    base='https://api.github.com/repos/ggml-org/llama.cpp/releases/'
    r=requests.get(base+('latest' if version=='latest' else 'tags/'+version),timeout=30)
    r.raise_for_status()
    data=r.json()
    assets=[a for a in data['assets'] if 'bin-ubuntu-' in a['name']]
    print(data['tag_name'],[a['name'] for a in assets],flush=True)
    suffix='cuda-12.8-x64' if gpu else 'x64'
    a=next(a for a in assets if a['name']==f'llama-{version}-bin-ubuntu-{suffix}.tar.gz')
    src=requests.get(a['browser_download_url'],timeout=120)
    src.raise_for_status()
    assert 'sha256:'+hashlib.sha256(src.content).hexdigest()==a['digest']
    Path('llama.tar.gz').write_bytes(src.content)
    with tarfile.open('llama.tar.gz') as f:
        f.extractall('llama',filter='data')
    server=next(Path('llama').rglob('llama-server')).resolve()
    Path('server.path').write_text(str(server))
    print(subprocess.run([server,'--version'],capture_output=True,text=True).stderr)
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg.startswith('bin'): install(arg.partition('=')[2] or 'b13792', 'cuda' in arg)
        else: get(arg)
