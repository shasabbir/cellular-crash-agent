"""Policy identities and the common rollback interlock for the final campaign."""
import sys
from pathlib import Path
from dataclasses import asdict

sys.path[:0] = ['study', 'study/matched', 'study/late', 'study/repair']
import run
from controller import Controller, NOOP
from rescue import RescueController
from validate import Matched, ForecastOnly
from models import Models
from audit import command, service
from scenario import generate, fingerprint

CORE = ('P', 'B2', 'B2M')


class LiveRestore:
    """Suppress impossible reversals based only on the controller's received state."""
    def tick(self, frame):
        waiting = self.restore_pending
        verb, action, record = super().tick(frame)
        latest = self.observations.latest()
        if latest is None:
            return verb, action, record
        target = action if verb == 'restore' else waiting['action'] if waiting else None
        if target is None or latest['cells'][target.target]['online']:
            return verb, action, record
        if waiting and latest['epoch'] <= waiting['epoch']:
            return verb, action, record
        # A stale echoed value on a dead site cannot confirm restoration.
        if verb == 'restore':
            # Keep the same cooldown as a rejected restore. No retry or extra action.
            self.last_change = frame['epoch']
            status = 'offline_before_request'
        else:
            self.restore_pending = None
            status = 'offline_after_ack'
        record.update(reason='rollback_target_offline', rollback_status=status,
                      restore=asdict(target), target_measurement_epoch=latest['epoch'])
        return 'none', NOOP, record


class Corrected(LiveRestore, RescueController):
    pass


class SchedulerMatched(LiveRestore, Matched):
    pass


class Standard(LiveRestore, Controller):
    pass


def factory(arm, config, episode, model=None, script=None, planner=None):
    if arm in ('P','B2M'):
        if (config['telemetry_delay_epochs'] or config['telemetry_drop_probability']
                or config['action_delay_epochs'] or config['cells'] != 3):
            raise ValueError('Corrected comparison requires the validated nominal telemetry and geometry')
    cls = {'P': Corrected, 'B2M': SchedulerMatched}.get(arm, Standard)
    if arm in ('B2','B2M'):
        model = ForecastOnly(model)
    return cls('B2' if arm == 'B2M' else arm, config, episode, model, script, planner)


def rollback_counts(rows):
    reasons = [r['reason'] for r in rows]
    restores = [r for r in rows if r['execution']['verb']=='restore']
    rejected = sum(r['execution']['status']=='rejected' for r in restores)
    offline = reasons.count('rollback_target_offline')
    unconfirmed = reasons.count('rollback_unconfirmed')
    infeasible = reasons.count('rollback_infeasible_or_unconfirmed')
    ack = sum(r['execution']['status'] in ('confirmed','scheduled') for r in restores)
    confirmed = reasons.count('rollback_confirmed')
    pending = ack - confirmed - unconfirmed - sum(r.get('rollback_status')=='offline_after_ack' for r in rows)
    if pending < 0:
        raise ValueError('More terminal events than acknowledgements')
    return dict(rollback_requests=len(restores), rollback_acknowledgements=ack,
                rollback_confirmations=confirmed, rollback_offline=offline,
                rollback_rejected=rejected, rollback_unconfirmed=unconfirmed,
                rollback_infeasible=infeasible, rollback_pending_at_stop=pending,
                rollback_failures=offline+rejected+unconfirmed+infeasible+pending)


def run_core(config, folder, binary, model, seal):
    episode = generate(config)
    predictor = Models(model, config)
    run.Controller = factory
    shadows = {a:factory(a,config,episode,predictor) for a in CORE[1:]}
    history = {a:[] for a in shadows}
    pending = {}
    folder.mkdir(parents=True,exist_ok=False)
    with run.Checkpoint(binary, config, episode, folder) as cp:
        def acknowledge(name, decisions):
            if name not in pending:
                return
            t,v,a,r = pending.pop(name)
            x = decisions[-1]['execution']
            shadows[name].acknowledge(t,v,a,x['status'],x['before'],x['after'])
            history[name].append(dict(r,execution=x))

        def branch(proc, frames, prev, verb, action):
            for name in list(shadows):
                acknowledge(name, prev)
                v,a,r = shadows[name].tick(frames[-1])
                if (v,a)==(verb,action):
                    pending[name] = (len(frames),v,a,r)
                    continue
                run.simulation(binary,config,episode,name,folder/name,model=predictor,
                    checkpoint=cp, source_process=proc,prefix_frames=frames,
                    prefix_decisions=history[name],protocol_id=seal)
                del shadows[name]

        _, decisions = run.simulation(binary,config,episode,'P',folder/'P',model=predictor,
                        checkpoint=cp,before_command=branch,protocol_id=seal)
        for name in shadows:
            acknowledge(name,decisions)
            if len(history[name])!=config['epochs']:
                raise ValueError('Incomplete shadow')
            run.shared_policy_trace(folder/'P',folder/name,name,history[name],len(decisions))
