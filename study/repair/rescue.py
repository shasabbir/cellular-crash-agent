"""Radio rescue following measured ordinary-service failures under rotation."""
import sys
sys.path.insert(0,'study')
from controller import Controller, Action, NOOP, candidates, average, asdict

class RescueController(Controller):
    def tick(self,frame):
        if not self.fair_active or self.pending or self.restore_pending:
            return super().tick(frame)
        c=self.c
        assert not c['telemetry_delay_epochs'] and not c['telemetry_drop_probability']
        self.observations.update(frame)
        t=frame['epoch']
        start,target,prior=self.fair_active
        info=dict(epoch=t,measurement_epoch=t)
        if t<start+4:
            return 'none',NOOP,dict(info,reason='rotation_monitor')
        window=[self.observations.received[i] for i in range(t-3,t+1)]
        failures=[u['id'] for u in frame['users'] if not u['critical'] and all(
            f['users'][u['id']]['connected'] and f['users'][u['id']]['cell']==target
            and f['users'][u['id']]['offered'] and not f['users'][u['id']]['service'] for f in window)]
        info.update(ordinary_misses=failures)
        if average(f['unaffected'] for f in window[-3:])<.10:
            self.fair_active=None
            restore=Action('priority',target,value=prior)
            return 'restore',restore,dict(info,reason='ordinary_service_guard',restore=asdict(restore))
        # Retain the rotation if a weak radio link alone misses service.
        # Boost only within the original menu, budget and observation horizon.
        action=Action('power',target,value=c['power_step_db'])
        if (failures and t<=c['epochs']-2*c['verify_epochs'] and self.actions<c['max_actions']
                and t-self.last_change>=c['cooldown_epochs'] and action in candidates(frame,c,self.episode)):
            self.pending=dict(action=action,epoch=t,status=None,prior=None,critical=frame['critical'],
                              unaffected=frame['unaffected'],reactive=True,deadline=t+c['verify_epochs'],
                              failed_users=failures)
            return 'apply',action,dict(info,reason='ordinary_radio_rescue',action=asdict(action),reactive=True)
        return 'none',NOOP,dict(info,reason='rotation_monitor')

    def _verify(self,epoch,latest,record):
        prior=self.pending
        users=prior.get('failed_users',[])
        v,a,d=super()._verify(epoch,latest,record)
        if not users:return v,a,d
        frames=[self.observations.received[i] for i in range(prior['epoch']+1,epoch+1)]
        recovered=[uid for uid in users if any(f['users'][uid]['service'] for f in frames)]
        d.update(rescue_users=users,recovered_users=recovered)
        if d['verification']=='pass' and (not recovered or d['unaffected']<.10):
            self.recent[-1]['outcome']='breach'
            a=Action('power',prior['action'].target,value=prior['prior'])
            d.update(reason='rescue_rollback',verification='breach',restore=asdict(a))
            return 'restore',a,d
        return v,a,d
