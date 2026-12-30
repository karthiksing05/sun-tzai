"""Run a loopback-only teacher or judge. Use from the project root on Colab."""
import os, sys, subprocess, time, requests, concurrent.futures, glob
from pathlib import Path
from setup_teacher import get,install,MODELS
general=sys.argv[1]=='general'
mode=sys.argv[1]
role='teacher' if general or mode in ('persona','transfer') else 'judge' if mode in ('critic','assess') else mode
port='8081' if role=='teacher' else '8082'
gpu=Path('/usr/bin/nvidia-smi').exists()
mem=int(subprocess.check_output(['nvidia-smi','--query-gpu=memory.total','--format=csv,noheader,nounits'],text=True).splitlines()[0]) if gpu else 0
print('GPU MiB',mem,flush=True)
if gpu:
    if mem<=16000 and role=='teacher':
        repo,filename,rev=MODELS[role]
        MODELS[role]=(repo,filename.replace('Q4_K_M','Q3_K_M'),rev)
        if Path('teacher.path').exists() and 'Q3_K_M' not in Path('teacher.path').read_text():
            Path('teacher.path').rename('teacher4.path')
    if mem<=16000 and role=='judge':
        repo,filename,rev=MODELS[role]
        MODELS[role]=(repo,filename.replace('Q4_K_M','Q3_K_S'),rev)
        if Path('judge.path').exists() and 'Q3_K_S' not in Path('judge.path').read_text():
            Path('judge.path').rename('judge4.path')
    if not glob.glob('cu12/nvidia/cublas/lib/libcublas.so.12'):
        subprocess.run([sys.executable,'-m','pip','install','-q','--target','cu12','nvidia-cublas-cu12==12.8.4.1','nvidia-cuda-runtime-cu12==12.8.90'],check=True)
    libs=glob.glob(str(Path('cu12').resolve())+'/nvidia/*/lib')
    os.environ['LD_LIBRARY_PATH']=':'.join(libs)+':/usr/local/cuda/lib64:'+os.environ.get('LD_LIBRARY_PATH','')
with concurrent.futures.ThreadPoolExecutor(2) as pool:
    tasks=[]
    if not Path('server.path').exists(): tasks.append(pool.submit(install,'b13792',gpu))
    if not Path(role+'.path').exists(): tasks.append(pool.submit(get,role))
    for t in tasks: t.result()
slots=2 if not gpu else 32 if mem>36000 else 8
ctx=1024 if role=='teacher' else 1536
if role=='judge' and gpu and mem<=16000: slots=2
cmd=[Path('server.path').read_text(),'-m',Path(role+'.path').read_text(),'-t','5','-c',str(slots*ctx),'-np',str(slots),'--port',port,'--host','127.0.0.1','--no-warmup']
if gpu:
    devices=subprocess.check_output([cmd[0],'--list-devices'],stderr=subprocess.STDOUT,text=True)
    print(devices[-600:],flush=True)
    assert 'CUDA0' in devices, 'CUDA backend missing'
    cmd+=['-ngl','auto','-fa','on']
with open(role+'-server.log','w') as log:
    server=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT)
    Path(role+'-server.pid').write_text(str(server.pid))
    try:
        for _ in range(900):
            if server.poll() is not None:
                raise RuntimeError(Path(role+'-server.log').read_text()[-1100:])
            try:
                if requests.get(f'http://127.0.0.1:{port}/health',timeout=2).ok: break
            except requests.RequestException: pass
            time.sleep(2)
        else: raise TimeoutError('engine load')
        print('loaded',role,slots,flush=True)
        script='code/general.py' if general else 'code/generate.py' if role=='teacher' else 'code/judge.py'
        if mode=='persona':script='persona/write.py'
        if mode=='critic':script='persona/critic.py'
        if mode=='transfer':script='persona/principles.py'
        if mode=='assess':script='persona/assessor.py'
        subprocess.run([sys.executable,'-u',script,'--port',port,'--workers',str(slots),*sys.argv[2:]],check=True)
    finally:
        server.terminate()
        server.wait(60)
