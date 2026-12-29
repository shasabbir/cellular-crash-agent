"""Additional descriptive checks for the manuscript. Run from the repository root."""
import json,csv,statistics as st
from collections import defaultdict,Counter
from pathlib import Path
def read(p):return json.loads(p.read_bytes())
def rows(p):return [json.loads(l) for l in p.read_bytes().splitlines()]
def commands(q):
    return [(d['epoch'],d['execution']['verb'],d.get('action') if d['execution']['verb']=='apply' else d.get('restore')) for d in rows(q/'decisions.jsonl') if d['execution']['verb'] in ('apply','restore')]
out=Path('results')
v=Path('runs/final-campaign')
s=Path('runs/planner-v4r')
m=read(Path('runs/final-protocol-v4/manifest.json'))
actions=defaultdict(Counter);g=defaultdict(list);series=defaultdict(list);changes=Counter()
for j in m['jobs']:
    f=j['config']['family'];i=j['id'];stage=j['stage']
    if stage=='nominal':
        d=v/stage/i
        for a in j['arms']:
            p=d/a
            for t,verb,act in commands(p):
                if verb=='apply':actions[f+'-'+a][act['kind']]+=1
            metrics=read(p/'metrics.json')
            g[f,a].append(metrics)
            if f!='clean':g['all',a].append(metrics)
            if f in ('backhaul','cascade','compound'):
                t=read(p/'exogenous.json')['fault_epoch']
                for k,r in enumerate(rows(p/'telemetry.jsonl')[t:t+48]):
                    series[f,a,k].append([r['critical'],r['unaffected']])
    elif stage in ('alternate','companion') and f!='clean':
        b='A-alt' if stage=='alternate' else 'R'
        changes[stage]+=int(commands(s/stage/i/'A')!=commands(s/stage/i/b))
summary={}
for (f,a),items in g.items():
    summary.setdefault(f,{})[a]=dict(recovery=st.mean(x['recovery_seconds'] for x in items) if f!='clean' else None,
        unrecovered=sum(x['recovered']==False for x in items),any_apply=sum(x['apply_requests']>0 for x in items),
        any_starvation=sum(x['late_starved_users']>0 for x in items),rotations=sum(x['rotations'] for x in items))
print(summary['all'],summary['clean'],changes)
(out/'additional.json').write_text(json.dumps(dict(actions=actions,actions_changed=changes,aggregate=summary),indent=2))
with Path('paper/figures/trajectory.csv').open('w',newline='') as fh:
    w=csv.writer(fh);w.writerow(['family','arm','end_s','critical','ordinary'])
    for (f,a,k),items in sorted(series.items()):
        if len(items)!=50:raise ValueError(f)
        w.writerow([f,a,(k+1)/2,*map(st.mean,zip(*items))])
a=read(v/'nominal-analysis.json')
with Path('paper/figures/effects.csv').open('w',newline='') as fh:
    w=csv.writer(fh);w.writerow(['comparison','family','deficit','loss','omit_deficit','omit_loss'])
    for name,d in a['contrasts'].items():
        for f,vals in d['by_family'].items():w.writerow([name,f,*vals,*d['omit_family'][f]])
