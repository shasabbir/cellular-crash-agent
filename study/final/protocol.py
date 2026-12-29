"""Immutable final v4 study inputs. These commands never start the simulator."""
from policies import CORE,run,generate,fingerprint
from sizing import load,sizing,Path
from campaign import select_seeds
from scenario import load_config,FAMILIES
from collections import Counter
import platform,sys,shutil,subprocess
from datetime import datetime,timezone

PRIOR=Path('runs/final-protocol')
ROOT=Path('runs/final-protocol-v4')
PRE=Path('runs/pre-main-readiness')
LATE=Path('runs/late-cascade')
DEV=Path('runs/independent-matched')
MODEL=LATE/'model.json'
BASE=PRE/'joint_action_slack-calibrated-development-model.json'
BIN=Path((LATE/'binary.txt').read_text().strip())
BUILD=BIN.with_suffix('.build.txt')
LOCK=ROOT/'lock.json'
MATRIX=ROOT/'manifest.json'
DOC=Path('paper/research/final-protocol-v4.md')
RESULTS=Path('runs/final-campaign')
digest=run.digest
write=run.write_json
STAGES=('nominal','companion','diagnostics','robustness','ablation','alternate','scale')

def require(ok,msg):
    if not ok:raise ValueError(str(msg))

def now():
    return datetime.now(timezone.utc).isoformat()

def hashes(paths):
    return {str(p):digest(p) for p in sorted(paths)}

def sources():
    return hashes(p for p in Path('study').rglob('*') if p.is_file() and
                  p.suffix in ('.py','.cc','.sh','.txt','.patch','.json') and '__pycache__' not in p.parts)

def libraries():
    d=BIN.parents[2]/'build/lib'
    require(str(d) in subprocess.check_output(['readelf','-d',str(BIN)],text=True),'unexpected library directory')
    h=hashes(d.glob('libns3*.so'))
    require(len(h)>5 and any(p.endswith('-nr.so') and s in BUILD.read_text() for p,s in h.items()),'NR library')
    return h

def make_jobs(n):
    c=load_config(PRE/'selected-policy-config.json')
    prior=load(PRIOR/'lock.json')
    seal=prior.pop('seal')
    path=PRIOR/'manifest.json'
    require(fingerprint(prior)==seal=='06889405a6e2a6d3ecacc05a36478eb01990e15cb338468ca6a3ba21f9d41ab8'
            and digest(path)==prior['inputs'][str(path)],'v3 lineage')
    jobs=load(path)['jobs']
    require(n==50 and prior['per_family']==30,'unexpected allocation')
    # A separate cursor keeps every previous assignment, including sensitivity stages.
    for cfg,ep in select_seeds(c,FAMILIES,{'test':n-prior['per_family']},[510000]):
        j=dict(id=f"{cfg['family']}-{cfg['seed']}",stage='nominal',mode='evaluate',
               split='test',config=cfg,episode_id=ep['episode_id'],arms=list(CORE),policy='corrected')
        jobs.append(j)
        jobs.append(dict(j,stage='companion',arms=['B0','B1','B3','B4','R','A'],policy='secondary'))
    return jobs

def prepare():
    require(not MATRIX.exists() and not LOCK.exists(),'matrix already exists')
    s=sizing()
    jobs=make_jobs(s['per_family'])
    seen=set(load(DEV/'protocol.json')['prior_groups'])
    seen.update(j['group'] for j in load(DEV/'protocol.json')['jobs'])
    groups=set()
    for j in jobs:
        ep=generate(j['config'])
        require(ep['episode_id']==j['episode_id'] and ep['split']=='test' and ep['seed_group'] not in seen,j['id'])
        if j['stage'] in ('nominal','diagnostics','scale'):
            require(ep['seed_group'] not in groups,j['id'])
            groups.add(ep['seed_group'])
    old=load(Path('.work/frozen-main/manifest.json'))
    prior={j['episode_id'] for j in old['jobs'] if j['stage']=='nominal'}
    current={j['episode_id'] for j in jobs if j['stage']=='nominal'}
    require(prior.issubset(current),'original nominal sample must be retained')
    write(ROOT/'sizing.json',s)
    write(MATRIX,dict(schema=4,sha256=fingerprint(jobs),jobs=jobs))
    print(Counter(j['stage'] for j in jobs),'original nominal episodes retained',len(prior))

