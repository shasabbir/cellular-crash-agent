"""Exploratory scheduling amendment. All scientific policies come from v4."""
import sys,os,fcntl,time,subprocess,shutil,concurrent.futures as cf,contextlib,threading,traceback
from pathlib import Path
sys.path.insert(0,'study/final')
import protocol as v, launch,analysis,planner
from protocol import load,write,now,digest,require,run,fingerprint
ROOT=Path('runs/planner-v4r')
OPS=ROOT/'ops'
LOCK=ROOT/'lock.json'
STAGES=('scale','ablation','robustness','companion','alternate')
SOURCE=OPS/'schedule.py'
OLD='933f7caaab0a6fd05189016c856831967e2793e1b885948240850675cc5da3f2'
def config(deep):
    old=v.verify(deep)
    require(old['seal']==OLD,'parent protocol')
    jobs=[j for j in load(v.MATRIX)['jobs'] if j['stage'] in STAGES]
    require(len(jobs)==602,'jobs')
    record=dict(parent=OLD,jobs=fingerprint(jobs),files=v.hashes([SOURCE,ROOT/'amendment.md',v.LOCK,v.MATRIX]),stages={s:old['stages'][s] for s in STAGES})
    if sys.argv[1]=='freeze':
        require(not LOCK.exists(),'already sealed')
        write(LOCK,dict(record,seal=fingerprint(record),created=now()))
        for p in (SOURCE,ROOT/'amendment.md'):shutil.copy2(p,ROOT/('sealed-'+p.name))
    lock=load(LOCK)
    require(lock['seal']==fingerprint(record) and all(lock[k]==val for k,val in record.items()),'amendment drift')
    return jobs,dict(old,seal=lock['seal'])
def install(folder):
    # Disjoint simulator jobs, one exclusive measured planning call at a time.
    exclusive=run.exclusive_llm
    run.exclusive_llm=contextlib.nullcontext
    original=planner.Planner.plan
    request=planner.LocalLLM.request
    warmfile=ROOT/'resident.json'
    local=threading.local()
    def warm(c):
        r=request(planner.LocalLLM(dict(c,llm_timeout_seconds=90)),{'candidates':[{'id':'noop'}],'critical_attainment':1})
        write(folder/('load-'+str(time.time_ns())+'.json'),r)
        require(r['status']=='valid','model warmup')
        write(warmfile,dict(model=c['llm_model'],time=now()))
    def plan(self,context):
        before=time.monotonic()
        with exclusive():
            acquired=time.monotonic()
            c=self.client.c
            if not warmfile.exists() or load(warmfile)['model']!=c['llm_model']:warm(c)
            t=time.monotonic()
            start=time.time_ns()
            local.owned=True
            try:r=original(self,context)
            finally:local.owned=False
            r.update(queue_seconds=acquired-before,preparation_seconds=t-acquired,
                     started_ns=start,ended_ns=time.time_ns(),scheduling='request_v4r')
            return r
    def guarded(self,context):
        if getattr(local,'owned',False):return request(self,context)
        # Explicit alternate comparison warmups in the original evaluator.
        require(self.c['llm_timeout_seconds']==90,'unexpected direct request')
        with exclusive():
            r=request(self,context)
            if r['status']=='valid':write(warmfile,dict(model=self.c['llm_model'],time=now()))
            return r
    planner.Planner.plan=plan
    planner.LocalLLM.request=guarded
def job(j,lock):
    folder=ROOT/j['stage']/j['id']
    install(folder)
    launch.RESULTS=ROOT
    launch.worker(j,lock)
def check_calls(folder,j):
    calls=[]
    for arm in j['arms']:
        for row in run.read_rows(folder/arm/'decisions.jsonl'):
            if 'llm' not in row:continue
            r=row['llm']
            require(r['scheduling']=='request_v4r' and r['queue_seconds']>=0 and r['preparation_seconds']>=0,folder)
            require(abs((r['ended_ns']-r['started_ns'])/1e9-r['elapsed_seconds'])<.25,folder)
            if 'llm_delay_epochs' in row:require(row['llm_delay_epochs']==planner.delay_epochs(r,j['config'],arm=='A-zero-delay'),folder)
            calls.append({k:r[k] for k in ('started_ns','ended_ns','queue_seconds','preparation_seconds','elapsed_seconds','status')})
    return calls
