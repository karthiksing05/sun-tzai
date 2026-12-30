"""An independent unassisted 4-bit MLX baseline for Apple Silicon."""
import json,time,sys
from pathlib import Path
from huggingface_hub import snapshot_download
from mlx_lm import load,generate
import mlx.core as mx
from prepare import rows
import policy
LEGACY_DIRECT='Answer with one exact passage from Sun Tzu’s The Art of War in the 1910 Lionel Giles translation. Output only the quotation.'
from policy import prompt
MODEL='mlx-community/gemma-4-e4b-it-4bit'
REV='475b9088d29754a3379866cf5aeb6b41acd313c2'

if __name__=='__main__':
    start=time.time()
    pilot='--broad' not in sys.argv
    if pilot: policy.DIRECT=LEGACY_DIRECT
    target=Path('reports/mlx-base.jsonl' if pilot else 'reports/mlx-broad.jsonl')
    target.parent.mkdir(exist_ok=True)
    done={json.loads(x)['id'] for x in target.read_text().splitlines()} if target.exists() else set()
    mx.set_cache_limit(256*1024*1024)
    model,tok=load(snapshot_download(MODEL,revision=REV,allow_patterns=['*.safetensors','*.json','*.model','*.jinja']))
    print('loaded',time.time()-start,flush=True)
    refs={r['answer']:r['section'] for r in json.loads(Path('data/giles_original.json' if pilot else 'data/verses.json').read_text())}
    with target.open('a') as f:
        for q in rows('pilot_challenge' if pilot else 'challenge'):
            if q['id'] in done: continue
            raw=generate(model,tok,prompt=prompt(tok,q),max_tokens=192,verbose=False).strip()
            key=refs.get(raw)
            result=dict(q,raw=raw,raw_section=key,raw_is_quotation=bool(key),raw_hit=key in q['accepted'])
            print(json.dumps(result,ensure_ascii=False),file=f,flush=True)
            print(round(time.time()-start,1),q['id'],key,raw[:70],flush=True)
