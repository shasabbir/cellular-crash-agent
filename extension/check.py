"""Verify the preserved v4 evidence, v5 plan and scheduling calculations offline."""
import hashlib
import json
import math
from pathlib import Path
import estimate
import cpu

root=Path(__file__).resolve().parents[1]
cp=root/'extension/checkpoints'
def read(path):
    return json.loads(path.read_bytes())
def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
def require(condition,label):
    if not condition: raise ValueError(str(label))
def check():
    old=read(cp/'00-baseline.json')
    design=read(cp/'01-design.json')
    state=read(cp/'cpu-01/current.json')
    current=read(cp/'current.json')
    release=read(cp/'03-implementation.json')
    offline=read(cp/'02-offline.json')
    audit=read(cp/'03a-handoff.json')
    archived=cp/'implementation-03'
    old_pointer=read(archived/'current.json')
    require(old_pointer['checkpoint']=='03-implementation' and old_pointer['checkpoint_sha256']==digest(cp/'03-implementation.json'),'implementation identity')
    require(current['checkpoint']=='03a-handoff' and current['checkpoint_sha256']==digest(cp/'03a-handoff.json'),'handoff identity')
    require(audit['previous_sha256']==digest(archived/'current.json'),'implementation pointer')
    require(audit['v5_launches']==0 and audit['planned_counts']==release['planned_counts'],'audit scope')
    require(current['simulation_authorized'] is False and current['v5_launches']==0 and current['protocol_frozen'] is False,'pre-pilot state')
    require(release['previous_sha256']==digest(cp/'02-offline.json') and offline['previous_sha256']==digest(cp/'cpu-01/current.json'),'checkpoint chain')
    for manifest in (offline,release,audit):
        for name,h in manifest['files'].items():
            path=root/name
            if manifest is release and (archived/path.name).is_file():
                path=archived/path.name
            value=hashlib.sha256(path.read_text(encoding='utf8').encode()).hexdigest() if name=='PLAN.md' else digest(path)
            require(value==h,name)
    handoff=read(cp/'01-cpu.json')
    prior=cp/'design-01'
    require(state['checkpoint']=='01-cpu' and state['checkpoint_sha256']==digest(cp/'01-cpu.json'),'CPU checkpoint identity')
    require(digest(prior/'current.json')==handoff['previous_state_sha256'],'design pointer')
    require(read(prior/'current.json')['design_sha256']==state['design_sha256'],'design history')
    require(handoff['previous']==read(prior/'current.json')['checkpoint'],'checkpoint order')
    require(state['next']==read(prior/'current.json')['next'],'resume step')
    require(state['v5_launches']==0 and state['protocol_frozen'] is False,'handoff status')
    require(state['simulation_authorized'] is False and cpu.PROFILE['simulation_authorized'] is False,'launch state')
    require(state['design_sha256']==digest(cp/'01-design.json'),'checkpoint identity')
    require(design['parent']==old['parent'],'parent')
    missing=[]
    for name,h in old['original_sha256'].items():
        path=root/(old['plan_copy'] if name=='PLAN.md' else name)
        if not path.exists() and name=='runs/pre-main-readiness/study-checkpoint.json':
            missing.append(name)
            continue
        require(digest(path)==h,name)
    for name,h in design['inputs'].items():
        path=prior/Path(name).name if name in ('PLAN.md','extension/check.py') else root/name
        require(digest(path)==h,name)
    for name,h in handoff['inputs'].items():
        path=cp/'cpu-01'/Path(name).name if name in ('PLAN.md','extension/check.py') else root/name
        value=hashlib.sha256(path.read_text(encoding='utf8').encode()).hexdigest() if name=='PLAN.md' else digest(path)
        require(value==h,name)
    require((root/'PLAN.md').read_text(encoding='utf8').endswith((root/old['plan_copy']).read_text(encoding='utf8')),'plan history')
    for name,h in read(root/'runs/final-protocol-v4/lock.json')['source'].items():
        require(digest(root/name)==h,name)
    saved=read(root/'extension/runtime.json')
    result=estimate.estimate(140,24)
    for k in ('worker_hours','pooled_hours','budget_hours','pre_freeze_hours'):
        require(math.isclose(result[k],saved[k],rel_tol=1e-10),k)
    require(result['total_jobs']==saved['total_jobs']==3778,'jobs')
    require(estimate.historical()['proxy_sizing']==saved['proxy_sizing'],'sizing')
    require(result['worker_hours']/24<=result['pooled_hours']<=result['budget_hours'],'throughput')
    require(estimate.estimate(140,20)['pooled_hours']>result['pooled_hours'],'capacity sensitivity')
    require(estimate.estimate(180,24)['pooled_hours']>=result['pooled_hours'],'size sensitivity')
    profile=cpu.PROFILE
    require(profile['device']=='cpu' and profile['gpu_required'] is False,'CPU only')
    require(profile['planning_n']==state['provisional_seeds_per_family']==140,'sample allocation')
    require(profile['jobs']==state['planned_jobs']==design['planned_jobs']==3778,'scope')
    stages={row['stage']:row for row in result['stages']}
    for stage,jobs,arms in [('nominal',980,profile['nominal_arms']),('ablation',140,profile['ablation_arms']),
                            ('stress',84*profile['stress_profiles'],4),('long',84,4),('scale7',84,4),('scale19',42,3)]:
        require((stages[stage]['jobs'],stages[stage]['arms_or_replays'])==(jobs,arms),stage)
    forecasts=[cpu.budget(w,profile['planning_n']) for w in profile['planning_workers']]
    require(forecasts==read(root/'extension/cpu-budget.json'),'CPU budget')
    for row in forecasts:
        require(row['jobs']==profile['jobs'] and sum(p['jobs'] for p in row['pilots'])==278,'pilot volume')
        require(all(p['cap']<=row['workers'] and p['waves']==math.ceil(p['jobs']/p['cap'])
                    for p in row['pilots']),'pilot capacity')
    require(forecasts[-1]['simulation_hours']==round(result['pooled_hours'],2),'24-worker agreement')
    require(not missing,'Restore archived checkpoint using python results/restore.py --groups readiness')
    print('Verified legacy hashes, v5 design and CPU implementation. Next:',current['next'])
if __name__=='__main__':check()
