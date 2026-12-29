"""Three policies with the same physical prefix until their commands diverge."""
from development import read, write_json, digest, Checkpoint, simulation, generate
from models import Models
from controller import Controller
from run import shared_policy_trace

def compare(j,p,binary,base,model):
    c=j['config']
    ep=generate(c)
    assert ep['split']=='validation'
    lock=read(model.parent/'calibration.json')
    assert digest(model)==lock['model'] and digest(base)==lock['base']
    models={'original':Models(base,c),'revised':Models(model,c),'B2':Models(base,c)}
    assert ep['seed_group'] not in models['revised'].bundle['overload']['groups']
    arms={'original':'P','revised':'P','B2':'B2'}
    shadows={k:Controller(arms[k],c,ep,models[k]) for k in ('revised','B2')}
    pending={}
    history={k:[] for k in shadows}
    with Checkpoint(binary,c,ep,p) as cp:
        def ack(name,prev):
            if name not in pending:return
            t,v,a,r=pending.pop(name)
            exe=prev[-1]['execution']
            shadows[name].acknowledge(t,v,a,exe['status'],exe['before'],exe['after'])
            history[name].append(dict(r,execution=exe))
        def fork(proc,frames,prev,verb,action):
            for name in list(shadows):
                ack(name,prev)
                v,a,r=shadows[name].tick(frames[-1])
                if (v,a)==(verb,action):
                    pending[name]=(len(frames),v,a,r)
                    continue
                simulation(binary,c,ep,arms[name],p/name,model=models[name],checkpoint=cp,
                           source_process=proc,prefix_frames=frames,prefix_decisions=history[name])
                del shadows[name]
        _,dec=simulation(binary,c,ep,'P',p/'original',model=models['original'],checkpoint=cp,before_command=fork)
        for name in shadows:
            ack(name,dec)
            assert len(history[name])==len(dec)
            shared_policy_trace(p/'original',p/name,arms[name],history[name],len(dec))
        for name in arms:
            path=p/name/'manifest.json'
            meta=read(path)
            if name not in shadows:assert meta['model_sha256']==models[name].identity
            meta.update(policy=name,model_sha256=models[name].identity)
            write_json(path,meta)
