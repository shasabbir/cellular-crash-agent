from validate import root,read,write_json,digest,now,central,path,Path,check
import shutil
m=check()
audit=read(root/'audit.json')
cp=read(root/'checkpoint.json')
assert audit['complete'] and audit['prefix_checks']==32 and audit['decision_checks']==5120
assert len(cp['completed'])==32 and not cp['errors'] and cp['protocol']==audit['protocol']==digest(path)
assert 'Exit status: 0' in (root/'time.txt').read_text()
snapshot=root/'source'
if not snapshot.exists():shutil.copytree('study',snapshot,ignore=shutil.ignore_patterns('__pycache__'))
for name,h in m['source'].items():assert digest(snapshot/name)==h
evidence=[root/f for f in ['checkpoint.json','time.txt','protocol.json','execution.log','audit.json','previous.json']]
evidence+=[Path('study/matched/validate.py'),Path('study/matched/assess.py'),Path('paper/research/independent-matched.md')]
result=dict(time=now(),held_out=0,phase='matched_development_audited',audit=audit['checks'],estimates=audit['equal_family'],
            evidence={str(f):digest(f) for f in evidence},main_frozen=False)
write_json(root/'readiness.json',result)
d=read(central)
assert not d['authorized']['held_out'] and not d['completed']['held_out_launches']
d.update(phase=result['phase'],updated_utc=result['time'],next='Review the matched development findings. Preserve the independent validation. Resolve primary contrast, scheduler integration and rollback handling before a new freeze. No held-out authorization.',
         blocked_by=['The historical main lock does not implement these two policy variants.',
                     'The current radio correction assumes timely, complete measurements. Live restoration and offline-target failures must be distinguished.',
                     'Incremental cascade benefit from the twin is not established.'])
d['independent_matched']['readiness_sha256']=digest(root/'readiness.json')
d['independent_matched']['readiness']=str(root/'readiness.json')
write_json(central,d)
print('Verified',len(cp['completed']),'development pairs,',d['completed']['held_out_launches'],'held-out launches')
