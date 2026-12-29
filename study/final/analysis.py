"""Require a complete locked stage. Never impute or inspect interim effects."""
from protocol import RESULTS,MATRIX,verify,require,load,write,digest
from launch import completed
from policies import CORE
from statistics import mean
from collections import defaultdict
import random,sys

def interval(series):
    s=sorted(series)
    def at(p):
        k=(len(s)-1)*p
        i=int(k)
        return s[i]+(s[min(i+1,len(s)-1)]-s[i])*(k-i)
    return dict(two_sided_95=[at(.025),at(.975)],upper_95=at(.95))

def estimates(rows,analysis,sequence,confirm=True):
    families=analysis['families']
    by=defaultdict(list)
    for family,metrics in rows:
        by[family].append(metrics)
    require(set(by)==set(families)|{'clean'},'family mismatch')
    result={}
    permitted=confirm
    for treatment,control in sequence:
        pairs={f:[(m[treatment]['critical_deficit_seconds']-m[control]['critical_deficit_seconds'],
                   100*(m[control]['protected_time_mean']-m[treatment]['protected_time_mean'])) for m in by[f]] for f in families}
        per={f:[mean(z) for z in zip(*data)] for f,data in pairs.items()}
        point=[mean(z) for z in zip(*per.values())]
        rng=random.Random(analysis['seed'])
        draws=[[],[]]
        for _ in range(analysis['draws']):
            x=y=0.
            for sample in pairs.values():
                for a,b in rng.choices(sample,k=len(sample)):
                    x+=a/len(sample)
                    y+=b/len(sample)
            draws[0].append(x/len(families))
            draws[1].append(y/len(families))
        bounds=[interval(d) for d in draws]
        passed=bounds[0]['upper_95'] < -1e-12 and bounds[1]['upper_95'] < analysis['margin_pp']-1e-12
        result[treatment+'-vs-'+control]=dict(
            deficit_seconds=dict(estimate=point[0],**bounds[0]),
            ordinary_loss_pp=dict(estimate=point[1],**bounds[1]),
            confirmatory=permitted,joint_pass=passed if permitted else None,
            by_family=per,omit_family={k:[mean(per[f][i] for f in families if f!=k)
                                        for i in (0,1)] for k in families})
        permitted=permitted and passed
    return result

def analyze(stage):
    lock=verify()
    jobs=[j for j in load(MATRIX)['jobs'] if j['stage']==stage]
    folder=RESULTS/stage
    cp=load(folder/'checkpoint.json')
    require(cp['protocol']==lock['seal'] and not cp['errors'] and set(cp['done'])=={j['id'] for j in jobs},'stage incomplete')
    rows=[]
    for j in jobs:
        p=folder/j['id']
        require(completed(p,j,lock)==cp['done'][j['id']],p)
        rows.append((j['config']['family'],{a:load(p/a/'metrics.json') for a in j['arms']}))
    primary=stage=='nominal'
    pairs=lock['fixed_sequence'] if primary else [['A','R']]
    contrasts=estimates(rows,lock['analysis'],pairs,primary)
    summaries={}
    for f in lock['analysis']['families']+['clean']:
        summaries[f]={}
        for a in jobs[0]['arms']:
            values=[m[a] for k,m in rows if k==f]
            summaries[f][a]={name:mean(v[name] for v in values) for name in values[0]
                             if all(isinstance(v.get(name),(float,int)) for v in values)}
    write(RESULTS/(stage+'-analysis.json'),dict(protocol=lock['seal'],counts=len(rows),contrasts=contrasts,means=summaries))

if __name__=='__main__':
    require(sys.argv[1] in ('nominal','companion'),'choose nominal or companion')
    analyze(sys.argv[1])
