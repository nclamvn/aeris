"""Finite RC case contracts; no receipt alone grants flight or storage authority."""
from pathlib import Path
import hashlib,json,re,time
from .paths import repository
from .metadata_budget import encoded
from .mission16 import SLOTS,common_bindings

from .release_plan_h13 import plan,kinds
_PLAN=plan()
KINDS=kinds()
GENERATIONS={r['slot']:r['newGenerations']for r in _PLAN['roles'].values()if r['slot']in KINDS}
REMAINING={r['slot']:r['remainingGenerations']for r in _PLAN['roles'].values()if r['slot']in KINDS}
REPAIR_RESERVE=_PLAN['repairReserve']
ARCHIVE_BOUNDARY={r['slot']:r['archiveBoundary']for r in _PLAN['roles'].values()if r['slot']in KINDS}

def need(v,n):
 if not v:raise ValueError('RC01_'+n)
def ref_file(ref,*,maximum=262144):
 need(type(ref)is dict and set(ref)=={'path','bytes','sha256'},'REFERENCE_SCHEMA');p=Path(ref['path']).absolute();repo=repository();need(p.is_relative_to(repo/'evidence')and not any(x.is_symlink()for x in[p,*p.parents])and p.is_file()and p.stat().st_nlink==1 and type(ref['bytes'])is int and 0<ref['bytes']<=maximum and p.stat().st_size==ref['bytes']and re.fullmatch('[a-f0-9]{64}',ref['sha256']),'REFERENCE_SCOPE_BOUND');raw=p.read_bytes();need(hashlib.sha256(raw).hexdigest()==ref['sha256'],'REFERENCE_SHA');return p,raw

def storage_anchor(path,digest,manifest):
 p=Path(path).absolute();need(p.is_relative_to(repository()/'evidence/betarc01')or p.is_relative_to(repository()/'evidence/nativejournal17'),'STORAGE_ANCHOR_SCOPE');need(p.is_file()and not any(x.is_symlink()for x in[p,*p.parents])and p.stat().st_size<=32768,'STORAGE_ANCHOR_BOUND');raw=p.read_bytes();need(hashlib.sha256(raw).hexdigest()==digest,'STORAGE_ANCHOR_SHA');v=json.loads(raw);need(v.get('format')=='aeris-betarc01-root-native-storage-anchor'and v.get('version')==1 and v.get('authorityRestorable')is False and v.get('APKSHA256')==manifest['native']['APK_SHA256']and v.get('nativeSourceSHA256')==manifest['native']['sourceSHA256']and re.fullmatch('[a-f0-9]{64}',v.get('registryHead',''))and v['registryHead']!='0'*64,'STORAGE_ANCHOR_IDENTITY');need(type(v.get('archiveReceivers'))is list and 1<=len(v['archiveReceivers'])<=8 and type(v.get('approvedSources'))is list and len(v['approvedSources'])<=8,'STORAGE_ANCHOR_FINITE_SOURCES');return v

def generation_forecast(active,slot,*,remaining_generations):
 need(type(active)is int and 0<=active<=8 and slot in GENERATIONS and type(remaining_generations)is int and remaining_generations>=0,'GENERATION_FORECAST_TYPES');need(remaining_generations==REMAINING[slot],'SOURCE_HELD_REMAINING_PLAN_NO_CALLER_DISCOUNT');required=GENERATIONS[slot];need(active+required+remaining_generations+REPAIR_RESERVE<=8,'ACTIVE8_FULL_CAMPAIGN_FORECAST_REFUSED_NO_START');return {'activeObserved':active,'currentCaseMaximumNew':required,'remainingPlannedNew':remaining_generations,'repairReserve':REPAIR_RESERVE,'projectedMaximumActive':active+required+remaining_generations+REPAIR_RESERVE,'nextExplicitArchiveBoundary':ARCHIVE_BOUNDARY[slot],'activeLimit':8,'refundOrReset':False,'unresolvedGenerationMayNotRotate':True}

def qualify_existing(owner,case,anchor_path,anchor_sha,node,*,remaining_generations):
 """PRESENT-only package observation, complete cold data replay before Activity."""
 from .integrated_release import enabled
 if enabled():
  from .fresh_storage import qualify_existing as fresh_existing
  return fresh_existing(owner,case,anchor_path,anchor_sha,node,remaining_generations=remaining_generations)
 need(not getattr(case['device'],'migration17_verified',False),'QUALIFY_ONCE_BEFORE_ACTIVITY');a=storage_anchor(anchor_path,anchor_sha,owner.manifest);case['native'].install_selected(owner.candidate,owner.digest,deadline_ns=time.monotonic_ns()+90_000_000_000)
 d=case['device'];auth=json.loads(__import__('aeris_runtime.once_reader',fromlist=['read_ref']).read_ref(d.root,case['native'].application_domain['authorizationRef']));backup=auth['existingNewDomainBackup'];need(auth['targetPackagePresenceClassification']=='PRESENT'and auth['noClearWipeRenameOrDelete']is True and auth['counterResetOrCreditRefund']is False,'GENUINE_PRESENT_WITHOUT_INSTALL')
 from planning.betarc01.tar_profile_h7.archive import verify_storage
 proof=verify_storage(backup['path'],backup['sha256'],a['registryHead'],source_candidate=owner.digest,archive_receivers=a['archiveReceivers'],approved_sources=a['approvedSources'],node=node)
 need(proof['pendingTransactions']==0 and proof['allArchiveReceiversVerified']is True,'ACTUAL_COLD_REGISTRY_COMPLETE');active=sum(x.startswith('files/product-input01/')and x.endswith('.aj02')for x in proof['originalInputFiles']);forecast=generation_forecast(active,owner.root.name,remaining_generations=remaining_generations)
 # The exact observed index head is an external anchor, never a claimed
 # current clock/authority. Activity is admitted only after full-byte replay.
 case['storageAnchorRC01']=a;case['storageProofBeforeRC01']=proof;case['generationForecastRC01']=forecast;case['device'].migration17_verified=True;case['native'].continuation_storage_anchor=a
 owner.write('native-storage-before-rc01.json',{'format':'aeris-betarc01-prelaunch-native-storage-proof','version':1,'candidateSHA256':owner.digest,'nativeTARSHA256':backup['sha256'],'proof':proof,'generationForecast':forecast,'authorityRestorable':False});return proof

def qualify_closed(owner,case,node):
 """Current originals are checked against all archive receipts before crypto."""
 from .integrated_release import enabled
 if enabled():
  from .fresh_storage import qualify_closed as fresh_closed
  return fresh_closed(owner,case,node)
 a=case['storageAnchorRC01'];export=case['native'].closed_export['export']
 from planning.betarc01.tar_profile_h7.archive import verify_storage
 selected=[x['snapshot']['input']['journal']['generation']for x in case['native'].archived_lifecycles]+[case['native'].closed_snapshot['input']['journal']['generation']]
 proof=verify_storage(export['path'],export['sha256'],case['storageProofBeforeRC01']['registryHead'],source_candidate=owner.digest,archive_receivers=a['archiveReceivers'],approved_sources=a['approvedSources'],node=node,require_selected_closed=selected)
 raw=encoded(proof);need(len(raw)<=65536,'CLOSED_REGISTRY_PROOF64K');path=owner.root/'reports/native-journal17-archive-proof.json';ref=owner.budget.write('external_task',path,raw);case['archiveProofRef17']={'path':str(path),'bytes':len(raw),'sha256':ref['sha256']};return proof
