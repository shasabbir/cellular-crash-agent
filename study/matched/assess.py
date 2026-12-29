"""Offline paired diagnostic. Recompute endpoints and replay both policies from saved observations."""
from validate import (root,path,model,read,read_rows,write_json,digest,require,verify,check,
                      arms,controller,Models,ForecastOnly,generate,command,service,now)
import random,sys
from statistics import mean,median
from dataclasses import asdict
from collections import Counter

def inspect_arm(j,arm):
    p=root/j['id']/arm
    c=j['config']
    ep=generate(c)
    meta=read(p/'manifest.json')
    f=read_rows(p/'telemetry.jsonl')
    d=read_rows(p/'decisions.jsonl')
    metrics=read(p/'metrics.json')
    m=Models(model,c)
    ctrl=controller('P',c,ep,m) if arm=='corrected' else controller('B2',c,ep,ForecastOnly(m))
    for k,(frame,record) in enumerate(zip(f,d,strict=True),1):
        v,a,r=ctrl.tick(frame)
        require(k==frame['epoch']==record['epoch'] and (v,asdict(a) if v!='none' else None)==command(record),
                (p,k,'decision'))
        for key in ('reason','verification','overload_admitted','forecast','rule'):
            require(record.get(key)==r.get(key),(p,k,key))
        ack=record['execution']
        ctrl.acknowledge(k,v,a,ack['status'],ack['before'],ack['after'])
    start=ep['fault_epoch']
    h=f[start:start+48]
    deficit=sum(1-x['critical'] for x in h)*.5
    prot=mean(x['unaffected'] for x in h)
    require(abs(deficit-metrics['critical_deficit_seconds'])<1e-9 and abs(prot-metrics['protected_time_mean'])<1e-9,p)
    late=service(h[-24:])
    ordinary=[u['id'] for u in h[0]['users'] if not u['critical']]
    never=sum(not any(x['users'][uid]['service'] for x in h[-24:]) for uid in ordinary)
    applied=[x for x in d if command(x)[0]=='apply']
    rot=[x for x in applied if x.get('overload_admitted')]
    require(len(applied)<=c['max_actions'] and len(rot)<=1,'budget')
    if rot:
        t=rot[0]['epoch']
        require(rot[0]['action']['value']==2 and rot[0]['execution']['status']=='confirmed'
                and f[t]['cells'][rot[0]['action']['target']]['priority']==2,'rotation actuation')
    if arm=='matched':require(not any('screen' in r for r in d),'baseline called twin')
    failed=[]
    for r in d:
        if (command(r)[0]=='restore' and r['execution']['status']=='rejected') or r['reason']=='rollback_unconfirmed':
            t=r['epoch']
            k=r.get('restore',{}).get('target')
            failed.append(dict(epoch=t,target=k,online=f[t-1]['cells'][k]['online'] if k is not None else None,reason=r['reason']))
    return dict(deficit=deficit,protected_pp=100*prot,energy=metrics['simulated_radio_site_energy_j'],
           actions=len(applied),confirmed=metrics['applied_or_scheduled'],rollbacks=metrics['rollback_confirmations'],
           failures=metrics['rollback_failures'],failed=failed,rotations=len(rot),rotation_epoch=t0(rot),
           rotation_pass=sum(r.get('verification')=='pass' and r.get('action_epoch')==t0(rot) for r in d if rot),
           prior=sum(x['epoch']<t0(rot) for x in applied if rot),rescues=sum(x['reason']=='ordinary_radio_rescue' for x in applied),
           rescue_pass=sum(bool(x.get('rescue_users')) and x['verification']=='pass' for x in d),
           protected_users=len(ordinary),never=never,late=late,shared=bool(meta.get('shared_physical_trajectory')),
           trace=meta['trace_total_bytes'],peak_kib=meta['simulator_peak_ram_kib'],wall=meta['wall_seconds'])
def t0(rot):
    return rot[0]['epoch'] if rot else None
