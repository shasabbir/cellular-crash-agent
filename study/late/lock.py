from development import read,out,base,write_json,digest,now,Path,binary,SOURCE_SHA256
import shutil
p=out/'comparison-lock.json'
manifest=read(out/'matrix.json')
cal=read(out/'calibration.json')
assert cal['model']==digest(out/'model.json') and cal['admitted'] and cal['matrix']==digest(out/'matrix.json')
assert manifest['binary']==digest(binary) and manifest['source']==SOURCE_SHA256
ids=[j['group'] for j in manifest['jobs']]
assert len(ids)==len(set(ids))==63
files=list(Path('study/late').glob('*.py'))+[out/f for f in ['matrix.json','calibration.json','model.json','labels-checkpoint.json','build.txt','binary.txt']]
lock=dict(files={str(f):digest(f) for f in files},binary=digest(binary),base=digest(base),source=SOURCE_SHA256,
    scope='32 fresh validation seeds only, original P, revised P and B2',
    metrics='48 epochs post shock, last 24 for late service. Six consecutive misses when connected and offered traffic. Bootstrap within 12 cascade seeds.')
if p.exists():assert read(p)==lock
else:
    shutil.copytree('study',out/'source',ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copy2(binary,out/'fair-cascade')
    write_json(p,lock)
print('Verified development comparison lock',digest(p))
