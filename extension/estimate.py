"""Read-only sizing and scheduling arithmetic. No simulator, model, network or non-stdlib dependencies."""
from pathlib import Path
from collections import defaultdict
from statistics import mean, variance, NormalDist
import json, csv, math, argparse, heapq

root = Path(__file__).resolve().parents[1]
def load_rows(name):
    with (root/'results'/name).open(newline='') as f:
        return list(csv.DictReader(f))

def historical():
    pairs = defaultdict(dict)
    for r in load_rows('nominal-endpoints.csv'):
        if r['family'] != 'clean':
            pairs[r['seed']][r['arm']] = r
    assert len(pairs) == 300 and all(set(p)=={'P','B2','B2M'} for p in pairs.values())
    def deficit(row):
        return float(row['critical_deficit_seconds'])
    tails, cut = {}, {}
    for a in ('P','B2M','B2'):
        vals = sorted(deficit(p[a]) for p in pairs.values())
        tails[a],cut[a] = mean(vals[-30:]),vals[-31]
    z = 2*NormalDist().inv_cdf(.95)
    sizing = {}
    for metric,gap in [('tail',1),('mean',.25),('loss',5)]:
        def value(p,a):
            if metric=='tail':
                return 10*max(0,deficit(p[a])-cut[a])
            if metric=='mean':
                return deficit(p[a])
            return -100*float(p[a]['protected_time_mean'])
        groups = defaultdict(list)
        for p in pairs.values():
            groups[p['P']['family']].append(value(p,'P')-value(p,'B2M'))
        assert len(groups)==6 and all(len(x)==50 for x in groups.values())
        v = sum(variance(x) for x in groups.values())
        need = z*z*v/(6*gap)**2
        sizing[metric]=dict(distance=gap,sum_variances=round(v,5),base_n=math.ceil(need),inflated_n=math.ceil(1.5*need))
    return dict(v4_tail_means=tails,v4_quantiles=cut,proxy_sizing=sizing)

def estimate(n,workers,exponent=None,slowdown=1,overhead=.15):
    rows=load_rows('records.csv')
    def anchor(stage,arm,count):
        data=[float(r['wall_seconds']) for r in rows if r['stage']==stage and r['arm']==arm]
        assert len(data)==count
        return mean(data)
    t3=anchor('companion','B0',350)
    t7=anchor('scale','P',42)
    exp=math.log(t7/t3)/math.log(7/3) if exponent is None else exponent
    sec={3:t3,7:t7,19:t7*(19/7)**exp}
    items=[]
    def stage(key,sites,jobs,cost,cap=workers,units=1):
        # One matched seed stays on one worker. Whole waves round up stragglers.
        count=min(jobs,cap)
        waves=math.ceil(jobs/count)
        items.append(dict(stage=key,sites=sites,jobs=jobs,worker_cap=cap,arms_or_replays=units,
                          full_run_equivalents_per_job=cost,waves=waves,
                          hours=waves*cost*sec[sites]*slowdown/3600))
    for w in [16,20,22,24]:
        stage('pilot3-'+str(w),3,2*w,1,w)
    for w in [20,24]:
        stage('pilot7-'+str(w),7,2*w,1,w)
    stage('pilot19-short',19,2,.25,2)
    stage('pilot19-full',19,24,1,24)
    stage('development-labels',3,7*120,2)
    stage('on-policy-refresh',3,7*40,2)
    stage('development-transfer',7,7*6,2)
    stage('tuning',3,7*12,12,units=12)
    stage('validation',3,7*30,9,units=9)
    stage('diagnostic',3,7*30,2)
    stage('nominal',3,7*n,9,units=9)
    stage('ablation',3,7*20,8,units=8)
    stage('stress',3,7*12*6,4,units=4)
    stage('long',3,7*12,12,units=4)
    stage('scale7',7,7*12,4,units=4)
    stage('scale19',19,7*6,3,units=3)
    # Keep planning gates separate. After freeze, backfill idle slots without splitting seed groups.
    pre=sum(x['hours'] for x in items[:13])
    assert items[13]['stage']=='diagnostic'
    tasks=[x['hours']/x['waves'] for x in items[13:] for _ in range(x['jobs'])]
    slots=[0.]*workers
    for t in sorted(tasks,reverse=True):
        heapq.heapreplace(slots,slots[0]+t)
    pooled=(pre+max(slots))*(1+overhead)
    raw=sum(x['hours'] for x in items)
    sw=sum(x['jobs']*x['full_run_equivalents_per_job']*sec[x['sites']]*slowdown/3600 for x in items)
    return dict(pooled_hours=pooled,pooled_days=pooled/24,pre_freeze_hours=pre*(1+overhead),workers_after_pilot=workers,planning_n=n,exponent=exp,per_arm_s=sec,
                slowdown=slowdown,overhead=overhead,total_jobs=sum(x['jobs'] for x in items),
                worker_hours=sw,raw_hours=raw,budget_hours=raw*(1+overhead),
                budget_days=raw*(1+overhead)/24,
                hours_by_sites={k:sum(x['hours'] for x in items if x['sites']==k)*(1+overhead) for k in sec},
                stages=items)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--n',type=int,default=140)
    ap.add_argument('--workers',type=int,default=24)
    ap.add_argument('--exponent',type=float)
    ap.add_argument('--slowdown',type=float,default=1)
    ap.add_argument('--overhead',type=float,default=.15)
    a=ap.parse_args()
    if min(a.n,a.workers,a.slowdown)<=0 or a.overhead<0:ap.error('invalid input')
    result=estimate(**vars(a))
    result.update(historical())
    result['scenarios']={}
    for name,w,e,s in [('quadratic',24,2,1),('central',24,None,1),('contention',24,None,1.15),
                       ('previous_pool',20,None,1),('expanded_wsl',32,None,1),('high',20,3.5,1.15),('quartic',24,4,1)]:
        r=estimate(a.n,w,e,s,a.overhead)
        result['scenarios'][name]={k:r[k] for k in ['workers_after_pilot','exponent','slowdown','budget_hours','budget_days','pooled_hours','pooled_days']}
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    main()