def group(rows):
    g={'n':len(rows),'changed':sum(r['first'] is not None for r in rows)}
    for a in arms:
        v=[r[a] for r in rows]
        s=g[a]={k:mean(x[k] for x in v) for k in ('deficit','protected_pp','energy')}
        s.update({k:sum(x[k] for x in v) for k in ('actions','confirmed','rollbacks','failures','rotations',
            'rotation_pass','prior','rescues','rescue_pass','never','protected_users','shared','trace')})
        s.update(late_zero=sum(x['late']['zero'] for x in v),late_gaps=sum(x['late']['starved'] for x in v),
                 gap_episodes=sum(x['late']['starved']>0 for x in v),worst_gap=max(x['late']['max_gap'] for x in v),
                 late_critical_pp=100*mean(x['late']['critical'] for x in v),
                 late_ordinary_pp=100*mean(x['late']['ordinary'] for x in v))
    deltas=[r['corrected']['deficit']-r['matched']['deficit'] for r in rows]
    g.update(wins=sum(x<0 for x in deltas),ties=sum(x==0 for x in deltas),median=median(deltas),
             delta=mean(deltas),protected_delta=g['corrected']['protected_pp']-g['matched']['protected_pp'])
    return g

def bootstrap(groups):
    rng=random.Random(14809)
    samples=[]
    for _ in range(10000):
        dx=dy=0.
        for data in groups:
            for a,b in rng.choices(data,k=len(data)):
                dx+=a/len(data)
                dy+=b/len(data)
        samples.append((dx/len(groups),dy/len(groups)))
    return [[sorted(v)[idx] for idx in (249,9749)] for v in zip(*samples)]
def main():
    protocol=check()
    cp=read(root/'checkpoint.json')
    require(cp['protocol']==digest(path),'protocol identity')
    rows=[]
    for j in protocol['jobs']:
        if j['id'] not in cp['completed']:continue
        q=root/j['id']/'complete.json'
        require(digest(q)==cp['completed'][j['id']] and read(q)==verify(j),q)
        row=dict(job=j['id'],family=j['config']['family'],first=read(q)['first_difference'])
        for a in arms:row[a]=inspect_arm(j,a)
        rows.append(row)
    if not rows:return
    families=sorted(set(r['family'] for r in rows)-{'clean'})
    groups={}
    for name in families+['clean','pooled_disruptions','all']:
        s=[r for r in rows if name=='all' or r['family']==name or name=='pooled_disruptions' and r['family']!='clean']
        if not s:continue
        g=groups[name]=group(s)
        print(name,g['n'],*[round(g[a][k],3) for k in ('deficit','protected_pp') for a in arms],g['wins'],g['ties'])
    result=dict(updated=now(),complete=len(rows)==32,protocol=digest(path),groups=groups,rows=rows,
          traces=sum(groups['all'][a]['trace'] for a in arms),peak_kib=max(r[a]['peak_kib'] or 0 for a in arms for r in rows),
          decision_checks=160*len(rows),prefix_checks=len(rows))
    if result['complete']:
        eq=result['equal_family']={a:{k:mean(groups[n][a][k] for n in families) for k in ('deficit','protected_pp','energy')} for a in arms}
        x=eq['corrected']['deficit']-eq['matched']['deficit']
        y=eq['corrected']['protected_pp']-eq['matched']['protected_pp']
        data={n:[tuple(r['corrected'][k]-r['matched'][k] for k in ('deficit','protected_pp')) for r in rows if r['family']==n] for n in families}
        eq.update(delta=x,protected_delta=y,intervals=bootstrap(list(data.values())),cascade_intervals=bootstrap([data['cascade']]),
                  leave_out={n:[mean(groups[k][metric] for k in families if k!=n) for metric in ('delta','protected_delta')] for n in families})
        result['checks']=dict(favorable_deficit=x<0,within_margin=y>-5,direction_robust=all(z[0]<0 for z in eq['leave_out'].values()),
            both_rotate=all(groups['cascade'][a]['rotations']>0 for a in arms),no_group_starvation=groups['cascade']['corrected']['late_zero']==0,
            no_individual_gaps=groups['cascade']['corrected']['late_gaps']==0,no_failed_restores=groups['all']['corrected']['failures']==0)
        print(eq,result['checks'])
    write_json(root/('audit.json' if result['complete'] else 'interim.json'),result)
if __name__=='__main__':main()
