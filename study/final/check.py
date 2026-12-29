"""Offline regression tests using static fixtures and archived development observations."""
from protocol import *
from policies import factory,rollback_counts
from analysis import estimates
from launch import check_prefix
from offline import replay,check_guard
from models import Models
from collections import Counter

def reject(call):
    try:call()
    except ValueError:return
    raise AssertionError('invalid case accepted')

def test():
    verify_training()
    jobs=load(MATRIX)['jobs']
    s=sizing()
    n=s['per_family']
    require(load(ROOT/'sizing.json')==s and fingerprint(make_jobs(n))==load(MATRIX)['sha256'],'sizing or matrix')
    require(set(j['stage'] for j in jobs)==set(STAGES),'missing stages')
    dev=load(DEV/'protocol.json')
    excluded=set(dev['prior_groups'])|{j['group'] for j in dev['jobs']}
    primary=[j for j in jobs if j['stage']=='nominal']
    old=load(PRIOR/'manifest.json')['jobs']
    require(n==50 and len(jobs)==994 and jobs[:len(old)]==old,'allocation or lineage')
    require(len({(j['stage'],j['id']) for j in jobs})==len(jobs),'duplicate job')
    companion=[j for j in jobs if j['stage']=='companion']
    require(companion==[dict(j,stage='companion',arms=['B0','B1','B3','B4','R','A'],policy='secondary')
                        for j in primary],'unpaired companion')
    require(all(j['arms']==list(CORE) and j['policy']=='corrected' for j in primary),'arm mismatch')
    require(Counter(j['config']['family'] for j in primary)=={f:n for f in FAMILIES},'quotas')
    require(len({j['config']['seed'] for j in primary})==7*n,'duplicate seed')
    for j in jobs:
        ep=generate(j['config'])
        require(ep['split']=='test' and ep['seed_group'] not in excluded and ep['episode_id']==j['episode_id'],'split error')
    c=dev['jobs'][0]['config']
    ep=generate(c)
    predictor=Models(MODEL,c)
    for name in CORE:
        a=factory(name,c,ep,predictor)
        require(hasattr(a.model,'twin')==(name=='P'),'twin exposure')
    reject(lambda:factory('P',dict(c,telemetry_delay_epochs=1),ep,predictor))
    require(replay()=={k:v for k,v in load(ROOT/'offline.json').items() if k!='post_ack_offline_cases'},'decision drift')
    require(check_guard()==9,'offline confirmation')
    f={a:[1,2] for a in CORE}
    d={a:[{'execution':dict(verb='none',status='noop')}]*2 for a in CORE}
    check_prefix(f,d)
    reject(lambda:check_prefix(dict(f,B2M=[1,3]),d))
    require(rollback_counts([dict(reason='rollback_requested',execution=dict(verb='restore',status='rejected'))])['rollback_rejected']==1,'rejection')
    families=[f for f in FAMILIES if f!='clean']
    options=dict(families=families,draws=1000,seed=18753,margin_pp=5)
    def contrast(x,y,z):
        def value(t,p):return dict(critical_deficit_seconds=t,protected_time_mean=p)
        rows=[(f,dict(P=value(x,y),B2=value(2,.5),B2M=value(z,.5))) for f in FAMILIES for _ in range(2)]
        stats=estimates(rows,options,[['P','B2'],['P','B2M']])
        return [r['joint_pass'] for r in stats.values()]
    require(contrast(1,.5,2)==[True,True] and contrast(2,.5,3)==[False,None]
            and contrast(1,.44,3)==[False,None] and contrast(1,.45,3)==[False,None]
            and contrast(1,.5,.5)==[True,False],'endpoint gates')
    print('Offline checks passed')
    if LOCK.exists():
        verify()
        return
    write(ROOT/'tests.json',dict(passed=True,when=now(),jobs_checked=len(jobs),nominal=len(primary),
          excluded_groups=len(excluded),decision_epochs=7680,confirmation_cases=9,contrast_cases=5,
          source=sources(),launches=0))
if __name__=='__main__':test()
