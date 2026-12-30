"""Collect only research outputs. Credentials, logs and recovery states must stay private."""
import json,zipfile,os,sys
from pathlib import Path
PATTERNS=['data/*.jsonl','data/verses.json','data/challenge.txt','reports/*.json*',
          'reports/*/*.json*','runs/*.json','runs/*.ok','runs/*/resume.pt','runs/*/*/history.json',
          'runs/*/*/adapter_config.json','runs/*/*/adapter_model.safetensors']
def pack(target='snapshot.zip'):
    dest=Path(target)
    tmp=dest.with_suffix('.part')
    with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
        for pattern in PATTERNS:
            for f in sorted(Path('.').glob(pattern)):
                if f.is_symlink() or not f.is_file(): continue
                if f.suffix=='.jsonl':
                    data=f.read_bytes()
                    if not data.endswith(b'\n'): data=data[:data.rfind(b'\n')+1]
                    for line in data.splitlines(): json.loads(line)
                    z.writestr(str(f),data)
                else: z.write(f)
    os.replace(tmp,dest)
    print(dest.stat().st_size,flush=True)
if __name__=='__main__': pack(*sys.argv[1:])
