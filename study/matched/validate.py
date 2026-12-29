"""Independent development comparison. Only validation-split jobs in the lock can run."""
from pathlib import Path
import sys, subprocess, fcntl, time, shutil
from concurrent.futures import ThreadPoolExecutor, as_completed
sys.path[:0]=['study/repair','study/late','study']
from rescue import RescueController
from development import out as old,pre,binary,read,write_json,digest,now,generate,select_seeds,load_config,SOURCE_SHA256,Checkpoint,read_rows,fingerprint
from controller import Action
from overload import eligible
from models import Models
from audit import command,service
import run

root=Path('runs/independent-matched')
path=root/'protocol.json'
model=old/'model.json'
arms=('corrected','matched')
central=pre/'study-checkpoint.json'

class Matched(RescueController):
    """B2 ranking on multiple sites, wait for rotation at the sole site."""
    def _screen(self,menu,latest,features,record):
        if sum(s['online'] for s in latest['cells']) != 1:
            return menu
        prev=self.observations.received.get(latest['epoch']-1)
        if not self.overload_used:
            for a in menu:
                if a.kind=='priority' and eligible(prev,latest,a.target,self.c):
                    record['overload_admitted']=True
                    record['rule']='eligible_rotation'
                    return [Action('priority',a.target,value=2)]
        record['rule']='reserve_for_rotation'
        return []

class ForecastOnly:
    def __init__(self,m):
        self.forecast=m.forecast
        self.identity=m.identity

def controller(arm,*args):
    return {'P':RescueController,'B2':Matched}[arm](arm,*args)

def require(condition,reason):
    if not condition:raise ValueError(reason)

def inputs():
    return {str(f):digest(f) for f in [Path(__file__),old/'rescue/lock.json',old/'comparison-lock.json',
                 model,old/'matrix.json',old/'calibration.json',pre/'selected-policy-config.json',
                 Path('study/repair/rescue.py'),Path('study/late/development.py'),Path('study/late/audit.py'),
                 binary,binary.with_suffix('.build.txt')]}

def prepare():
    prior=read(old/'rescue/lock.json')
    require(prior['binary']==digest(binary) and prior['source']==SOURCE_SHA256,'prior build differs')
    for f,h in prior['files'].items():require(digest(Path(f))==h,f)
    b=read(model)
    seen=set(b['folds'])|set(b['calibration_groups'])|set(b['validation_selection_groups'])|set(b['overload']['groups'])
    seen.update(j['group'] for j in read(old/'matrix.json')['jobs'])
    for directory in ['twin-primary-validation','twin-overload/evaluation','pre-main-validation']:
        seen.update(read(f)['seed_group'] for f in (Path('runs')/directory).glob('validation/*/*/manifest.json'))
    c=load_config(pre/'selected-policy-config.json')
    cursor=[410000]
    cases=select_seeds(c,['cascade'],{'validation':12},cursor)
    cases+=select_seeds(c,['cell_outage','backhaul','surge','backup','clean'],{'validation':4},cursor)
    jobs=[dict(id=f"{cfg['family']}-{cfg['seed']}",config=cfg,episode=e['episode_id'],
               group=e['seed_group'],split=e['split']) for cfg,e in cases]
    groups={j['group'] for j in jobs}
    require(len(groups)==32 and not groups.intersection(seen),'overlap')
    require(all(j['split']=='validation' for j in jobs),'invalid split')
    root.mkdir(exist_ok=False)
    shutil.copy2(central,root/'previous.json')
    write_json(path,dict(time=now(),inputs=inputs(),source=SOURCE_SHA256,jobs=jobs,arms=arms,
        prior_groups=sorted(seen),workers=12,held_out=False,
        design='Fresh matched validation, equal mean of five disruption family means. Clean separate.',
        baseline='B2 forecast and ranking. With one online site wait for the same observable eligibility rule, rotate once. Same RescueController verification, radio intervention and budget.',
        outcomes='48 epochs following shock. Corrected minus matched deficit seconds and protected percentage points. Late cascade epochs 25 to 48. Individual gap is six consecutive connected offered misses.',
        readiness='Development support requires lower mean critical deficit and protected difference above -5 pp. Check robustness by leaving out one family. Audit all prefixes, command exposure, failed restorations, group starvation and individual gaps. No automatic main freeze.',
        bootstrap='10000 within-family paired resamples, seed 14809, descriptive 95% percentile intervals',margin_pp=5))
    print(len(seen),'prior groups, 32 fresh validation groups',digest(path))

def check():
    m=read(path)
    require(m['inputs']==inputs() and m['source']==SOURCE_SHA256 and not m['held_out'],'lock mismatch')
    require(len(m['jobs'])==32 and len(set(j['group'] for j in m['jobs']))==32,'matrix size')
    for j in m['jobs']:
        ep=generate(j['config'])
        require(j['split']==ep['split']=='validation' and j['group']==ep['seed_group'] and j['episode']==ep['episode_id']
                and j['group'] not in m['prior_groups'] and j['config']['family']!='compound','invalid job')
    return m

