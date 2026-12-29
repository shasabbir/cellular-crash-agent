"""Verify the preserved v4 evidence, v5 plan and scheduling calculations offline."""
import hashlib
import json
import math
from pathlib import Path
import estimate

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
    state=read(cp/'current.json')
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
        path=root/name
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
    require(not missing,'Restore archived checkpoint using python results/restore.py --groups readiness')
    print('Verified v4 hashes, v5 planning checkpoint, sizing and scheduling. Next:',state['next'])
if __name__=='__main__':check()
