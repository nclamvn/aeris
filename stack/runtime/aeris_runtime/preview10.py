"""Pure original-domain admission arithmetic BEFORE slot/ledger construction."""
from pathlib import Path
import hashlib,json,os,shutil,time
from .paths import repository
from .candidate import CAP as ARTIFACT_CAP,artifact_cap_admitted
from .inventory import Inventory,avd_allocations
from .metadata_budget import observer_envelope,encoded,CAP,BLOCK
from .policy import case_budget
from .input_roles10 import inputs

def _artifact_admitted(value):return artifact_cap_admitted(value)

def baseline_publication_bytes(baseline):
 """Use the genuine pre-budget publisher serializer and original128KiB guard."""
 from pilot.betaintegrated01.runtime.ap_stage import canonical
 raw=canonical(baseline)+b'\n'
 if len(raw)>131072:raise ValueError('BOOTSTRAP_AVD_BASELINE128KiB')
 return raw

def preview(candidate,digest,evidence,planning,spec,*,validate_candidate=True,seconds=180,path_only=False):
 from .mission16 import nominal_duration
 seconds=nominal_duration(Path(evidence).name,seconds)
 repo=repository();candidate=Path(candidate).resolve();evidence=Path(evidence).resolve();planning=Path(planning).resolve()
 if candidate.parent!=repo/'evidence/nativejournal17/candidates'or evidence.parent!=repo/'evidence/betarc01'or evidence.name not in __import__('aeris_runtime.mission16',fromlist=['SLOTS']).SLOTS or evidence.exists()or planning!=repo/'planning/betarc01':raise ValueError('IPC10_FIXED_PREVIEW_SCOPE')
 from .pipeline_contract import artifact_cap_contract
 artifact_cap_contract()
 if validate_candidate:
  from .candidate import load
  selected=load(candidate,digest);artifact_cap_contract(selected)
 inputs(verify_hashes=True);config=json.loads(Path(spec).read_bytes());avd=Path(config['AVD'])
 absence=None
 if path_only and not avd.exists():
  from .inventory import observe_fresh_avd_absence
  from .release_plan_h13 import role_for_slot
  absence=observe_fresh_avd_absence(observation_role=role_for_slot(evidence.name)[0])
 rows=avd_allocations(avd) if absence is None else {}
 baseline={'format':'aeris-runtime-avd-baseline','version':1,'path':str(avd.resolve()),'observedHostNs':time.monotonic_ns(),'allocatedBytes':sum(v['allocatedBytes']for v in rows.values()),'fileAllocations':rows,'growthPolicy':'SUM_POSITIVE_PER_PATH_DEVICE_INODE_NO_CONTRACTION_OFFSET'}
 baseline_raw=baseline_publication_bytes(baseline)
 inventory=Inventory(evidence,planning,avd,absence or baseline,artifact_root=candidate.parent,preview=True)
 inv=inventory()
 if path_only:
  return {'status':'DRIVER_ARTIFACT_PATHS_VERIFIED','slot':evidence.name,'candidateSHA256':digest,
          'artifactRoot':str(inventory.artifact_root),'artifactUnionBytes':inv['artifactBytes'],
          'metadataCurrentBytes':inv['metadataBytes'],'profileAbsent':absence is not None,
          'actorsStarted':False,'slotCreated':False}
 forecast=case_budget(shutil.disk_usage(repo).free,seconds);baseline_charge=((len(baseline_raw)+BLOCK-1)//BLOCK)*BLOCK+8192;current=inv['metadataBytes']+baseline_charge;future=observer_envelope()['totalFutureBytes'];cold=None;model_admitted=True;baseline_future=0
 from .integrated_release import enabled
 if enabled():
  from .metadata_campaign import future_preview
  projection=future_preview(evidence.name,inv['metadataBytes'],inventory=inventory)
  cold=projection['coldCut'];current=cold['currentBytes'];baseline_future=0
  future=projection['futureBytes']+baseline_future;model_admitted=projection['admitted']
  inv={k:v for k,v in json.loads(cold['filesystemCut'].inventory_json).items()if k!='metadataOriginals'}
 old=repo/'evidence/betasim-integrated01/r08/avd-baseline.json';oldraw=old.read_bytes();prior=json.loads(oldraw);oldgrowth=sum(max(0,row['allocatedBytes']-prior['fileAllocations'][n]['allocatedBytes'])if n in prior['fileAllocations']and all(row[k]==prior['fileAllocations'][n][k]for k in('device','inode'))else row['allocatedBytes']for n,row in rows.items())
 return {'format':'aeris-ipc10-readonly-admission-preview','version':1,'plannedSeconds':seconds,'slot':str(evidence),'slotCreated':False,'ledgerConstructed':False,'actorsStarted':False,'metadataCurrentBytes':current,'baselineAllocationUpperBound':baseline_charge,'baselinePublicationBytes':len(baseline_raw),'baselineUnpublishedFutureBytes':baseline_future,'baselineFundingAttribution':'CLAIMED_CAMPAIGN_OWNER_BEFORE_PUBLICATION; normal12KiB_supported_profile_PLUS_ONE_original128KiB_failure; no_extra_owner_or_future_pool','metadataCurrentBasis':'SAME_INVENTORY_AUTHORITATIVE_COLD_CUT'if cold is not None else'LEGACY_BASELINE_ALLOWANCE_IN_CURRENT','metadataColdCutSHA256':None if cold is None else cold['filesystemCut'].identity,'metadataColdModelAdmitted':model_admitted,'metadataFutureIncludingClosureAndLedger':future,'metadataCap':CAP,'metadataAdmitted':model_admitted and current+future<=CAP,'metadataHeadroom':CAP-current-future,'artifactUnionBytes':inv['artifactBytes'],'artifactCap':ARTIFACT_CAP,'artifactAdmitted':_artifact_admitted(inv['artifactBytes']),'diskAdmitted':forecast['admitted'],'diskBudget':forecast,'inventory':inv,'avdBaselineSemantics':'UNCHANGED_ORIGINAL_PER_CAMPAIGN_FRESH_BASELINE_NOT_LIFETIME_RESET_OF_NATIVE_APP','oldR08BaselineRef':{'path':str(old.relative_to(repo)),'sha256':hashlib.sha256(oldraw).hexdigest(),'bytes':len(oldraw)},'retainedAVDActualAllocatedBytes':baseline['allocatedBytes'],'growthFromOldR08BaselineForDisclosureOnly':oldgrowth,'nativeLifetimeCounters':'NOT_RESET; genuine native admission still required after authorized boot','scope':'SOURCE_AND_RESOURCE_PREVIEW_NOT_NATIVE_OR_RUNTIME_ACCEPTANCE'}