def verify(j):
    p=root/j['id']
    frames,dec,hashes,sessions={},{},{},set()
    for a in arms:
        q=p/a
        m=read(q/'manifest.json')
        require(m['protocol_id']==digest(path) and m['source_sha256']==SOURCE_SHA256 and m['binary_sha256']==digest(binary)
            and m['model_sha256']==digest(model) and m['status']=='complete' and m['split']=='validation'
            and m['episode_id']==j['episode'] and m['seed_group']==j['group'] and m['config_sha256']==fingerprint(j['config'])
            and m['arm']==('P' if a=='corrected' else 'B2'),str(q))
        sessions.add(m['checkpoint_session'])
        for file,h in m['trace_sha256'].items():require(digest(q/file)==h,file)
        frames[a]=read_rows(q/'telemetry.jsonl')
        dec[a]=read_rows(q/'decisions.jsonl')
        require(len(frames[a])==len(dec[a])==80,'length')
        require(read(q/'config.json')==j['config'] and fingerprint(read(q/'exogenous.json'))==m['generator_input_sha256'],'config')
        hashes[a]={n:digest(q/n) for n in ['manifest.json','metrics.json','exogenous.json','config.json','scenario.input']}
    require(len(sessions)==1,'session')
    for k,(x,y) in enumerate(zip(dec['corrected'],dec['matched'])):
        require(frames['corrected'][k]==frames['matched'][k],'physical mismatch before command')
        if command(x)!=command(y):return dict(hashes=hashes,first_difference=k+1)
        require(x['execution']==y['execution'],'ack mismatch')
    return dict(hashes=hashes,first_difference=None)

def worker(j):
    p=root/j['id']
    if p.exists():p.rename(root/(j['id']+'.partial-'+str(time.time_ns())))
    p.mkdir()
    c=j['config']
    ep=generate(c)
    write_json(p/'job.json',j)
    run.Controller=controller
    predictor=Models(model,c)
    proxy=ForecastOnly(predictor)
    shadow=Matched('B2',c,ep,proxy)
    history=[]
    pending=None
    branched=False
    def ack(prev):
        nonlocal pending
        if pending:
            t,v,a,r=pending
            x=prev[-1]['execution']
            shadow.acknowledge(t,v,a,x['status'],x['before'],x['after'])
            history.append(dict(r,execution=x))
            pending=None
    with Checkpoint(binary,c,ep,p) as cp:
        def fork(proc,f,d,verb,action):
            nonlocal pending,branched
            if branched:return
            ack(d)
            v,a,r=shadow.tick(f[-1])
            if (v,a)==(verb,action):
                pending=(len(f),v,a,r)
                return
            branched=True
            run.simulation(binary,c,ep,'B2',p/'matched',model=proxy,checkpoint=cp,source_process=proc,
                prefix_frames=f,prefix_decisions=history,protocol_id=digest(path))
        _,d=run.simulation(binary,c,ep,'P',p/'corrected',model=predictor,checkpoint=cp,before_command=fork,protocol_id=digest(path))
        if not branched:
            ack(d)
            require(len(history)==80,'incomplete shadow')
            run.shared_policy_trace(p/'corrected',p/'matched','B2',history,80)
    write_json(p/'complete.json',verify(j))

def execute():
    m=check()
    stream=(root/'active').open('a')
    fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
    done={}
    errors=[]
    for j in m['jobs']:
        f=root/j['id']/'complete.json'
        if f.exists():
            require(read(f)==verify(j),str(f))
            done[j['id']]=digest(f)
    def save():
        state=dict(protocol=digest(path),completed=done,total=32,errors=errors,time=now(),held_out=0)
        write_json(root/'checkpoint.json',state)
        d=read(central)
        d['authorized']['independent_matched']=32
        d['completed']['independent_matched']=len(done)
        d.update(phase='independent_matched_validation',independent_matched=state,updated_utc=now(),
                 next='Resume missing matched validation pairs and audit. Held-out remains closed.')
        write_json(central,d)
    def launch(j):
        with (root/(j['id']+'.log')).open('a') as stream:
            return subprocess.run([sys.executable,__file__,'worker',j['id']],stdout=stream,stderr=stream).returncode
    save()
    with ThreadPoolExecutor(m['workers']) as pool:
        tasks={pool.submit(launch,j):j for j in m['jobs'] if j['id'] not in done}
        for task in as_completed(tasks):
            j=tasks[task]
            if task.result():errors.append(j['id'])
            else:done[j['id']]=digest(root/j['id']/'complete.json')
            save()
            print(now(),j['id'],len(done),errors,flush=True)
    require(not errors,errors)
if __name__=='__main__':
    if sys.argv[1]=='prepare':prepare()
    elif sys.argv[1]=='--execute':execute()
    elif sys.argv[1]=='worker':worker(next(j for j in check()['jobs'] if j['id']==sys.argv[2]))
    else:raise ValueError(sys.argv)
