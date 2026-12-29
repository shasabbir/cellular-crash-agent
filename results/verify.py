"""Read-only analysis of completed v4/v4r jobs. Run from project root with Python 3.11+."""
import json,csv,hashlib,sys
from pathlib import Path
from statistics import mean,median
from collections import Counter,defaultdict
sys.path.insert(0,'study')
from models import Models
def read(p):return json.loads(p.read_bytes())
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def check(ok,p):
    if not ok:raise ValueError(str(p))
def dump(name,r):
    (out/name).write_bytes((json.dumps(r,indent=2,allow_nan=False)+'\n').encode())
def table(name,rows):
    with (out/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
out=Path('results');out.mkdir(exist_ok=True)
core=Path('runs/final-campaign');fast=Path('runs/planner-v4r')
v=Path('runs/final-protocol-v4')
lock=read(v/'lock.json');amend=read(fast/'lock.json')
jobs=read(v/'manifest.json')['jobs']
check(amend['parent']==lock['seal'] and len(jobs)==994,'protocol')
for path,h in amend['files'].items():check(sha(Path(path))==h,path)
for path,h in lock['source'].items():check(sha(Path(path))==h,path)
def rows(p):return [json.loads(x) for x in p.read_bytes().splitlines()]
def average(xs):return mean(xs) if xs else None
summary={};records=[];timings=[];diag=[];profiles=defaultdict(list)
for stage,n in lock['stages'].items():
    root=core if stage in ('nominal','diagnostics') else fast
    seal=(lock if root==core else amend)['seal']
    cp=read(root/stage/'checkpoint.json')
    group=[j for j in jobs if j['stage']==stage]
    check(not cp['errors'] and cp['protocol']==seal and len(cp['done'])==len(group)==n,stage)
    stats=Counter()
    for j in group:
        i=j['id'];c=j['config'];p=root/stage/i
        check(sha(p/'complete.json')==cp['done'][i],p)
        r=read(p/'complete.json')
        check(r['protocol']==seal and r['stage']==stage and r['job']==i,p)
        for path,h in r['hashes'].items():check(sha(p/path)==h,p/path)
        if stage=='diagnostics':
            diag.extend(rows(p/'labels.jsonl'))
        profile=stage if stage!='robustness' else i.split('-')[-1]
        for arm,b in r['trace_bytes'].items():
            m=read(p/arm/'manifest.json')
            check(m['protocol_id']==seal and m['trace_total_bytes']==b and m['episode_id']==j['episode_id'],p)
            stats['records']+=1;stats['trace_bytes']+=b
            stats['shared']+=int(bool(m.get('shared_physical_trajectory')))
            stats['sim_peak_kib']=max(stats['sim_peak_kib'],m.get('simulator_peak_ram_kib') or 0)
            row=dict(stage=stage,profile=profile,job=i,arm=arm,seed=c['seed'],family=c['family'],trace_bytes=b,
                simulator_peak_kib=m.get('simulator_peak_ram_kib'),controller_peak_kib=m.get('controller_process_peak_ram_kib'),
                wall_seconds=m.get('wall_seconds'),shared=m.get('shared_physical_trajectory'))
            records.append(row)
            if stage=='diagnostics':continue
            values=read(p/arm/'metrics.json')
            if c['family']!='clean':profiles[profile,arm].append(values)
            calls=[]
            if arm.startswith('A'):
                for d in rows(p/arm/'decisions.jsonl'):
                    if 'llm' not in d:continue
                    z=d['llm'];calls.append(z)
                    timings.append(dict(stage=stage,job=i,arm=arm,epoch=d['epoch'],model=z['request']['model'],**{k:z[k] for k in ('status','elapsed_seconds','queue_seconds','preparation_seconds','started_ns','ended_ns')}))
                check(len(calls)==values['llm_calls'],p)
            row.update({k:values[k] for k in ['critical_deficit_seconds','protected_time_mean','apply_requests','applied_or_scheduled','verification_breaches','rollback_failures','llm_calls','llm_timeouts','llm_valid','llm_accepted_choices','llm_stale_plans']})
    summary[stage]=dict(jobs=n,**stats)
    print(stage,summary[stage],flush=True)
timings.sort(key=lambda x:x['started_ns'])
check(len(timings)==read(fast/'ops/completed.json')['calls'] and all(a['ended_ns']<=b['started_ns'] for a,b in zip(timings,timings[1:])), 'serialization')
for row in records:
    for k in records[0]:row.setdefault(k,None)
table('records.csv',records);table('calls.csv',timings)
effects=[]
for (stage,arm),items in profiles.items():
    effects.append(dict(stage=stage,arm=arm,n=len(items),deficit_s=mean(r['critical_deficit_seconds'] for r in items),ordinary_pct=100*mean(r['protected_time_mean'] for r in items),
        **{k:sum(r[k] for r in items) for k in ('apply_requests','llm_calls','llm_valid','llm_timeouts','llm_accepted_choices','llm_stale_plans')}))
table('disrupted.csv',effects)
model=Models(Path('runs/late-cascade/model.json'),jobs[0]['config'])
pairs=defaultdict(list)
for r in diag:pairs[r['pair']].append(r)
fore=[];regret=[];decisions=[];false=set()
a,b=model.calibration_bounds()
for k,group in pairs.items():
    ref=next(r for r in group if r['action']['kind']=='noop')
    x=ref['features'];pred=model.forecast(x);fore.append((pred[0],ref['risk']))
    base=model.twin(x+pred+ref['action_features'])
    ranks=[(0,0)]
    for r in group:
        if r is ref:continue
        check(r['features']==x and r['prefix_sha256']==ref['prefix_sha256'],k)
        inp=x+pred+r['action_features'];y=model.twin(inp)
        gain=y[0]-base[0];loss=base[1]-y[1]
        g=r['service'][0]-ref['service'][0];l=ref['service'][1]-r['service'][1]
        admit=model.supported(inp) and gain-a>=.05 and loss+b<=.10
        meets=g>=.05 and l<=.10
        if admit and not meets:false.add(r['seed_group'])
        ranks.append((gain,g))
        decisions.append(dict(pair=k,kind=r['action']['kind'],gain=g,loss=l,pred_gain=gain,pred_loss=loss,passes=admit,meets=meets))
    regret.append(max(t[1] for t in ranks)-max(ranks,key=lambda t:t[0])[1])
table('diagnostic-actions.csv',decisions)
summary['diagnostic_scores']=dict(menus=len(pairs),candidates=len(decisions),brier=mean((p-y)**2 for p,y in fore),prevalence=mean(y for p,y in fore),
    rank_regret=mean(regret),admitted=sum(r['passes'] for r in decisions),qualifying=sum(r['meets'] for r in decisions),
    false_pass=sum(r['passes'] and not r['meets'] for r in decisions),episodes_false=len(false))
summary['calls']={}
for stage in ['all',*amend['stages']]:
    t=[r for r in timings if stage=='all' or r['stage']==stage]
    if t:summary['calls'][stage]=dict(n=len(t),status=Counter(r['status'] for r in t),median_seconds=median(r['elapsed_seconds'] for r in t),queue_median=median(r['queue_seconds'] for r in t),queue_max=max(r['queue_seconds'] for r in t))
dump('verification.json',summary)
print(summary['diagnostic_scores'],summary['calls'])
