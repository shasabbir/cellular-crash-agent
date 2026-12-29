"""Read saved evidence only. Run from the project root with Python 3.10+ and Poppler."""
from pathlib import Path
import csv, hashlib, json, re, subprocess
from statistics import mean, NormalDist, variance
from collections import Counter, defaultdict

paper=Path('paper')
review=paper/'research'
def read(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))
def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def check(ok,what):
    if not ok:raise ValueError(what)
lock=read('runs/final-protocol-v4/lock.json')
for filename,h in lock['inputs'].items():
    if not filename.startswith('/'):check(digest(filename)==h,filename)
model=read('runs/late-cascade/model.json')
late=read('runs/late-cascade/calibration.json')
groups=[set(model[k]) for k in ('folds','calibration_groups')]+[set(model['overload'][k]) for k in ('fit_groups','calibration_groups')]
check([len(s) for s in groups]==[240,30,12,19],'group counts')
base=read('runs/pre-main-readiness/joint_action_slack-calibrated-development-model.json')
groups.append(set(base['validation_selection_groups']))
groups.append({j['group'] for j in read('runs/independent-matched/protocol.json')['jobs']})
check(len(groups[-2])==30 and len(groups[-1])==32 and len(set.union(*groups))==sum(map(len,groups)),'overlap')
check(late['unsafe']==0 and late['n']==19 and all(not s['unsafe'] for s in late['scores']),'calibration')
data=read('runs/independent-matched/audit.json')
check(data['complete'] and len(data['rows'])==32,'incomplete validation')
d=defaultdict(list)
for row in data['rows']:
    if row['family']=='clean':continue
    d[row['family']].append(row['corrected']['deficit']-row['matched']['deficit'])
effect=mean(mean(v) for v in d.values())
omit={f:mean(mean(v) for k,v in d.items() if k!=f) for f in d}
check(abs(effect-data['equal_family']['delta'])<1e-9 and omit['backhaul']>0,'family sensitivity')
size=read('runs/final-protocol-v4/sizing.json')
check(lock['schema']==4 and lock['per_family']==size['per_family']==50 and size['delta_s']==.5,'allocation')
check(lock['stages']['nominal']==lock['stages']['companion']==350,'pair count')
power={}
for key,item in size['contrasts'].items():
    variances=[v[0] for v in item['variances'].values()]
    if key=='B2M':
        for k,v in d.items():check(abs(variance(v)-item['variances'][k][0])<1e-9,k)
    se=((sum(variances)+2*max(variances))/(6**2*size['per_family']))**.5
    power[key]={str(delta):NormalDist().cdf(delta/se-NormalDist().inv_cdf(.95)) for delta in (1,.5,.25)}
ledger={row['key']:row for row in csv.DictReader((review/'reference-ledger.csv').open(encoding='utf-8-sig'))}
bib=(paper/'references.bib').read_text(encoding='utf-8')
keys=set(re.findall(r'@\w+\{([^,]+),',bib))
doi={s.lower() for s in re.findall(r'\bdoi\s*=\s*\{([^}]+)',bib,re.I)}
def cited(files):
    return {k.strip() for f in files for c in re.findall(r'\\cite\{([^}]+)',f.read_text(encoding='utf-8')) for k in c.split(',')}
table=paper/'tables/comparison.tex'
related=cited([paper/'sections/related-work.tex',table])
all_cites=cited(list((paper/'sections').glob('*.tex'))+[table])
links=subprocess.check_output(['pdfinfo','-url',str(paper/'manuscript.pdf')],encoding='utf-8')
targets={s.lower() for s in re.findall(r'https://doi.org/(\S+)',links)}
check(keys==all_cites==set(ledger) and len(keys)==len(doi) and doi==targets=={v['doi'].lower() for v in ledger.values()},'bibliography')
venue=re.search(r'@inproceedings\{oransim,.*?booktitle\s*=\s*\{([^}]+)',bib,re.S)[1].replace(r'\&','&')
check(venue==ledger['oransim']['registry_venue'],'oransim')
report=dict(seal=lock['seal'],group_counts=list(map(len,groups)),critical_difference=effect,omit=omit,
            illustrative_exact_limit=1-.05**(1/19),approximate_marginal_deficit_power=power,unique_dois=len(doi),
            cited_in_review=len(related),related_types=Counter(ledger[k]['type'] for k in related),table_keys=len(cited([table])),
            oransim_normalized_venue_matches=True,manuscript_pdf=digest(paper/'manuscript.pdf'))
print(json.dumps(report,indent=2))
