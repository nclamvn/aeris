"""Scoped source overlay, no mutation of any selected/retained candidate."""
from pathlib import Path
A=Path(__file__).resolve().parent
m=(A/'metadata_budget.py.before.txt').read_text();o=(A/'once_store.py.before.txt').read_text()
old="   if kind=='store-capture':self._failure_producers[id(producer)].update(sourceNonce=producer.source_nonce,observedOriginals=[])"
new="   if kind=='store-capture':self._failure_producers[id(producer)].update(sourceNonce=producer.source_nonce,observedOriginals=[],captureSource=producer)"
assert m.count(old)==1;m=m.replace(old,new)
old="""      if state['phase']!='FAILURE_DRAIN':
       left=state['inFlight'].pop(token,{});state['leaseActors'].pop(token,None)
       for owner,n in left.items():state['remaining'][owner]+=n
       self._save(state)
   except BaseException as release:"""
new="""      if state['phase']!='FAILURE_DRAIN':
       retired=[]
       if primary is None:
        from .once_store import CapturedOperation
        for key,cap in self._failure_producers.items():
         if cap['lease']!=token or cap['kind']!='store-capture':continue
         source=cap['producer']()
         if type(source)is not CapturedOperation or cap.get('captureSource')is not source or key!=id(source)or source.budget is not self or source.lease!=token or source.parent!=os.getpid()or source.thread_id!=threading.get_ident()or cap['source']!=state['sourceIdentity']or cap['sourceNonce']!=source.source_nonce or source.active or not source.completed or source.pending is not None or source.failure_reserved_io is not None or cap['uncertain']or any(v is not None for v in cap['observedOriginals'])or source.dto_counter_reserved!=source.dto_counter_consumed:raise ValueError('CAPTURE_TERMINAL_RELEASE_NOT_PROVEN')
         retired.append((key,cap))
       left=state['inFlight'].pop(token,{});state['leaseActors'].pop(token,None)
       for owner,n in left.items():state['remaining'][owner]+=n
       self._save(state)
       # Only a successful capture plus the original durable lease release
       # revokes this RAM capability. Failed/uncertain entries stay enrolled.
       for key,cap in retired:
        if self._failure_producers.get(key)is not cap:raise ValueError('CAPTURE_RETIRE_IDENTITY_DRIFT')
        del self._failure_producers[key]
   except BaseException as release:"""
assert m.count(old)==1;m=m.replace(old,new)
o=o.replace('self.active=True;self.counter=0','self.active=True;self.completed=False;self.counter=0')
old="""   yield operation
  finally:operation.active=False;self.capture_local.operation=previous"""
new="""   yield operation
   operation.completed=True
  finally:operation.active=False;self.capture_local.operation=previous"""
assert o.count(old)==1;o=o.replace(old,new)
for name,raw in [('metadata_budget.py',m),('once_store.py',o)]:
 compile(raw,name,'exec',dont_inherit=True);(A/'source'/name).write_text(raw)
print('isolated source overlay compiled')
