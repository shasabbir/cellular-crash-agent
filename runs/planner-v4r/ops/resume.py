"""Windows campaign supervisor. No scientific code changes. Resume from the workspace root."""
from pathlib import Path
import ctypes,os,sys,msvcrt,json,subprocess as sp,hashlib,datetime,time,traceback,urllib.request,shutil
ops=Path(__file__).resolve().parent
base=ops.parent
os.chdir(base.parents[1])
guard=(ops/'supervisor.lock').open('a+b')
guard.seek(0)
msvcrt.locking(guard.fileno(),msvcrt.LK_NBLCK,1)
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def tag():return datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
def read(p):return json.loads(p.read_bytes())
def save(p,d):
    q=p.with_suffix('.tmp-supervisor')
    with q.open('w') as f:
        json.dump(d,f,indent=2);f.flush();os.fsync(f.fileno())
    for _ in range(20):
        try:os.replace(q,p);return
        except PermissionError:time.sleep(.1)
    os.replace(q,p)
def log(msg):
    with (ops/'events.log').open('a') as f:print(utc(),msg,file=f,flush=True)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
wsl=['wsl','-d','EcoStreamUbuntu','--cd','/mnt/d/Sabbir/M/cellular-crash-agent','--']
py=wsl+['.work/llm-env/bin/python']
flags=dict(creationflags=sp.CREATE_NO_WINDOW)
seal=read(Path("runs/final-campaign/ops/authorization.json"))['final_protocol']['seal']
protocol=read(Path('runs/final-protocol-v4/lock.json'))
if protocol['seal']!=seal:raise RuntimeError('wrong lock')
stages=protocol['stages']
workers=dict(nominal=12,diagnostics=4,companion=4,ablation=1,robustness=3,scale=2,alternate=1)
def server():
    exe=Path('.work/llm/runtime/llama-server.exe')
    if sha(exe)!=read(Path('runs/pre-main-readiness/pre-main-llm-server-launch.json'))['executable_sha256']:raise RuntimeError('runtime')
    aliases=set()
    for key in ('primary_llm','alternate'):
        m=protocol[key];aliases.add(m['alias'])
        if sha(Path('.work/llm/models')/(m['alias']+'.gguf'))!=m['sha256']:raise RuntimeError('model')
    def api(path):
        with urllib.request.urlopen('http://127.0.0.1:8089/'+path,timeout=5) as r:return json.load(r)
    try: api('health')
    except Exception:
        d=ops/('router-'+tag());d.mkdir()
        script=d/'start.ps1'
        script.write_text((Path('runs/final-campaign/ops/start.ps1')).read_text(encoding='utf-8-sig').replace('runs/final-campaign/ops',d.relative_to(Path.cwd()).as_posix()))
        sp.run(['powershell.exe','-NoProfile','-File',str(script)],check=True,**flags)
    if not aliases.issubset({m['id'] for m in api('v1/models')['data']}):raise RuntimeError('router aliases')
    log('Verified runtime, model hashes and local router')
def inspect():
    procs={}; owners={}
    rows=sp.check_output(wsl+['ps','-eo','pid=,ppid=,rss=,stat=,args='],stderr=sp.DEVNULL,**flags).decode(errors='replace')
    for line in rows.splitlines():
        pid,ppid,rss,state,args=line.split(None,4)
        procs[pid]=(ppid,int(rss),state)
        if 'runs/planner-v4r/ops/schedule.py ' in args:
            x=args.split('schedule.py ')[1].split()
            if x[0]=='job':owners[pid]=x[1]
            elif x[0]=='execute':owners[pid]='runner'
        if 'study/final/launch.py nominal' in args or 'study/final/analysis.py nominal' in args:owners[pid]='nominal'
    active={}
    for pid,(parent,rss,state) in procs.items():
        k=pid
        while k in procs and k not in owners:k=procs[k][0]
        if k in owners:
            a=active.setdefault(owners[k],dict(processes=0,rss_kib=0,running=0))
            a['processes']+=1;a['rss_kib']+=rss;a['running']+=int(state.startswith('R'))
    return active
original=Path('runs/final-campaign')
def tick():
    active=inspect()
    info={}
    for s,n in stages.items():
        folder=original if s in ('nominal','diagnostics') else base
        p=folder/s/'checkpoint.json'
        if not p.exists():continue
        d=read(p)
        if d.get('time')!=last.get(s):
            save(ops/(s+'-backup.json'),d);last[s]=d['time']
        info[s]=dict(done=len(d['done']),total=n,errors=d['errors'],checkpoint=str(p),last=d['time'])
    snap=dict(utc=utc(),seal=seal,amendment=read(base/'lock.json')['seal'],stages=info,active=active,free=shutil.disk_usage(base).free)
    try:snap['gpu_mib_util_pct_watts']=sp.check_output(['nvidia-smi','--query-gpu=memory.used,utilization.gpu,power.draw','--format=csv,noheader,nounits'],timeout=6,**flags).decode().strip()
    except Exception:pass
    with (ops/'resources.jsonl').open('a') as f:print(json.dumps(snap),file=f)
    save(ops/'combined.json',snap)
    cp=Path('runs/pre-main-readiness/study-checkpoint.json')
    d=read(cp)
    d.update(updated_utc=utc(),phase='nominal_and_diagnostics_v4_planners_v4r',campaign_progress=info,resume='python runs/planner-v4r/ops/resume.py',planner_amendment='runs/planner-v4r/lock.json',next='Verify completed stages. Never pool archived branch-reserved planner outputs with amended runs.')
    d['completed']['held_out_nominal']=info['nominal']['done']
    d['completed']['held_out_launches']=d['final_protocol']['held_out_launches']=sum(len(list((f/s).glob('*.log'))) for f in (original,base) for s in stages)
    complete=(ops/'completed.json').exists() and (original/'nominal-analysis.json').exists()
    d['final_protocol']['status']='complete' if complete else 'campaign_in_progress'
    if complete:d.update(phase='v4_v4r_complete',next='Report all frozen outcomes and exploratory limitations.')
    save(cp,d)
    return complete
last={}
ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
log('Supervisor started '+str(os.getpid()))
if not inspect().get('nominal') and not (original/'nominal-analysis.json').exists():
    name='nominal-'+tag()
    with (original/'ops'/(name+'.log')).open('xb') as f,(original/'ops'/(name+'.err')).open('xb') as e:
        sp.Popen(wsl+['bash','runs/final-campaign/ops/stage.sh','nominal','12',name],stdout=f,stderr=e,**flags)
if not inspect().get('runner') and not (ops/'completed.json').exists():
    server()
    name='run-'+tag()
    with (ops/(name+'.log')).open('xb') as f,(ops/(name+'.err')).open('xb') as e:
        p=sp.Popen(wsl+['/usr/bin/time','-v','-o','runs/planner-v4r/ops/'+name+'.time','.work/llm-env/bin/python','runs/planner-v4r/ops/schedule.py','execute'],stdout=f,stderr=e,**flags)
        (ops/(name+'.pid')).write_text(str(p.pid))
while True:
    try:
        if tick():break
    except Exception:log(traceback.format_exc())
    time.sleep(30)
log('Campaign complete')