def execute(jobs,lock):
    guard=(OPS/'active').open('a')
    fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
    write(ROOT/'resident.json',dict(model=None))
    queues={s:[] for s in STAGES}
    states={}
    def save(s):
        states[s]['time']=now()
        write(ROOT/s/'checkpoint.json',states[s])
        write(OPS/'progress.json',dict(time=now(),seal=lock['seal'],stages={k:dict(done=len(x['done']),total=x['total'],errors=x['errors']) for k,x in states.items()}))
    for s in STAGES:
        root=ROOT/s;root.mkdir(exist_ok=True)
        cp=root/'checkpoint.json'
        prev=load(cp) if cp.exists() else dict(protocol=lock['seal'],done={})
        require(prev['protocol']==lock['seal'],s)
        data=states[s]=dict(protocol=lock['seal'],done={},total=lock['stages'][s],errors=[])
        for j in jobs:
            if j['stage']!=s:continue
            i=j['id'];p=root/i
            if (p/'complete.json').exists():
                h=launch.completed(p,j,lock)
                require(prev['done'].get(i,h)==h,p)
                data['done'][i]=h
                callfile=OPS/(s+'-'+i+'.calls.json')
                if not callfile.exists():write(callfile,check_calls(p,j))
            else:
                require(i not in prev['done'],i)
                if p.exists():p.rename(root/(i+'.partial-'+str(time.time_ns())))
                queues[s].append(j)
        save(s)
    def task(j):
        s=j['stage'];i=j['id']
        log=ROOT/s/(i+'-'+str(time.time_ns()))
        with Path(str(log)+'.log').open('x') as f:
            rc=subprocess.run(['/usr/bin/time','-v','-o',str(log)+'.time',sys.executable,str(SOURCE),'job',s,i],stdout=f,stderr=f).returncode
        return rc
    def batch(q,n):
        with cf.ThreadPoolExecutor(n) as pool:
            pending={}
            def add():
                if q:
                    j=q.pop(0);pending[pool.submit(task,j)]=j
            for _ in range(n):add()
            while pending:
                for future in cf.wait(pending,return_when=cf.FIRST_COMPLETED).done:
                    j=pending.pop(future);s=j['stage'];i=j['id'];p=ROOT/s/i
                    if future.result():
                        states[s]['errors'].append(i);save(s);raise RuntimeError((s,i))
                    h=launch.completed(p,j,lock)
                    calls=check_calls(p,j)
                    write(OPS/(s+'-'+i+'.calls.json'),calls)
                    states[s]['done'][i]=h;save(s)
                    print(now(),s,i,len(states[s]['done']),len(calls),flush=True)
                    add()
    if not (OPS/'gate.json').exists():
        q=[queues['robustness'].pop(0) for _ in range(min(2,len(queues['robustness'])))]
        batch(q,2)
        calls=sorted([r for p in OPS.glob('*.calls.json') for r in load(p)],key=lambda r:r['started_ns'])
        require(calls and any(r['status']=='valid' for r in calls) and all(a['ended_ns']<=b['started_ns'] for a,b in zip(calls,calls[1:])), 'gate')
        write(OPS/'gate.json',dict(seal=lock['seal'],calls=len(calls),time=now()))
    require(load(OPS/'gate.json')['seal']==lock['seal'],'gate seal')
    # Spread the long scale jobs across the queue and start them early to avoid a long tail.
    q=[(i/(states[s]['total']*(1.7 if s=='scale' else 1)),s,j) for s in STAGES[:-1] for i,j in enumerate(queues[s])]
    batch([j for _,_,j in sorted(q)],20)
    analysis.RESULTS=ROOT
    def verified():
        return config(True)[1]
    analysis.verify=verified
    analysis.analyze('companion')
    batch(queues['alternate'],12)
    calls=sorted([r for p in OPS.glob('*.calls.json') for r in load(p)],key=lambda r:r['started_ns'])
    require(all(a['ended_ns']<=b['started_ns'] for a,b in zip(calls,calls[1:])), 'overlap')
    write(OPS/'completed.json',dict(seal=lock['seal'],calls=len(calls),time=now(),states=states))
if __name__=='__main__':
    mode=sys.argv[1]
    jobs,lock=config(mode!='job')
    if mode=='job':job(next(j for j in jobs if j['stage']==sys.argv[2] and j['id']==sys.argv[3]),lock)
    elif mode=='execute':execute(jobs,lock)
    else:print(lock['seal'])
