import json,math
from statistics import variance,NormalDist
from collections import defaultdict
from pathlib import Path
def load(file):return json.loads(Path(file).read_text())
def sizing():
    contrasts={'B2':defaultdict(list),'B2M':defaultdict(list)}
    for r in load('runs/independent-matched/audit.json')['rows']:
        if r['family']!='clean':
            p,b=r['corrected'],r['matched']
            contrasts['B2M'][r['family']].append([p['deficit']-b['deficit'], b['protected_pp']-p['protected_pp']])
    resc={r['seed']:r['rescue'] for r in load('runs/late-cascade/rescue/report.json')['records']}
    for r in load('runs/late-cascade/analysis.json')['rows']:
        if r['family']!='clean':
            p,b=resc.get(r['seed'],r['revised']),r['B2']
            contrasts['B2'][r['family']].append([p['deficit']-b['deficit'],100*(b['protected']-p['protected'])])
    z=2*NormalDist().inv_cdf(.95)
    results={}
    for k,pairs in contrasts.items():
        v={f:[variance(values) for values in zip(*rows)] for f,rows in pairs.items()}
        proxy=[max(t) for t in zip(*v.values())]
        def n(delta,factor):
            return [math.ceil(z*z*(sum(t[i] for t in v.values())+factor*proxy[i])/(6*gap)**2) for i,gap in enumerate([delta,5.])]
        results[k]=dict(variances=v,proxy=proxy,counts={f:len(r) for f,r in pairs.items()},
             nominal=n(.5,1),doubled=n(.5,2),one_second=n(1,2))
    return dict(contrasts=results,per_family=max(50,*[max(r['doubled']) for r in results.values()]),
        delta_s=.5,margin_pp=5,expected_loss_pp=0,marginal_power=.95,one_sided_alpha=.05,
        endpoints=['critical deficit seconds','ordinary loss percentage points'],floor=50)
