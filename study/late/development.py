"""Late-state development only. Run from the repository root under WSL."""
from pathlib import Path
import json,sys,time,subprocess,fcntl,os
from datetime import datetime,timezone
from statistics import mean
from concurrent.futures import ThreadPoolExecutor,as_completed
sys.path.insert(0,'study')
from run import simulation,Checkpoint,write_json,read_rows,digest,SOURCE_SHA256,Action,fingerprint
from campaign import select_seeds,load_config,generate
from overload import eligible
out=Path('runs/late-cascade')
pre=Path('runs/pre-main-readiness')
base=pre/'joint_action_slack-calibrated-development-model.json'
binary=Path((out/'binary.txt').read_text().strip())
def read(path):
    return json.loads(path.read_text())
def now():
    return datetime.now(timezone.utc).isoformat()
def prepare():
    cfg=load_config(pre/'selected-policy-config.json')
    jobs=[]
    for stage,start,quota in [('fit',340000,12),('calibration',350000,19),('comparison',360000,12)]:
        cursor=[start]
        split='validation' if stage=='comparison' else 'train'
        cases=select_seeds(cfg,['cascade'],{split:quota},cursor)
        if stage=='comparison':
            cases+=select_seeds(cfg,['cell_outage','backhaul','surge','backup','clean'],{split:4},cursor)
        for c,e in cases:
            jobs.append(dict(stage=stage,id=f"{stage}-{c['family']}-{c['seed']}",config=c,
                             group=e['seed_group'],split=split,episode=e['episode_id']))
    old=read(Path('runs/twin-overload/models.json'))
    seen=set(old['folds'])|set(old['validation_selection_groups'])|set(old['calibration_groups'])
    seen.update(read(p)['seed_group'] for p in Path('runs/twin-overload/evaluation/validation').glob('*/P/manifest.json'))
    groups={j['group'] for j in jobs}
    assert len(groups)==len(jobs) and not groups.intersection(seen)
    assert not (out/'matrix.json').exists()
    write_json(out/'matrix.json',dict(jobs=jobs,source=SOURCE_SHA256,binary=digest(binary),base=digest(base),
               coverage=.90,arms=['original','revised','B2'],ordinary_floor=.10,window=4,
               trigger='first eligible state, fault+32 cutoff',prepared=now()))
def label(j,p):
    c=j['config']
    ep=generate(c)
    stop=ep['fault_epoch']+32
    data={}
    with Checkpoint(binary,c,ep,p) as check:
        def branch(proc,frames,dec):
            t=len(frames)
            if t<2 or data or t+4>stop:return
            for site in frames[-1]['cells']:
                k=site['id']
                if not eligible(frames[-2],frames[-1],k,c):continue
                data.update(epoch=t,target=k,prefix=fingerprint(frames))
                for name,mode in [('strict',1),('rotating',2)]:
                    f,d=simulation(binary,c,ep,'replay',p/name,script={t:Action('priority',k,value=mode)},
                        checkpoint=check,source_process=proc,prefix_frames=frames,prefix_decisions=dec,finish_epoch=t+4)
                    assert f[:t]==frames and d[t-1]['execution']['status']=='confirmed'
                    assert all(r['cells'][k]['priority']==mode for r in f[t:])
                    data[name]=outcome(f[t:])
                return
        f,_=simulation(binary,c,ep,'replay',p/'noop',script={},checkpoint=check,at_epoch=branch,finish_epoch=stop)
        if data:
            t=data['epoch']
            assert fingerprint(f[:t])==data['prefix']
            data['noop']=outcome(f[t:t+4])
    write_json(p/'label.json',dict(group=j['group'],seed=c['seed'],stage=j['stage'],**data))
def outcome(rows):
    assert len(rows)==4
    return [mean(f[k] for f in rows) for k in ('critical','unaffected')]
def verify(j,p):
    expected=['original','revised','B2'] if j['stage']=='comparison' else (
        ['noop','strict','rotating'] if 'epoch' in read(p/'label.json') else ['noop'])
    summaries={}
    for name in expected:
        folder=p/name
        m=read(folder/'manifest.json')
        assert m['status']=='complete' and m['episode_id']==j['episode'] and m['split']==j['split']
        assert m['source_sha256']==SOURCE_SHA256 and m['binary_sha256']==digest(binary)
        for file,h in m['trace_sha256'].items():assert digest(folder/file)==h
        summaries[name]=digest(folder/'manifest.json')
    return summaries
def worker(j):
    p=out/j['id']
    if p.exists():p.rename(out/(j['id']+'.partial-'+str(time.time_ns())))
    p.mkdir()
    write_json(p/'job.json',j)
    c=j['config']
    e=generate(c)
    assert e['split']==j['split'] and e['split'] in ('train','validation') and e['episode_id']==j['episode']
    if j['stage']=='comparison':
        from compare import compare
        compare(j,p,binary,base,out/'model.json')
    else:label(j,p)
    write_json(p/'complete.json',dict(end=now(),hashes=verify(j,p),group=j['group']))
def run(stage,workers):
    lock=(out/'lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    m=read(out/'matrix.json')
    assert m['source']==SOURCE_SHA256 and m['binary']==digest(binary) and m['base']==digest(base)
    jobs=[j for j in m['jobs'] if (j['stage']=='comparison')==(stage=='comparison')]
    done={}
    for j in jobs:
        p=out/j['id']
        if (p/'complete.json').exists():
            assert verify(j,p)==read(p/'complete.json')['hashes']
            done[j['id']]=digest(p/'complete.json')
    def save():
        state=dict(phase=stage,updated=now(),done=done,total=len(jobs),matrix=digest(out/'matrix.json'),held_out=0)
        write_json(out/(stage+'-checkpoint.json'),state)
        path=pre/'study-checkpoint.json'
        d=read(path)
        d.update(phase='late_cascade_'+stage,updated_utc=now(),late_cascade=state,
                 next='Resume unfinished development jobs using the same matrix. No held-out authorization.')
        write_json(path,d)
    save()
    errors=[]
    with ThreadPoolExecutor(workers) as pool:
        pending={}
        for j in jobs:
            if j['id'] in done:continue
            def launch(j):
                with (out/(j['id']+'.log')).open('a') as stream:
                    return subprocess.run([sys.executable,__file__,'worker',j['id']],stdout=stream,stderr=stream).returncode
            pending[pool.submit(launch,j)]=j
        for task in as_completed(pending):
            j=pending[task]
            code=task.result()
            if code:errors.append(j['id'])
            else:done[j['id']]=digest(out/j['id']/'complete.json')
            print(now(),j['id'],code,len(done),flush=True)
            save()
    if errors:raise RuntimeError(errors)
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='prepare':prepare()
    elif mode=='worker':worker(next(j for j in read(out/'matrix.json')['jobs'] if j['id']==sys.argv[2]))
    elif mode in ('labels','comparison') and sys.argv[2]=='--execute':run(mode,int(sys.argv[3]))
    else:raise ValueError(mode)
