import sys
sys.path.insert(0,'study/final')
from protocol import *
from statistics import mean
import csv,math
out=RESULTS/'ops'
def report():
    a=load(RESULTS/'nominal-analysis.json')
    audit=load(out/'nominal-audit.json')
    require(a['protocol']==audit['seal']==load(LOCK)['seal'] and a['counts']==audit['jobs']==350,'stage')
    keys='critical_deficit_seconds protected_time_mean simulated_radio_site_energy_j apply_requests applied_or_scheduled verification_breaches rollback_requests rollback_acknowledgements rollback_confirmations rollback_offline rollback_rejected rollback_infeasible rollback_unconfirmed rollback_pending_at_stop rollback_failures late_starved_users late_zero_epochs late_worst_gap late_protected rotations rescue_attempts'.split()
    rows=[]
    for j in load(MATRIX)['jobs']:
        if j['stage']!='nominal':continue
        c=j['config']
        start=generate(c)['fault_epoch']
        for arm in CORE:
            p=RESULTS/'nominal'/j['id']/arm
            m=load(p/'metrics.json')
            frames=run.read_rows(p/'telemetry.jsonl')
            h=frames[start:start+48]
            require([f['epoch'] for f in h]==list(range(start+1,start+49)),p)
            for key,calc in zip(keys,[sum(1-f['critical'] for f in h)*.5,mean(f['unaffected'] for f in h)]):
                require(abs(m[key]-calc)<1e-10,p)
            rows.append(dict(family=c['family'],seed=c['seed'],arm=arm,**{k:m[k] for k in keys}))
    with (out/'nominal-endpoints.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader();w.writerows(rows)
    lines=['# Nominal held-out evaluation','',f"Protocol v4 `{a['protocol']}`",'',
        'All 350 triplets passed file verification. Both endpoints were recomputed from the 48 fully exposed telemetry epochs for all 1,050 records. The primary analysis includes 300 disrupted seeds with equal family weights. The 50 clean controls are descriptive.','',
        '## Ordered comparisons','',
        'Negative differences favor P on both endpoints. The critical contrast is P minus control. Ordinary loss is control minus P in percentage points. The joint test requires both upper bounds below their respective thresholds of zero seconds and five percentage points. Intervals use 10,000 paired, family-stratified bootstrap draws with seed 18753.','',
        '|Contrast|Endpoint|Estimate|Two-sided 95% interval|One-sided 95% upper|','|---|---|---:|---:|---:|']
    def group(f,arm):return [r for r in rows if r['arm']==arm and (r['family']==f if f!='disrupted' else r['family']!='clean')]
    for name,d in a['contrasts'].items():
        ctrl=name.split('-')[-1]
        for k,label,sign in [('critical_deficit_seconds','deficit_seconds',1),('protected_time_mean','ordinary_loss_pp',-100)]:
            v=d[label]
            diff=sign*(mean(r[k] for r in group('disrupted','P'))-mean(r[k] for r in group('disrupted',ctrl)))
            require(abs(diff-v['estimate'])<1e-9,k)
            lo,hi=v['two_sided_95']
            lines.append(f"|{name}|{label}|{diff:.4f}|[{lo:.4f}, {hi:.4f}]|{v['upper_95']:.4f}|")
    for name,d in a['contrasts'].items():
        lines+=['',name+' is '+('exploratory under the fixed sequence.' if not d['confirmatory'] else 'confirmatory and '+('passes' if d['joint_pass'] else 'does not pass')+' the joint test.')]
        lines+=['','|Family|Deficit (s)|Ordinary loss (pp)|Deficit omitting family (s)|Loss omitting family (pp)|','|---|---:|---:|---:|---:|']
        for f,pair in d['by_family'].items():lines.append('|'+f+'|'+'|'.join(f'{x:.4f}' for x in pair+d['omit_family'][f])+'|')
    lines+=['','Family estimates are descriptive. All leave-one-family-out estimates use the other five disruption families.']
    for fam in ['disrupted',*a['means']]:
        lines+=['','## '+fam.replace('_',' ').capitalize(),'','|Metric|P|B2|B2M|','|---|---:|---:|---:|']
        for k in keys:
            agg=mean if k in keys[:3]+['late_protected'] else max if k=='late_worst_gap' else sum
            vals=[agg(r[k] for r in group(fam,arm)) for arm in CORE]
            lines.append('|'+k+' ('+agg.__name__+')|'+'|'.join(f'{v:.5f}' if agg==mean else str(v) for v in vals)+'|')
    lines+=['','Late metrics cover the final 24 epochs of the evaluation window. Starved users count user-episode instances with at least six consecutive misses under continuous connectivity and demand. Worst gap is measured in epochs. Unavailable rollback targets remain unresolved.','',
        '[Resource audit](nominal-audit.json) | [Per-record resource usage](nominal-resources.csv) | [Paired endpoints](nominal-endpoints.csv) | [Frozen analysis](../nominal-analysis.json)']
    (out/'nominal-report.md').write_text('\n'.join(lines)+'\n')
    write(out/'nominal-report-checkpoint.json',dict(seal=a['protocol'],time=now(),hashes=hashes([out/'nominal-report.md',out/'nominal-endpoints.csv',out/'nominal-resources.csv',out/'nominal-audit.json',RESULTS/'nominal-analysis.json',RESULTS/'nominal/checkpoint.json'])))
if __name__=='__main__':report()