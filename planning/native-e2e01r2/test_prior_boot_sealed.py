"""All predecessor PID checks replayed as reused. No actor/authority claim."""
import hashlib,json,os,tempfile
from contextlib import ExitStack
from unittest.mock import patch
from sealed_selection import AREA,REPO,BASE_PATH,selection
with selection()as(base,s),ExitStack()as stack:
 from polygon_capsule import prior_boot_source
 from aeris_runtime.failed_owner import fence_contract,handoff_owner
 from aeris_runtime.fence_component import SupervisorFence
 from aeris_runtime.admission_supervisor import read_predecessor
 from aeris_runtime.handoff_registry import REGISTRY_CHARGE
 from aeris_runtime.inventory import release_root_contract
 rows=fence_contract()['locks'];f=SupervisorFence.acquire(*(r['path']for r in rows),expected=rows);stack.callback(f.close)
 with patch.object(os,'kill',return_value=None):
  raw,head,pids=read_predecessor(BASE_PATH,base)
  owner,lineage=handoff_owner(raw,head,REGISTRY_CHARGE)
  retained=release_root_contract(deep=True)
 assert len(owner['inFlight'])==35 and lineage['refundBytes']==0
 from aeris_runtime.launch_namespace import retained_campaigns
 with patch.object(os,'kill',side_effect=PermissionError('reused protected-system PID')):history=retained_campaigns()
 ledger=REPO/'evidence/betarc01/m6201/metadata-budget/metadata-ledger.json';pin=hashlib.sha256(ledger.read_bytes()).hexdigest()
 assert prior_boot_source(100,ledger,pin)
 try:prior_boot_source(100,ledger,'0'*64)
 except ValueError:pass
 else:raise AssertionError('wrong origin SHA accepted')
 with tempfile.TemporaryDirectory(prefix='.boot-',dir=AREA)as tmp:
  path=__import__('pathlib').Path(tmp)/'new-origin';path.write_bytes(b'current boot')
  assert not prior_boot_source(os.getpid(),path,hashlib.sha256(path.read_bytes()).hexdigest())
  alias=path.with_name('alias');alias.symlink_to(ledger)
  try:prior_boot_source(100,alias,pin)
  except(ValueError,OSError):pass
  else:raise AssertionError('alias accepted')
 result={'status':'PASS_PRIOR_BOOT_ALL_PREDECESSOR_BRANCHES','oldKernelPIDPresence':'MOCKED_PRESENT_OR_EPERM','sixLocks':'REAL_EXCLUSIVE','predecessorPIDs':pids,'retainedCampaigns':len(history),'failedLeases':35,'refundBytes':0,'oldOriginSHAAndCurrentOriginAndSymlinkChecks':True,'executionAuthority':False,'AndroidStarted':False}
 (AREA/'sealed-prior-boot-mock.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
