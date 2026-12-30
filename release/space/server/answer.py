"""One bounded text-only request in a private, persistent CPU Sandbox."""
import os,sys,subprocess,json,urllib.request,re,time,fcntl,signal,unicodedata
from pathlib import Path
from topics import record
root=Path(__file__).resolve().parent
def respond(result):
    print(json.dumps(result,ensure_ascii=False),flush=True)
def good(text):
    t=''.join(c for c in unicodedata.normalize('NFKD',text) if not unicodedata.combining(c)).lower()
    return (4<=len(t.split())<=86 and t[-1:] in ['.','!','?'] and not re.search(
        r'(?:[<>|#*]|\bsun\s*(?:tzu|zi|tsu)|the art of war|master sun|if i were|i would say|as (?:an? )?(?:ai|language model|strategist)|the answer is|the following|(?:dilemma|reasoning|thought|principle|analysis|final|advice|answer|chapter|strategy)\s*[:|]|[\u4e00-\u9fff]|^["“]|^here (?:is|are)|^according to|^\d+[.)]|\n\s*[-•])',t))
def reserve(path,now):
    """Called under the existing request lock. No user or question data."""
    recent=json.loads(path.read_text()) if path.exists() else []
    recent=[t for t in recent if t>now-3600]
    if len(recent)>=12:
        return max(1,3600-(now-recent[0]))
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(recent+[now]))
    os.replace(tmp,path)
    return 0

def main():
    if len(sys.argv)==1:
        q=sys.stdin.buffer.read(4097).decode('utf-8').strip()
    else:
        # Support the previous API during the rolling deployment.
        if not re.fullmatch(r'[a-f0-9]{32}',sys.argv[1]):raise ValueError('request')
        file=Path('/tmp')/(sys.argv[1]+'.txt')
        try:q=file.read_text().strip()
        finally:file.unlink(missing_ok=True)
    assert 4<=len(q)<=550 and not re.search('[<>|]',q)
    os.chdir(root)
    with open('request.lock','a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return respond(dict(error='busy'))
        return run_locked(q)

def run_locked(q):
    wait=reserve(Path('starts.json'),int(time.time()))
    if wait:return respond(dict(error='capacity',retry=wait))
    cfg=json.loads(Path('edition.json').read_text())
    host='http://127.0.0.1:8317'
    env=dict(os.environ,LD_LIBRARY_PATH=str(root/'cpu'),OMP_NUM_THREADS='4')
    cmd=['cpu/llama-server','-m','gemma.gguf','--lora','counsel.gguf','-c','1536','-t','4','-tb','4','-np','1',
         '--host','127.0.0.1','--port','8317','--no-webui','--no-warmup','--log-disable']
    signal.signal(signal.SIGTERM,lambda *_:sys.exit(1))
    with subprocess.Popen(cmd,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL) as p:
        try:
            for j in range(350):
                if p.poll() is not None:raise RuntimeError('startup')
                try:
                    with urllib.request.urlopen(host+'/health',timeout=2) as f:
                        if f.status==200:break
                except OSError:time.sleep(.2)
            else:raise TimeoutError()
            prompt='<|turn>system\n'+cfg['instruction']+'<turn|>\n<|turn>user\n'+q+'<turn|>\n<|turn>model\n'
            for i in range(3):
                body=dict(prompt=prompt,temperature=[0,.54,.7][i],top_p=.92,seed=426+i,n_predict=122,stop=['<turn|>','<|turn>'],cache_prompt=True)
                request=urllib.request.Request(host+'/completion',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
                with urllib.request.urlopen(request,timeout=108) as response:r=json.load(response)
                text=r['content'].strip()
                if good(text) and r.get('stop_type')!='limit':
                    try:record(q)
                    except (OSError,ValueError,TypeError,AttributeError):
                        print('Topic counter unavailable',file=sys.stderr)
                    return respond(dict(answer=text,revision=cfg['revision']))
            respond(dict(error='format'))
        finally:
            p.terminate()
            try:p.wait(3)
            except subprocess.TimeoutExpired:p.kill()
if __name__=='__main__':main()
