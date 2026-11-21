"""Finite draft proof checks against original files; no candidate/actor/writer writes."""
import copy,json,sys,tempfile
from pathlib import Path
from unittest.mock import patch
A=Path(__file__).resolve().parent;R=A.parents[1];sys.path.insert(0,str(R/'planning/native-e2e02'))
from selected import selection
with selection()as(_,source):
 from aeris_runtime import failed_owner as f
 from aeris_runtime.inventory import declared_prelude_roots,RETAINED_ROLE_SLOTS
 from aeris_runtime.history_storage import history_roots
 from aeris_runtime.handoff_registry import REGISTRY_CHARGE
 chain=f.failure_chain();first=chain[0]['proof'];prior=(R/first['previousLedgerPath']).read_bytes();head=first['previousEscrowSHA256'];pids=[];checks=[]
 def denied(fn,label):
  try:fn()
  except(ValueError,KeyError,RuntimeError)as e:checks.append({'case':label,'rejected':str(e)})
  else:raise AssertionError('accepted '+label)
 for row in chain:
  p=row['proof']
  for field,value in [('refundBytes',1),('ActivityOpened',True),('normalAcceptance',True),('failedLedgerSHA256','0'*64),('sourceIdentity','0'*64),('primaryFailure','FAKE_SUCCESS')]:
   bad=copy.deepcopy(p);bad[field]=value;denied(lambda:f._verify_fresh_failure(bad,row['plan'],prior,head,pids),p['slot']+':'+field)
  prior,head,pids=f._verify_fresh_failure(p,row['plan'],prior,head,pids)
 owner,lineage=f.handoff_owner(prior,head,REGISTRY_CHARGE)
 assert len(owner['inFlight'])==45 and lineage['quarantineBytes']==6563842 and lineage['refundBytes']==0
 bad=copy.deepcopy(chain);bad[-1]['proof']['quarantineCount']=44
 with patch.object(f,'failure_chain',return_value=bad):denied(lambda:f.handoff_owner(prior,head,REGISTRY_CHARGE),'lease_dropped')
 root=R/'evidence/betarc01';history=history_roots(root);paths,ns,names=declared_prelude_roots(root,history)
 for slot in('m6801','m7001'):assert root/slot in paths and root/slot not in history and slot not in RETAINED_ROLE_SLOTS
 assert ns['actualBytesRemainCurrentMetadata']is True
 with tempfile.TemporaryDirectory(prefix='.namespace-',dir=A)as tmp:
  t=Path(tmp);(t/'m6801').mkdir();(t/'m7001').mkdir();assert len(declared_prelude_roots(t,())[0])==2
  (t/'unapproved-future').mkdir();denied(lambda:declared_prelude_roots(t,()),'unknown_future_root');(t/'unapproved-future').rmdir()
  (t/'qa').symlink_to(t/'m7001');denied(lambda:declared_prelude_roots(t,()),'symlink_namespace')
 result={'status':'PASS_DRAFT_CHAIN_AND_ACTUAL_NAMESPACE_NO_AUTHORITY','cases':checks,'realOriginalProofs':['m6801','m7001'],'quarantineCount':45,'quarantineBytes':6563842,'refundBytes':0,'failedSlotsDiscountedAsHistory':False,'realNamespaceRoots':len(paths),'actorsStarted':False,'writerAcquired':False,'sealedCandidate':'NOT_YET','scratchRemoved':not t.exists()}
 (A/'draft-chain-result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
