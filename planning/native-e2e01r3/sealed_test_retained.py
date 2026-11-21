"""Exact failed-generation handoff, no runtime actor or authority."""
import copy,json,os
from contextlib import ExitStack
from unittest.mock import patch
from sealed_selection import AREA,BASE_PATH,selection
with selection()as(base,s),ExitStack()as stack:
 from aeris_runtime import failed_owner as f
 from aeris_runtime.admission_supervisor import read_predecessor
 from aeris_runtime.fence_component import SupervisorFence
 from aeris_runtime.handoff_registry import REGISTRY_CHARGE
 rows=f.fence_contract()['locks'];assert len(rows)==6
 fence=SupervisorFence.acquire(*(r['path']for r in rows),expected=rows);stack.callback(fence.close)
 raw,head,pids=read_predecessor(BASE_PATH,base);owner,lineage=f.handoff_owner(raw,head,REGISTRY_CHARGE)
 assert len(owner['inFlight'])==40 and lineage['refundBytes']==0 and lineage['quarantineBytes']==5752834
 actual=f.proof();checks=['genuine_6_lock_40_lease_cold_handoff_no_refund']
 for key,value in [('failedLedgerSHA256','0'*64),('refundBytes',1),('ActivityOpened',True)]:
  bad=copy.deepcopy(actual);bad[key]=value
  with patch.object(f,'proof',return_value=bad):
   try:read_predecessor(BASE_PATH,base)
   except(ValueError,RuntimeError):pass
   else:raise AssertionError('bad proof accepted '+key)
  checks.append('refused_'+key)
 realkill=os.kill
 def alive(pid,sig):
  if pid in actual['pids']:return None
  return realkill(pid,sig)
 with patch.object(os,'kill',side_effect=alive):
  try:read_predecessor(BASE_PATH,base)
  except ValueError as e:assert 'NATIVE_R2_PRODUCER_PRESENT'in str(e)
  else:raise AssertionError('live current boot producer accepted')
 checks.append('same_boot_producer_presence_refused')
 result={'status':'PASS_COLD_RETAINED_NATIVE_FAILURE_NO_ACTORS','checks':checks,'failedLeases':40,'quarantineBytes':5752834,'refundBytes':0,'locks':6,'liveCurrentBootPIDRefused':True,'SDKQualificationClaimed':False,'APKInstalledClaimed':False,'authorityGranted':False}
 (AREA/'sealed-retained-native-mock.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
