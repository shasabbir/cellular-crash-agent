"""V4 stage launcher. Status and verification are offline. No default execution."""
import argparse,fcntl,subprocess,sys,time
from concurrent.futures import ThreadPoolExecutor,as_completed
from itertools import combinations
from protocol import (ROOT,RESULTS,MATRIX,STAGES,MODEL,BASE,BIN,verify,require,load,
                      write,now,digest,run,generate,fingerprint)
from policies import CORE,Standard,run_core,rollback_counts,command,service

def setup_secondary(j,folder,lock):
    c=j['config']
    cfg=folder.parent/(j['id']+'.json')
    write(cfg,c)
    argv=['run.py',j['mode'],'--config',str(cfg),'--out',str(folder),'--split','test',
          '--execute','--protocol-id',lock['seal'],'--binary',str(BIN)]
    if j['mode']=='replay':
        argv+=['--epochs',*map(str,j['epochs']),'--max-candidates',str(j['max_candidates'])]
    else:
        argv+=['--arms',*j['arms'],'--models',str(BASE)]
        if j.get('alternate'):
            alt=folder.parent/(j['id']+'.alternate.json')
            write(alt,dict(llm_model=lock['alternate']['alias'],llm_model_sha256=lock['alternate']['sha256']))
            argv+=['--alternate-config',str(alt)]
    # Secondary stress and scale explicitly retain the pre-rotation P.
    run.Controller=Standard
    sys.argv=argv
    run.main()

def check_prefix(frames,decisions):
    for a,b in combinations(CORE,2):
        for i,(x,y) in enumerate(zip(decisions[a],decisions[b],strict=True)):
            require(frames[a][i]==frames[b][i],(a,b,i+1,'precommand mismatch'))
            if command(x)!=command(y):break
            require(x['execution']==y['execution'],(a,b,i+1,'ack mismatch'))

def finish(j,folder,lock):
    summary={}
    sessions=set()
    histories={}
    frames={}
    if j['mode']=='replay':
        meta=load(folder/'replay-summary.json')
        require(meta['status']=='complete' and meta['protocol_id']==lock['seal']
                and meta['labels_sha256']==digest(folder/'labels.jsonl'),'incomplete replay')
        arms=['anchor']+[p.name for p in folder.glob('e*-a*') if p.is_dir()]
    else:
        arms=j['arms']
    for a in arms:
        q=folder/a
        m=load(q/'manifest.json')
        c=load(q/'config.json')
        expected=j['config']
        if a=='A-alt':expected=dict(expected,llm_model=lock['alternate']['alias'],llm_model_sha256=lock['alternate']['sha256'])
        require(c==expected and m['config_sha256']==fingerprint(c) and m['seed_group']==generate(c)['seed_group'],q)
        require(m['status']=='complete' and m['split']=='test' and m['episode_id']==j['episode_id']
                and m['protocol_id']==lock['seal'] and m['binary_sha256']==digest(BIN)
                and m['source_sha256']==run.SOURCE_SHA256,q)
        sessions.add(m['checkpoint_session'])
        for name,h in m['trace_sha256'].items():require(digest(q/name)==h,q/name)
        if j['mode']=='evaluate':
            require(m['arm']==a,q)
            if a not in ('B0','B1'):
                require(m['model_sha256']==digest(MODEL if j['stage']=='nominal' else BASE),q)
            d=histories[a]=run.read_rows(q/'decisions.jsonl')
            f=frames[a]=run.read_rows(q/'telemetry.jsonl')
            require(len(d)==len(f)==c['epochs'],q)
            metrics=load(q/'metrics.json')
            metrics.update(rollback_counts(d))
            # Identical physical commands can still have distinct verification decisions.
            metrics['verification_breaches']=sum(x.get('verification')=='breach' for x in d)
            metrics['breach_rate']=metrics['verification_breaches']/metrics['applied_or_scheduled'] if metrics['applied_or_scheduled'] else None
            if j['stage']=='nominal':
                start=generate(c)['fault_epoch']
                late=service(f[start+24:start+48])
                metrics.update(late_starved_users=late['starved'],late_zero_epochs=late['zero'],
                               late_worst_gap=late['max_gap'],late_protected=late['ordinary'],
                               rotations=sum(bool(x.get('overload_admitted')) and x['execution']['verb']=='apply' for x in d),
                               rescue_attempts=sum(x['reason']=='ordinary_radio_rescue' for x in d))
            write(q/'metrics.json',metrics)
        summary[a]=m['trace_total_bytes']
    require(len(sessions)==1,'checkpoint identity')
    if j['stage']=='nominal':check_prefix(frames,histories)
    hashes={str(f.relative_to(folder)):digest(f) for f in folder.rglob('*') if f.is_file() and f.name!='complete.json'}
    write(folder/'complete.json',dict(protocol=lock['seal'],end=now(),job=j['id'],stage=j['stage'],hashes=hashes,trace_bytes=summary))

