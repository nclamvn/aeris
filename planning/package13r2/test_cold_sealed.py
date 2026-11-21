"""The actual cold reader with simulated FS observations, no runtime permits."""
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import hashlib,json,os,tempfile
from sealed_selection import AREA,REPO,selection
with selection()as(base,source),ExitStack()as stack:
 from aeris_runtime import metadata_campaign as mc,paths,control_publications as cp,obligation_reader as reader,resource_model as model
 from aeris_runtime.inventory import Inventory
 from aeris_runtime.integrated_release import config,roles
 from aeris_runtime.metadata_budget import OWNERS,CLOSING_OWNERS,CLOSURE
 rows=tuple((r,v['slot'])for r,v in roles().items());context=cp.Context('1'*64,'0'*64,'2'*64,'3'*64,rows,'4'*64,'5'*64,'6'*64,source_only=True)
 original_snapshot=model.snapshot
 with tempfile.TemporaryDirectory(prefix='.cold-reader-',dir=AREA)as tmp,ExitStack()as mocks:
  home=Path(tmp);inv=object.__new__(Inventory);inv.preview=True;inv.cold_control_snapshot=lambda paths:None
  fakefs=SimpleNamespace(identity='7'*64,metadata_bytes=0,original=lambda name:None)
  catalogues=[]
  def collect(home,observations,callback,*,source):return reader.FilesystemCut(source,'7'*64,0,tuple((o.path,None)for o,maximum in observations),b'{}')
  def snapshot(catalogue,fs,owner,observations,*,expected_current=None):
   catalogues.append(catalogue);return original_snapshot(catalogue,0,owner,observations,inventory_cut_id=fs.identity)
  mocks.enter_context(patch.dict(os.environ,{'AERIS_CANDIDATE_SHA256':'0'*64}))
  mocks.enter_context(patch.object(paths,'repository',lambda:home))
  mocks.enter_context(patch.object(mc,'metadata_root',lambda:home/config()['metadataRoot']))
  mocks.enter_context(patch.object(mc,'verify_cold_inventory',lambda inventory:None))
  mocks.enter_context(patch.object(cp,'context_from_source_preview',lambda role,inventory:context))
  mocks.enter_context(patch.object(reader,'collect_cut',collect));mocks.enter_context(patch.object(reader,'snapshot_from_cut',snapshot))
  cold=mc._read_cut(inv,'fresh-install')
  obligations=catalogues[-1].obligations;states=[o for o in obligations if o.kind=='escrow-state'];commits=[o for o in obligations if o.kind=='escrow-commit']
  assert len(states)==len(commits)==13 and cold['sourceOnly']is True and cold['snapshots']==0 and cold['completed']==0
  assert cold['cut'].future==cold['futurePlan']['ledgerVersionBytes']+cold['futurePlan']['controlBytes']
  assert cold['futurePlan']['futureLocalLedgers']==6 and len(cold['catalogue'].roles)==6
  try:mc._read_cut(inv,'corridor')
  except(ValueError,IndexError):outside=True
  else:outside=False
  assert outside
 result={'status':'PASS_SOURCE_MOCK_NO_AUTHORITY','actualFunction':'metadata_campaign._read_cut','filesystemBoundary':'SIMULATED_ORIGINALS_AND_INVENTORY','candidateSHA':'SOURCE_PREVIEW_ZERO_SENTINEL','physicalInventoryValidation':'MOCKED_NOT_ACTOR_ADMISSION','checkpointRows':len(states),'commitRows':len(commits),'controlObligations':24,'catalogueFutureBytes':cold['cut'].future,'lifecycleFutureBytes':cold['futurePlan']['ledgerVersionBytes']+cold['futurePlan']['controlBytes'],'futureAgreement':True,'outsideScopeRefused':outside,'actorsStarted':False}
 (AREA/'sealed-cold-reader-mock.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps(result))
