"""Separate post-hoc development rerun of revised P on the 12 cascade seeds."""
from rescue import RescueController
import sys,subprocess,time,fcntl
sys.path.insert(0,'study/late')
from development import read,write_json,out,binary,generate,digest,now,Path,SOURCE_SHA256,Checkpoint,read_rows
from concurrent.futures import ThreadPoolExecutor,as_completed
from models import Models
from audit import command
import run
root=out/'rescue'
jobs=[j for j in read(out/'matrix.json')['jobs'] if j['stage']=='comparison' and j['config']['family']=='cascade']
assert len(jobs)==12 and all(j['split']=='validation' for j in jobs)
def verify(j):
    p=root/j['id']/'revised'
    meta=read(p/'manifest.json')
    assert meta['status']=='complete' and meta['episode_id']==j['episode'] and meta['source_sha256']==SOURCE_SHA256
    assert meta['model_sha256']==digest(out/'model.json') and meta['binary_sha256']==digest(binary)
    for n,h in meta['trace_sha256'].items():assert digest(p/n)==h
    f=read_rows(p/'telemetry.jsonl')
    d=read_rows(p/'decisions.jsonl')
    assert len(d)==len(f)==80
    first={}
    for arm in ['revised','B2','original']:
        q=out/j['id']/arm
        old=read_rows(q/'decisions.jsonl')
        t=next((i for i,(a,b) in enumerate(zip(old,d),1) if command(a)!=command(b)),None)
        assert read_rows(q/'telemetry.jsonl')[:t]==f[:t],(arm,t)
        assert all(a['execution']==b['execution'] for a,b in zip(d[:t-1 if t else None],old))
        first[arm]=t
    return dict(manifest=digest(p/'manifest.json'),first_changed_command=first)
def worker(j):
    c=j['config']
    ep=generate(c)
    assert ep['split']=='validation' and ep['episode_id']==j['episode']
    p=root/j['id']
    if p.exists():p.rename(root/(j['id']+'.partial-'+str(time.time_ns())))
    p.mkdir()
    write_json(p/'job.json',j)
    # This worker process hosts only the rescue policy. Keep simulator I/O,
    # transport, recording and verification identical to the locked runner.
    run.Controller=RescueController
    with Checkpoint(binary,c,ep,p) as cp:
        run.simulation(binary,c,ep,'P',p/'revised',model=Models(out/'model.json',c),checkpoint=cp,
                       protocol_id=digest(root/'lock.json'))
    write_json(p/'complete.json',verify(j))
def launch(j):
    with (root/(j['id']+'.log')).open('a') as log:
        return subprocess.run([sys.executable,__file__,'worker',j['id']],stdout=log,stderr=log).returncode
def main():
    root.mkdir(exist_ok=True)
    stream=(root/'running').open('a')
    fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
    m=read(out/'matrix.json')
    assert m['source']==SOURCE_SHA256 and m['binary']==digest(binary)
    assert digest(out/'model.json')==read(out/'calibration.json')['model']
    files=list(Path('study/repair').glob('*.py'))+[out/'comparison-lock.json',out/'model.json']
    lock=dict(files={str(f):digest(f) for f in files},source=SOURCE_SHA256,binary=digest(binary),jobs=jobs)
    if (root/'lock.json').exists():assert read(root/'lock.json')==lock
    else:write_json(root/'lock.json',lock)
    done={}
    for j in jobs:
        assert (out/j['id']/'complete.json').exists()
        path=root/j['id']/'complete.json'
        if path.exists():
            assert verify(j)==read(path)
            done[j['id']]=digest(path)
    def save():
        write_json(root/'checkpoint.json',dict(done=done,total=12,held_out=0,time=now(),lock=digest(root/'lock.json')))
    save()
    with ThreadPoolExecutor(6) as pool:
        tasks={pool.submit(launch,j):j for j in jobs if j['id'] not in done}
        for task in as_completed(tasks):
            j=tasks[task]
            code=task.result()
            print(now(),j['id'],code,flush=True)
            if not code:done[j['id']]=digest(root/j['id']/'complete.json')
            save()
    assert len(done)==12
if __name__=='__main__':
    if sys.argv[1]=='worker':worker(next(j for j in jobs if j['id']==sys.argv[2]))
    elif sys.argv[1]=='--execute':main()
