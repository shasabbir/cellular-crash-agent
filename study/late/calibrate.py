"""Fit paired conditional means and calibrate the first late intervention gate."""
from development import out,read,write_json,base,digest,verify,read_rows,fingerprint,mean,outcome,now
import math
def fit():
    m=read(out/'matrix.json')
    cp=read(out/'labels-checkpoint.json')
    assert len(cp['done'])==cp['total']==31 and cp['matrix']==digest(out/'matrix.json')
    labels={'fit':[],'calibration':[]}
    missing=[]
    hashes={}
    for j in m['jobs']:
        if j['stage']=='comparison':continue
        p=out/j['id']
        assert digest(p/'complete.json')==cp['done'][j['id']]
        assert read(p/'complete.json')['hashes']==verify(j,p)
        r=read(p/'label.json')
        hashes[j['id']]=digest(p/'label.json')
        assert r['group']==j['group']
        if 'epoch' not in r:
            missing.append(j['id'])
            continue
        t=r['epoch']
        sessions=set()
        for key in ('noop','strict','rotating'):
            f=read_rows(p/key/'telemetry.jsonl')
            sessions.add(read(p/key/'manifest.json')['checkpoint_session'])
            assert fingerprint(f[:t])==r['prefix'] and outcome(f[t:t+4])==r[key]
        assert len(sessions)==1
        labels[j['stage']].append(r)
    def averages(rows):
        return {key:[mean(r[key][k] for r in rows) for k in range(2)] for key in ['noop','strict','rotating']}
    pred=averages(labels['fit'])
    cfg=m['jobs'][0]['config']
    gain=pred['rotating'][0]-pred['noop'][0]
    loss=pred['noop'][1]-pred['rotating'][1]
    minimum,maximum=cfg['min_gain'],cfg['loss_limit']
    slack=min(gain-minimum,maximum-loss)
    scores=[]
    for r in labels['calibration']:
        g=r['rotating'][0]-r['noop'][0]
        l=r['noop'][1]-r['rotating'][1]
        unsafe=g<minimum or l>maximum
        scores.append(dict(group=r['group'],seed=r['seed'],gain=g,loss=l,unsafe=unsafe,
                           score=max(0.,slack) if unsafe else 0.,joint_residual=max(gain-g,l-loss)))
    n=len(scores)
    rank=math.ceil((n+1)*m['coverage'])
    assert n>=10 and rank<=n
    guard=sorted(s['score'] for s in scores)[rank-1]+1e-12
    groups=[r['group'] for rows in labels.values() for r in rows]
    assert len(set(groups))==len(groups)
    b=read(base)
    b['overload']=dict(mode='rotating',groups=groups,reference=pred['noop'],priority=pred['rotating'],
            strategy='joint_action_slack',calibrated=True,joint_buffer=guard,coverage=m['coverage'],
            fit_groups=[r['group'] for r in labels['fit']],calibration_groups=[r['group'] for r in labels['calibration']],
            horizon=4,scope='First eligible late cascade window, fixed nominal configuration only')
    b['validation_selection_groups']=sorted(set(b['validation_selection_groups']).union(groups))
    model=out/'model.json'
    if model.exists():assert read(model)==b
    else:write_json(model,b)
    report=dict(time=now(),base=digest(base),model=digest(model),matrix=digest(out/'matrix.json'),
           labels=hashes,matched=len(groups),missing=missing,fit=pred,calibration=averages(labels['calibration']),
           rank=rank,n=n,unsafe=sum(s['unsafe'] for s in scores),gain=gain,loss=loss,guard=guard,
           admitted=slack>=guard,empirical_joint_residual=sorted(s['joint_residual'] for s in scores)[rank-1],
           scores=scores,interpretation='Gate calibration, not point prediction coverage or a guarantee of long-term service.')
    write_json(out/'calibration.json',report)
    print({k:v for k,v in report.items() if k not in ('labels','scores')})
if __name__=='__main__':fit()
