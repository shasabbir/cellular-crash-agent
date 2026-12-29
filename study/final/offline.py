"""Exercise the final decision path with saved development observations only."""
from policies import *
from controller import Action
from run import read_rows, write_json
from sizing import load
from collections import Counter

OUT=Path('runs/final-protocol-v4')
MODEL=Path('runs/late-cascade/model.json')


def replay():
    cases = [(arm,f.parent) for arm,name in [('P','corrected'),('B2M','matched')]
             for f in sorted(Path('runs/independent-matched').glob('*/'+name+'/manifest.json'))]
    cases += [('B2',f.parent) for f in sorted(Path('runs/late-cascade').glob('comparison-*/B2/manifest.json'))]
    totals=Counter()
    suppressed=[]
    for arm,p in cases:
        c=load(p/'config.json')
        ep=generate(c)
        meta=load(p/'manifest.json')
        if ep['split']!='validation' or ep['episode_id']!=meta['episode_id']:
            raise ValueError(p)
        for name,h in meta['trace_sha256'].items():
            if run.digest(p/name)!=h:raise ValueError(p/name)
        ctrl=factory(arm,c,ep,Models(MODEL,c))
        decisions=[]
        for f,old in zip(read_rows(p/'telemetry.jsonl'),read_rows(p/'decisions.jsonl'),strict=True):
            v,a,r=ctrl.tick(f)
            x=old['execution']
            if r['reason']=='rollback_target_offline':
                if (x['verb'],x['status'])!=('restore','rejected') or f['cells'][old['restore']['target']]['online']:
                    raise ValueError((p,old))
                suppressed.append([arm,p.parent.name,f['epoch'],old['restore']['target']])
                x=dict(verb='none',status='noop',before=None,after=None)
            elif (v,asdict(a) if v!='none' else None)!=command(old):
                raise ValueError((p,f['epoch'],v,old['reason']))
            if v=='restore' and not f['cells'][a.target]['online']:
                raise ValueError('offline request')
            ctrl.acknowledge(f['epoch'],v,a,x['status'],x['before'],x['after'])
            decisions.append(dict(r,execution=x))
        if len(decisions)!=80:raise ValueError(p)
        totals[arm]+=1
        totals['epochs']+=len(decisions)
        totals.update(rollback_counts(decisions))
    if [totals[a] for a in CORE]!=[32]*3 or not suppressed:
        raise ValueError(totals)
    return dict(counts=dict(totals),suppressed=suppressed)


def check_guard():
    c=load(Path('runs/pre-main-readiness/selected-policy-config.json'))
    ep=generate(c)
    tested=0
    for arm in CORE:
        for kind,before in [('handover',1),('power',24),('priority',0)]:
            action=Action(kind,1,0,before)
            ctrl=factory(arm,c,ep,Models(MODEL,c))
            ctrl.acknowledge(1,'restore',action,'scheduled',before,before)
            for t in [2,3]:
                f=dict(epoch=t,receipt_epoch=t,cells=[{},dict(online=0,priority=0,power_dbm=24)],
                       users=[dict(connected=1,cell=1)])
                v,a,d=ctrl.tick(f)
                if t==2 and (d.get('rollback_status')!='offline_after_ack' or ctrl.restore_pending):
                    raise ValueError((arm,kind,d))
                if t==3 and d.get('rollback_status'):raise ValueError('duplicate')
            tested+=1
    return tested

if __name__=='__main__':
    result=replay()
    result['post_ack_offline_cases']=check_guard()
    if (OUT/'lock.json').exists():
        if load(OUT/'offline.json')!=result:raise ValueError('Frozen decisions differ')
    else:
        write_json(OUT/'offline.json',result)
    print(result)
