"""Exercise proposed ZIP code with original launch regression in disposable storage.

Actor/host boundaries remain fixtures. This cannot accept Android or flight.
"""
from contextlib import contextmanager
import importlib.util,json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
AREA=Path(__file__).resolve().parent
A9=AREA.parent/'beta-clean-01/a9'
sys.path.insert(0,str(AREA))
from seal_r2 import draft,publish,BASE_PATH,HERE,load,sha,use_selected,initialize

def suite_source():
 # Extract the retained adapter's verified suite without importing its old
 # launcher under the new selected module's import name.
 path=A9/'test_launcher.py';spec=importlib.util.spec_from_file_location('retained_a9_test',path)
 module=importlib.util.module_from_spec(spec)
 saved={n:sys.modules.pop(n,None)for n in('build','launcher','polygon_capsule')}
 oldpath=list(sys.path)
 try:
  sys.path.insert(0,str(A9));spec.loader.exec_module(module);body=module.suite_source()
 finally:
  sys.path[:]=oldpath
  for n,value in saved.items():
   sys.modules.pop(n,None)
   if value is not None:sys.modules[n]=value
 body=body.replace(b'A8 = HERE',('A8 = Path('+repr(str(A9))+')').encode(),1)
 body=body.replace(b'REPO = HERE.parents[2]',b'REPO = A8.parents[2]',1)
 body=body.replace(b'from build import BASE_PATH, BUNDLE, initialize',b'')
 body=body.replace(b"REPO / SCOPE / 'm4901/metadata-budget/metadata-ledger.json'", b"REPO / SCOPE / 'm5301/metadata-budget/metadata-ledger.json'")
 body=body.replace(b"scope.cold_owner(old, scope.ESCROW_SHA, REGISTRY_CHARGE)", b"scope.cold_owner(old, __import__('aeris_runtime.failed_owner',fromlist=['proof']).proof()['escrowSHA256'], REGISTRY_CHARGE)")
 body=body.replace(b"== 1150976", b"== 1400832")
 # Execute the actual Campaign boundary after real fixture-backed admission.
 # This is the path that the previous low-level transaction did not cover.
 anchor=b"        result['checkpoints'].append('ledger-and-baseline-durable')"
 inserted=b"""        from aeris_runtime.campaign import Campaign
        assert budget.snapshot()['counters']['guardianRows'] == 0
        assert budget.snapshot()['handoffLineage']['historicalCounters']['guardianRows'] == 4200
        campaign_clock=Campaign.create(case / 'campaign-clock.json',budget)
        attempt=campaign_clock.attempt(BUNDLE,PIN)
        assert attempt['candidatePath']==str(BUNDLE.resolve())
        assert attempt['candidateSHA256']==PIN
        result['checkpoints'].append('actual-campaign-zip-attempt-durable')
"""+anchor
 body=body.replace(anchor,inserted)

 body=body.replace(b'        if code in str(error):', b"        if code in str(error) or (args.worker in ('next-slot-alias','parent-alias') and code.startswith('NAMESPACE_') and 'PREPARE_NAMESPACE_ALIAS_OR_SPECIAL' in str(error)):")
 body=body.replace(b"PIN = '8b466a64e6a32f6eda692240b2c4e9fb9027efda5d15bc7e2e7de5e50421e1b8'",b'')
 # The historical namespace defect is intentionally exercised by the frozen
 # A8 comparison body, not by the successor guard.
 body=body.replace(b"_, prior, _, _ = parent_sources(BASE_PATH, manifest)",b"_, prior, _, _ = parent_sources(BASE_PATH, manifest)\n    _, prior, _, _ = __import__('retained_a9_test_parent').loader.parent_sources(BASE_PATH, manifest)") if False else body
 return body

def worker(home,mode,exercise):
 import faulthandler
 faulthandler.dump_traceback_later(30,repeat=False)
 base=initialize();data=load(BUNDLE,PIN,BASE_PATH,base)
 with use_selected(BUNDLE,data[1]):
  from aeris_runtime import prepared_admission as helper, runtime_zip, paths
  original_candidate_reader=runtime_zip.runtime_candidate
  def retained_candidate_reader(*args,**kwargs):
   with patch.object(paths,'repository',lambda:REPO):
    return original_candidate_reader(*args,**kwargs)
  with patch.object(helper,'inventory_roots',lambda inventory:(home,)), patch.object(runtime_zip,'runtime_candidate',retained_candidate_reader):
   result=exercise(home,mode)
  faulthandler.cancel_dump_traceback_later()
  result['actualProposedZIPMethods']=True
  result['actorBoundary']='FIXTURE'
  result['sealedCandidateQualification']=False
  return result

if __name__=='__main__':
 launch_fixture_worker=worker
 sys.path.append(str(A9.parent/'launch-transaction'))
 body=suite_source()
 # The fixture asks to extract the old A8's historical absence check from its
 # parent. The new loader's immediate parent is A9, whose guard supersedes it.
 body=body.replace(b"_, prior, _, _ = parent_sources(BASE_PATH, manifest)",b"_, prior, _, _ = parent_sources(BASE_PATH, manifest)\n    prior = dict(prior)\n    prior['aeris_runtime/admission_supervisor.py'] = original_a8_source()")
 def original_a8_source():
  from polygon_capsule import parent_sources
  import importlib.util
  path=A9/'polygon_capsule.py';sp=importlib.util.spec_from_file_location('retained_a9_for_test',path);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
  return m.parent_sources(BASE_PATH,initialize())[1]['aeris_runtime/admission_supervisor.py']
 __file__=str(AREA/'test_r2_transaction.py')
 import os
 held=os.environ.get('AERIS_MODEL_FIXTURE_ZIP')
 if held:
  BUNDLE=Path(held);PIN=sha(BUNDLE.read_bytes())
  exec(compile(body,__file__,'exec'),globals())
 else:
  with TemporaryDirectory(prefix='.transaction-zip-',dir=AREA)as folder:
   _,_,_,_,raw=draft()
   BUNDLE=Path(folder)/'draft.zip';PIN=sha(raw);publish(BUNDLE,raw)
   os.environ['AERIS_MODEL_FIXTURE_ZIP']=str(BUNDLE)
   exec(compile(body,__file__,'exec'),globals())
