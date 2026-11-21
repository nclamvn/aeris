"""Build the prepared-admission source delta without publishing a candidate."""
from pathlib import Path

AREA = Path(__file__).resolve().parent


def exact(raw, before, after):
    old = before.encode()
    if raw.count(old) != 1:
        raise ValueError('INTEGRATED_EXACT_PREIMAGE:' + before[:80])
    return raw.replace(old, after.encode(), 1)


def apply(sources):
    sources = dict(sources)
    key = 'aeris_runtime/metadata_budget.py'
    raw = sources[key]
    raw = exact(raw, 'self.used=False;self.cold=None;self.epoch=None',
                'self.used=False;self.cold=None;self.epoch=None;self.prepared=None')
    before = "   current=self._scan_inventory(self.inventory,started,publication)if type(self.inventory)is Inventory else self.inventory();n=current['metadataBytes'];plan=observer_envelope();future=plan['totalFutureBytes'];reason=None"
    raw = exact(raw, before, """   cap=self._baseline_claim
   if not self.mock and cap is not None and cap.prepared is not None:
    from .prepared_admission import consume
    current=consume(self,cap.prepared,deadline_ns=started+2_000_000_000)
   else:current=self._scan_inventory(self.inventory,started,publication)if type(self.inventory)is Inventory else self.inventory()
   n=current['metadataBytes'];plan=observer_envelope();future=plan['totalFutureBytes'];reason=None""")
    before = """   cap=self._baseline_claim;before=self._baseline_source_epoch();cold=read_cut(self.inventory,role_for_slot(self.evidence.name)[0]);after=self._baseline_source_epoch()
   if before!=after or cold['sourceOnly']or cold.source_only is not cold['sourceOnly']or cold['sourceIdentity']!=cap.source:raise ValueError('BASELINE_SOURCE_CHANGED_AROUND_COLD_PROOF')
   cap.cold=cold;cap.epoch=after"""
    raw = exact(raw, before, """   # Create the original zero-allocation lock before observing the namespace.
   # This remains a bounded cold operation with no actor or ledger authority.
   with self._locked(time.monotonic_ns()+2_000_000_000):
    if self.state_path.exists():raise ValueError('METADATA_ONE_ENTRY_NO_RESET')
   from .prepared_admission import prepare
   cap=self._baseline_claim
   cap.prepared=prepare(self,lambda:read_cut(self.inventory,role_for_slot(self.evidence.name)[0]),
                        self._baseline_source_epoch,cold_deadline_ns=time.monotonic_ns()+30_000_000_000)
   cap.cold=cap.prepared.cold;cap.epoch=cap.prepared.source_epoch""")
    sources[key] = raw
    sources['aeris_runtime/prepared_admission.py'] = (AREA / 'prepared_admission.py').read_bytes()
    for name, data in sources.items():
        if name.endswith('.py'):
            compile(data, name, 'exec', dont_inherit=True)
    return sources
