"""Read-only audit of completed development jobs. Never creates simulation tasks."""
from development import out,read,read_rows,write_json,digest,mean,verify,now,base
from itertools import combinations,groupby
from statistics import median
from math import ceil
import random
arms=('original','revised','B2')
def command(d):
    v=d['execution']['verb']
    return (v,d.get('action') if v=='apply' else d.get('restore') if v=='restore' else None)
def service(frames):
    def missed(u):
        return u['connected'] and u['offered'] and not u['service']
    def gap(i):
        return max((len(list(g)) for bad,g in groupby(frames,lambda f:bool(missed(f['users'][i]))) if bad),default=0)
    gaps=[gap(u['id']) for u in frames[0]['users'] if not u['critical']]
    return dict(ordinary=mean(f['unaffected'] for f in frames),critical=mean(f['critical'] for f in frames),
                zero=sum(f['unaffected']==0 for f in frames),starved=sum(x>=6 for x in gaps),max_gap=max(gaps))
def audit_job(j):
    p=out/j['id']
    assert read(p/'complete.json')['hashes']==verify(j,p)
    record=dict(job=j['id'],family=j['config']['family'],seed=j['config']['seed'],prefix={})
    trajectories={}
    histories={}
    sessions=set()
    for a in arms:
        folder=p/a
        m=read(folder/'manifest.json')
        assert m['policy']==a and m['seed_group']==j['group'] and m['model_sha256']==digest(out/'model.json' if a=='revised' else base)
        sessions.add(m['checkpoint_session'])
        f=trajectories[a]=read_rows(folder/'telemetry.jsonl')
        d=histories[a]=read_rows(folder/'decisions.jsonl')
        assert len(f)==len(d)==80
        start=read(folder/'exogenous.json')['fault_epoch']
        metrics=read(folder/'metrics.json')
        late=service(f[start+24:start+48])
        rec=record[a]=dict(deficit=metrics['critical_deficit_seconds'],protected=metrics['protected_time_mean'],
                      actions=metrics['applied_or_scheduled'],rollbacks=metrics['rollback_confirmations'],
                      failures=metrics['rollback_failures'],shared=m.get('shared_physical_trajectory'),
                      guard=sum(x['reason']=='ordinary_service_guard' for x in d),late=late)
        decisions=[x for x in d if x.get('overload_admitted') and command(x)[0]=='apply']
        if decisions:
            assert a=='revised' and len(decisions)==1
            step=decisions[0]
            t=step['epoch']
            assert step['action']['value']==2 and step['execution']['status']=='confirmed'
            v=next(x for x in d if x.get('action_epoch')==t)
            rec.update(trigger=t,verification=v['verification'],prior=sum(command(x)[0]=='apply' for x in d[:t-1]),
                       post=service(f[t:start+48]),full_post=service(f[t:]))
    assert len(sessions)==1
    for a,b in combinations(arms,2):
        t=next((i for i,(x,y) in enumerate(zip(histories[a],histories[b]),1) if command(x)!=command(y)),None)
        assert trajectories[a][:t]==trajectories[b][:t],(j['id'],a,b,t)
        assert [r['execution'] for r in histories[a][:(t-1 if t else None)]]==[r['execution'] for r in histories[b][:(t-1 if t else None)]]
        record['prefix'][a+'-'+b]=t
    return record
def summary(rows):
    res={}
    for family in sorted({r['family'] for r in rows}|{'disruptions'}):
        sample=[r for r in rows if (r['family']!='clean' if family=='disruptions' else r['family']==family)]
        if not sample:continue
        group=res[family]={'n':len(sample)}
        for a in arms:
            data=[r[a] for r in sample]
            group[a]={key:mean(r[key] for r in data) for key in ('deficit','protected')}
            group[a].update({key:sum(r[key] for r in data) for key in ('actions','rollbacks','failures','guard')})
            group[a]['late']={k:mean(r['late'][k] for r in data) for k in data[0]['late']}
            group[a]['episodes_starved']=sum(bool(r['late']['starved']) for r in data)
        for b in ('original','B2'):
            delta=[r['revised']['deficit']-r[b]['deficit'] for r in sample]
            group['vs_'+b]=dict(delta=mean(delta),median=median(delta),wins=sum(d<0 for d in delta),
                ties=sum(d==0 for d in delta),protected_pp=100*(group['revised']['protected']-group[b]['protected']))
            if family=='cascade' and len(delta)==12:
                rng=random.Random(14809)
                dist=sorted(mean(rng.choices(delta,k=len(delta))) for _ in range(10000))
                group['vs_'+b]['exploratory_paired_bootstrap_95']=[dist[249],dist[9749]]
        print(family,len(sample),*[round(group[a]['deficit'],3) for a in arms],*[round(group[a]['protected']*100,2) for a in arms])
    return res
def main():
    matrix=read(out/'matrix.json')
    totals=[]
    rows=[]
    for j in matrix['jobs']:
        p=out/j['id']
        if not (p/'complete.json').exists():continue
        if j['stage']=='comparison':rows.append(audit_job(j))
        for path in p.glob('*/manifest.json'):
            m=read(path)
            totals.append(dict(job=j['id'],stage=j['stage'],arm=path.parent.name,seed=m['seed'],
                ns_seed=m['ns_seed'],ns_run=m['ns_run'],seconds=m['wall_seconds'],peak_kib=m['simulator_peak_ram_kib'],
                bytes=m['trace_total_bytes'],shared=m.get('shared_physical_trajectory')))
    resources={}
    for stage in ('fit','calibration','comparison'):
        data=[v for v in totals if v['stage']==stage]
        if data:resources[stage]=dict(traces=len(data),bytes=sum(v['bytes'] for v in data),
                  peak_kib=max(v['peak_kib'] or 0 for v in data),shared=sum(bool(v['shared']) for v in data))
    results=summary(rows)
    print(resources)
    print('actions',[(r['seed'],r['revised'].get('trigger'),r['revised'].get('prior'),r['revised'].get('verification'),r['revised']['guard'],r['revised']['late']['starved']) for r in rows if r['family']=='cascade'])
    write_json(out/'analysis.json',dict(updated=now(),complete=len(rows)==32,groups=results,rows=rows,
        resources=resources,runs=totals,prefixes_checked=len(rows)*3))
if __name__=='__main__':main()
