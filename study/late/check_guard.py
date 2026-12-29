"""Offline checks against saved development frames and controlled service failures."""
from development import read,read_rows,generate,base,out
from controller import Controller
from models import Models
from copy import deepcopy
def check():
    jobs=[j for j in read(out/'matrix.json')['jobs'] if j['stage']=='fit']
    n=0
    for j in jobs:
        p=out/j['id']
        if not (p/'label.json').exists():continue
        r=read(p/'label.json')
        if 'epoch' not in r:continue
        c=j['config']
        ep=generate(c)
        model=Models(out/'model.json' if (out/'model.json').exists() else base,c)
        if 'overload' not in model.bundle:
            model.bundle['overload']=dict(mode='rotating',calibrated=True,reference=[.06,.06],
                    priority=[.85,.32],joint_buffer=.01)
        t=r['epoch']
        frames=read_rows(p/'rotating'/'telemetry.jsonl')
        original=Controller('P',c,ep,Models(base,c))
        if any(original.tick(frame)[0]!='none' for frame in frames[:t]):
            print('Excluded incompatible no-action history',j['id'])
            continue
        for scenario in ['normal','aggregate','individual','uncalibrated','blocked']:
            m=deepcopy(model)
            if scenario=='uncalibrated':m.bundle['overload']['calibrated']=False
            if scenario=='blocked':m.bundle['overload']['joint_buffer']=1.
            ctrl=Controller('P',c,ep,m)
            for frame in frames[:t]:
                v,a,d=ctrl.tick(frame)
            if scenario in ('blocked','uncalibrated'):
                assert not d.get('overload_admitted')
                continue
            assert v=='apply' and a.value==2 and a.target==r['target']
            ctrl.acknowledge(t,v,a,'confirmed',0,2)
            for k in range(6):
                f=deepcopy(frames[t+k%4])
                f.update(epoch=t+1+k,receipt_epoch=t+1+k,critical=.9,unaffected=.3)
                if scenario=='aggregate' and k>=3:f['unaffected']=0.
                for u in f['users']:
                    if not u['critical']:
                        u.update(connected=1,offered=18,service=int(scenario!='individual'))
                v,a,d=ctrl.tick(f)
                if k==2:assert d['verification']=='pass'
            if scenario=='normal':assert v!='restore'
            else:
                assert v=='restore' and a.value==0 and d['reason']=='ordinary_service_guard'
                ctrl.acknowledge(t+6,v,a,'confirmed',2,0)
                x=deepcopy(f)
                x.update(epoch=t+7,receipt_epoch=t+7)
                x['cells'][r['target']]['priority']=0
                assert ctrl.tick(x)[2]['reason']=='rollback_confirmed'
        n+=1
    assert n
    print('Guard, calibration refusal, restoration and confirmation checks passed on',n,'fitting prefixes')
if __name__=='__main__':check()
