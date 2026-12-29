"""Package raw evidence in independently checksummed, Git-sized streams. Python 3.12."""
import io,json,hashlib,tarfile,lzma,re,os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
dest=Path('evidence')
work=Path('.work/backup-build')
def classify(p):
    x=p.parts
    if x[0]=='.work':return 'engineering'
    if x[1]=='final-campaign':
        if x[2] in ('ablation','scale','companion','robustness'):return 'retired-planners'
        return 'nominal' if x[2]=='nominal' else 'diagnostics-and-ops'
    if x[1]=='planner-v4r':
        return 'planner-'+x[2] if x[2] in ('companion','scale','ablation','robustness','alternate') else 'planner-ops'
    if x[1].startswith('feasibility') or 'pilot' in x[1]:return 'feasibility'
    if x[1]=='campaign-v2':return 'base-development'
    if x[1].startswith('final-protocol'):return 'protocols'
    if x[1]=='pre-main-readiness':return 'readiness'
    return 'development'
def candidates():
    yield from Path('runs').rglob('*')
    for p in Path('.work').iterdir():
        if p.is_file() and p.suffix in ('.sh','.cc','.cpp','.py','.ps1','.patch','.json','.jsonl','.yaml','.csv'):yield p
        if p.is_dir() and (p.name.startswith(('campaign-v2','policy-validation','audit','pilot-input')) or p.name in ('frozen-main','study-input','twin-primary-validation','srs-candidate-project','half-duplex-candidate-project','llm-reference-audit','episode-87022')):
            yield from p.rglob('*')
def package(item):
    name,files=item
    temp=work/(name+'.tar.xz')
    check=hashlib.sha256()
    lengths=0
    hits=[]
    with lzma.open(temp,'wb',preset=3) as stream,tarfile.open(fileobj=stream,mode='w|',bufsize=1024*1024) as tar:
        for p in sorted(files,key=lambda f:f.as_posix()):
            data=p.read_bytes()
            if any(s in data for s in (b'ghp_',b'github_pat_',b'BEGIN PRIVATE KEY',b'BEGIN RSA PRIVATE KEY',b'Authorization: Bearer ',b'AKIA',b'sk-proj-',b'xoxb-')):hits.append(p.as_posix())
            t=tarfile.TarInfo(p.as_posix());t.size=len(data)
            if p.suffix=='.sh' or data[:4]==b'\x7fELF':t.mode=0o755
            tar.addfile(t,io.BytesIO(data))
            lengths+=len(data)
            check.update(t.name.encode()+b'\x00'+hashlib.sha256(data).digest())
    parts=[]
    with temp.open('rb') as f:
        while data:=f.read(38*1024**2):
            part=name+'.tar.xz.%03d'%(1+len(parts))
            (dest/part).write_bytes(data)
            parts.append(dict(file=part,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
    print(name,len(files),lengths,temp.stat().st_size,'review',hits[:10],flush=True)
    return name,dict(files=len(files),raw_bytes=lengths,content_sha256=check.hexdigest(),parts=parts,review=hits)
if __name__=='__main__':
    dest.mkdir(exist_ok=True);work.mkdir(exist_ok=True,parents=True)
    groups=defaultdict(list)
    for p in candidates():
        if p.is_symlink():raise ValueError(p)
        if not p.is_file() or '__pycache__' in p.parts or p.suffix in ('.pyc','.pyo'):continue
        if p.suffix.lower() in ('.key','.pem','.env','.gguf','.exe','.dll'):raise ValueError(p)
        groups[classify(p)].append(p)
    with ThreadPoolExecutor(5) as pool:info=dict(pool.map(package,sorted(groups.items(),key=lambda x:-len(x[1]))))
    (dest/'index.json').write_text(json.dumps(info,indent=2,sort_keys=True)+'\n')
