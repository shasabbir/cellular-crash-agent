"""Reproduce paired contrasts from the small records CSV, without a simulator or raw archives."""
from pathlib import Path
import json,csv,random,math
from statistics import mean
def quantile(s,p):
    i=p*(len(s)-1)
    return s[int(i)]+(s[math.ceil(i)]-s[int(i)])*(i-int(i))
def same(a,b):
    if not math.isclose(a,b,abs_tol=1e-10):raise ValueError((a,b))
p=Path('results')
with (p/'records.csv').open() as f:rows=list(csv.DictReader(f))
for stage in ('nominal','companion'):
    frozen=json.loads((p/(stage+'-analysis.json')).read_bytes())
    if frozen['counts']!=350:raise ValueError(stage)
    data={}
    for r in rows:
        if r['stage']==stage:data.setdefault(r['family'],{}).setdefault(r['seed'],{})[r['arm']]=r
    if len(data)!=7 or any(len(g)!=50 for g in data.values()):raise ValueError('quota')
    del data['clean']
    permitted=stage=='nominal'
    for name,res in frozen['contrasts'].items():
        a,b=name.split('-vs-')
        pairs=[]
        for family,g in data.items():
            stream=[]
            for seed,arms in g.items():
                def diff(k):return float(arms[a][k])-float(arms[b][k])
                stream.append((diff('critical_deficit_seconds'),-100*diff('protected_time_mean')))
            for idx,vals in enumerate(zip(*stream)):same(mean(vals),res['by_family'][family][idx])
            pairs.append(stream)
        rng=random.Random(18753)
        draws=[[],[]]
        for _ in range(10000):
            x=y=0
            for family in pairs:
                for m,n in rng.choices(family,k=50):
                    x+=m/50;y+=n/50
            draws[0].append(x/6);draws[1].append(y/6)
        upper=[]
        for idx,key in enumerate(('deficit_seconds','ordinary_loss_pp')):
            metric=res[key]
            s=sorted(draws[idx])
            same(mean(v[idx] for family in pairs for v in family),metric['estimate'])
            same(quantile(s,.025),metric['two_sided_95'][0]);same(quantile(s,.975),metric['two_sided_95'][1])
            same(quantile(s,.95),metric['upper_95']);upper.append(quantile(s,.95))
            print(stage,name,key,metric)
        ok=upper[0]<-1e-12 and upper[1]<5-1e-12
        if res['confirmatory']!=permitted or res['joint_pass']!=(ok if permitted else None):raise ValueError(name)
        permitted=permitted and ok
print('All paired estimates, percentile bounds and test decisions reproduced.')