def evidence():
    return [PRIOR/'lock.json',PRIOR/'manifest.json',MODEL,BASE,BIN,BUILD,LATE/'binary.txt',LATE/'build.txt',LATE/'analysis.json',
            LATE/'rescue/report.json',LATE/'calibration.json',LATE/'rescue/lock.json',
            DEV/'audit.json',DEV/'protocol.json',DEV/'readiness.json',DEV/'checkpoint.json',
            PRE/'selected-policy-config.json',PRE/'frozen-main-protocol.json',ROOT/'sizing.json',
            ROOT/'offline.json',ROOT/'tests.json',MATRIX,DOC]

def verify_training():
    b=load(MODEL)
    cal=load(LATE/'calibration.json')
    require(cal['model']==digest(MODEL) and cal['base']==digest(BASE) and cal['admitted'],'model provenance')
    require(b['overload']['calibrated'] and b['overload']['mode']=='rotating','rotation')
    require(all(b['calibration'][k]['usable'] for k in ('twin_forecast','twin_telemetry')),'base fit')
    for name,h in b['input_labels'].items():require(digest(Path(name))==h,name)
    for name,h in cal['labels'].items():require(digest(LATE/name/'label.json')==h,name)
    for name,h in load(DEV/'readiness.json')['evidence'].items():require(digest(Path(name))==h,name)
    require(load(DEV/'audit.json')['complete'] and load(LATE/'rescue/report.json')['complete'],'incomplete')
    require(load(DEV/'protocol.json')['source']==run.SOURCE_SHA256,'base source drift')
    require(digest(BIN)==load(LATE/'rescue/lock.json')['binary'] and digest(BIN) in BUILD.read_text()
            and digest(Path('study/disaster-study.cc')) in BUILD.read_text(),'adapter mismatch')
    require(digest(BUILD)==digest(LATE/'build.txt'),'build mismatch')

def freeze():
    require(not LOCK.exists(),'lock exists')
    verify_training()
    s=sizing()
    require(s==load(ROOT/'sizing.json'),'sizing changed')
    jobs=load(MATRIX)['jobs']
    require(fingerprint(jobs)==fingerprint(make_jobs(s['per_family']))==load(MATRIX)['sha256'],'matrix drift')
    require(load(ROOT/'offline.json')['counts']['epochs']==7680 and load(ROOT/'tests.json')['passed']
            and load(ROOT/'tests.json')['source']==sources(),'offline checks')
    old=load(PRE/'frozen-main-protocol.json')
    record=dict(schema=4,created=now(),source=sources(),inputs=hashes(evidence()),libraries=libraries(),
            python=platform.python_version(),executable=str(BIN),matrix=fingerprint(jobs),stages=dict(Counter(j['stage'] for j in jobs)),
            nominal_arms=list(CORE),per_family=s['per_family'],primary=['P','B2'],fixed_sequence=[['P','B2'],['P','B2M']],
            analysis=dict(draws=10000,seed=18753,margin_pp=5,alpha=.05,families=[f for f in FAMILIES if f!='clean']),
            primary_llm=old['primary'],alternate=old['alternate'],held_out_launched_at_freeze=0)
    cfg=jobs[0]['config']
    require(cfg['llm_model']==old['primary']['alias'] and cfg['llm_model_sha256']==old['primary']['sha256'],'LLM mismatch')
    snapshot=ROOT/'snapshot'
    snapshot.mkdir(exist_ok=True)
    for name,h in {**record['source'],**record['inputs']}.items():
        f=Path(name)
        dest=snapshot/(f.name if f.is_absolute() else f)
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(f,dest)
        require(digest(dest)==h,dest)
    write(LOCK,dict(record,seal=fingerprint(record)))
    verify()

def verify(deep=True):
    r=load(LOCK)
    seal=r.pop('seal')
    require(fingerprint(r)==seal and r['schema']==4,'invalid seal')
    require(sources()==r['source'] and hashes(evidence())==r['inputs'],'source or inputs changed')
    require(r['python']==platform.python_version() and str(BIN)==r['executable'] and libraries()==r['libraries'],'runtime drift')
    require(fingerprint(load(MATRIX)['jobs'])==r['matrix'],'manifest drift')
    if deep:
        verify_training()
        for name,h in {**r['source'],**r['inputs']}.items():
            f=Path(name)
            require(digest(ROOT/'snapshot'/(f.name if f.is_absolute() else f))==h,name)
        print('Verified',seal,r['stages'])
    return dict(r,seal=seal)

if __name__=='__main__':
    {'prepare':prepare,'freeze':freeze,'verify':verify}[sys.argv[1]]()
