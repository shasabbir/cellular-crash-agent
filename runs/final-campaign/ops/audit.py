from pathlib import Path
import hashlib,json,sys,csv,datetime,os
ops=Path(__file__).resolve().parent
root=ops.parent
os.chdir(root.parents[1])
def read(p):return json.loads(p.read_bytes())
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def require(ok,p):
    if not ok:raise ValueError(str(p))
lock=read(Path('runs/final-protocol-v4/lock.json'))
jobs=read(Path('runs/final-protocol-v4/manifest.json'))['jobs']
keys=['wall_seconds','wall_seconds_including_branch_wait','simulator_peak_ram_kib','controller_process_peak_ram_kib','trace_total_bytes','peak_total_gpu_vram_mib','shared_physical_trajectory']
def audit(stage):
    folder=root/stage
    cp=read(folder/'checkpoint.json')
    subset={j['id']:j for j in jobs if j['stage']==stage}
    require(cp['protocol']==lock['seal'] and not cp['errors'] and set(cp['done'])==set(subset),stage)
    rows=[]
    for job,j in subset.items():
        p=folder/job
        require(sha(p/'complete.json')==cp['done'][job],job)
        c=read(p/'complete.json')
        for name,h in c['hashes'].items():require(sha(p/name)==h,p/name)
        for arm,b in c['trace_bytes'].items():
            m=read(p/arm/'manifest.json')
            require(m['trace_total_bytes']==b and m['protocol_id']==lock['seal'],p/arm)
            rows.append(dict(stage=stage,job=job,seed=j['config']['seed'],family=j['config']['family'],arm=arm,**{k:m.get(k) for k in keys}))
    with (ops/(stage+'-resources.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    samples=[json.loads(l) for l in (ops/'resources.jsonl').read_text().splitlines() if l.endswith('}')]
    times=lambda suffix:[datetime.datetime.fromisoformat(p.read_text().strip()) for p in ops.glob(stage+'-*.'+suffix)]
    start=min(times('start'));end=max(times('end'))
    result=dict(stage=stage,seal=lock['seal'],jobs=len(subset),records=len(rows),shared=sum(bool(r['shared_physical_trajectory']) for r in rows),
        trace_bytes=sum(r['trace_total_bytes'] for r in rows),start=start.isoformat(),end=end.isoformat(),elapsed_including_analysis_s=(end-start).total_seconds(),
        sampled_peak_tree_rss_kib=max(x['active'].get(stage,{}).get('rss_kib',0) for x in samples),
        **{k:max(r[k] or 0 for r in rows) for k in keys[2:4]+keys[5:6]})
    (ops/(stage+'-audit.json')).write_text(json.dumps(result,indent=2))
    print(result)
for stage in sys.argv[1:] or lock['stages']:
    if list(ops.glob(stage+'-*.end')):audit(stage)