def completed(folder,j,lock):
    record=load(folder/'complete.json')
    require(record['protocol']==lock['seal'] and record['job']==j['id'] and record['stage']==j['stage'],folder)
    for name,h in record['hashes'].items():require(digest(folder/name)==h,folder/name)
    return digest(folder/'complete.json')

def worker(j,lock):
    folder=RESULTS/j['stage']/j['id']
    require(not folder.exists(),folder)
    ep=generate(j['config'])
    require(j['split']==ep['split']=='test' and j['episode_id']==ep['episode_id'],j['id'])
    if j['stage']=='nominal':
        require(j['arms']==list(CORE),'core change')
        run_core(j['config'],folder,BIN,MODEL,lock['seal'])
    else:
        setup_secondary(j,folder,lock)
    finish(j,folder,lock)

def execute(jobs,stage,lock,workers):
    parent=RESULTS/stage
    parent.mkdir(parents=True,exist_ok=True)
    stream=(parent/'active').open('a')
    fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
    state=parent/'checkpoint.json'
    prior=load(state) if state.exists() else dict(protocol=lock['seal'],done={})
    require(prior['protocol']==lock['seal'],'wrong protocol')
    done={}
    errors=[]
    queue=[]
    for j in jobs:
        folder=parent/j['id']
        if (folder/'complete.json').exists():
            h=completed(folder,j,lock)
            require(prior['done'].get(j['id'],h)==h,folder)
            done[j['id']]=h
        else:
            require(j['id'] not in prior['done'],'completed record lost')
            if folder.exists():folder.rename(parent/(j['id']+'.partial-'+str(time.time_ns())))
            queue.append(j)
    def save():
        write(state,dict(protocol=lock['seal'],done=done,errors=errors,total=len(jobs),time=now()))
    def launch(j):
        log=parent/(j['id']+'-'+str(time.time_ns())+'.log')
        with log.open('x') as f:
            return subprocess.run([sys.executable,__file__,stage,'--execute','--job',j['id']],stdout=f,stderr=f).returncode
    save()
    with ThreadPoolExecutor(workers) as pool:
        futures={pool.submit(launch,j):j for j in queue}
        for task in as_completed(futures):
            j=futures[task]
            if task.result():errors.append(j['id'])
            else:done[j['id']]=completed(parent/j['id'],j,lock)
            save()
            print(j['id'],len(done),len(errors),flush=True)
    require(not errors,errors)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('stage',choices=STAGES)
    ap.add_argument('--workers',type=int,default=1)
    ap.add_argument('--execute',action='store_true')
    ap.add_argument('--job',help=argparse.SUPPRESS)
    a=ap.parse_args()
    lock=verify(deep=not a.job)
    jobs=[j for j in load(MATRIX)['jobs'] if j['stage']==a.stage]
    require(jobs and a.workers>0,'stage or workers')
    if not a.execute:
        print('Status only',len(jobs),'scheduled',sum((RESULTS/a.stage/j['id']/'complete.json').exists() for j in jobs),'completed')
    elif a.job:
        worker(next(j for j in jobs if j['id']==a.job),lock)
    else:
        execute(jobs,a.stage,lock,a.workers)
