"""Fresh-release cold continuation: current originals, never old g103/g110 state.

Archive execution remains a separate, proof-bound administrative operation.
This verifier accepts its original receiver reports, not an archive intention.
"""
from pathlib import Path
import hashlib,json,time
from .paths import repository
from .integrated_release import need,config,genesis_anchor,metadata_root
from .metadata_campaign import Escrow
from .metadata_budget import encoded
from .rc01 import ref_file,generation_forecast

def anchor(owner,path,digest):
 p,raw=ref_file({'path':path,'bytes':Path(path).stat().st_size,'sha256':digest},maximum=32768)
 state,_,_=Escrow(metadata_root(),owner.digest,config()).read()
 need(state is not None and state['active']['slot']==owner.root.name and state['history'],'CURRENT_OWNER_AND_PREVIOUS_COLD_CHECKPOINT')
 previous=state['history'][-1]['slot'];expected=repository()/'evidence/betarc01'/previous/'reports/native-storage-anchor-rc02.json'
 need(p==expected,'PREVIOUS_SUCCESSFUL_STEP_CHECKPOINT_ONLY')
 q=json.loads(raw);a=genesis_anchor()
 need(q['format']=='aeris-fresh-release-storage-anchor'and q['version']==1 and q['candidateSHA256']==owner.digest and
  q['APK_SHA256']==owner.manifest['native']['APK_SHA256']and q['nativeSourceSHA256']==owner.manifest['native']['sourceSHA256']and
  q['genesisAuthorizationSHA256']==a['authorizationSHA256']and q['authorityRestorable']is False,'FRESH_CHECKPOINT_LINEAGE')
 need(type(q['archiveReceivers'])is list and len(q['archiveReceivers'])<=8 and
  type(q['approvedSources'])is list and len(q['approvedSources'])<=8,'BOUNDED_ORIGINAL_ARCHIVE_RECEIVERS_AND_CLOSED_SOURCES')
 return q

def replay(owner,export,checkpoint,selected=()):
 from planning.betarc01.tar_profile_h7.reader import native_tar,hash_file
 from planning.betasimrc02.archive_index import verify_archive_index
 receivers={}
 for ref in checkpoint['archiveReceivers']:
  _,raw=ref_file(ref,maximum=32768);need(ref['sha256']not in receivers,'NO_DUPLICATE_RECEIVER')
  q=json.loads(raw);need(q['oldAPKSHA256']==owner.manifest['native']['APK_SHA256']and q['newSourceSHA256']==owner.manifest['native']['sourceSHA256'],'SAME_RELEASE_RECEIVER')
  receivers[ref['sha256']]=raw
 scan=native_tar(export['path'],export['sha256'],allow_empty_active=True)
 proof=verify_archive_index(scan,checkpoint['registryHead'],source_candidate=owner.digest,
  archive_receivers=receivers,approved_sources=checkpoint['approvedSources'],node=None,
  require_selected_closed=selected,fresh_authorization=checkpoint['genesisAuthorizationSHA256'])
 if checkpoint.get('unknownGenerations'):
  from .g3_native import verify_checkpoint_unknown
  proof['retainedUnknownNative']=verify_checkpoint_unknown(owner,export,checkpoint)
 proof.update(sourceVerifierSHA256=hash_file(repository()/'planning/betasimrc02/archive_index.py'),
  sourceTarVerifierSHA256=hash_file(repository()/'planning/betarc01/tar_profile_h7/reader.py'),
  tarTransportProfile=scan['transportProfile'],freshGenesisAuthorizationSHA256=checkpoint['genesisAuthorizationSHA256'])
 return proof

def qualify_existing(owner,case,path,digest,node,*,remaining_generations):
 from .fresh_qualification import require_sdk_pair
 from .domain_contract import bind_existing
 require_sdk_pair(owner.manifest,owner.digest);checkpoint=anchor(owner,path,digest)
 d=case['device'];need(not getattr(d,'migration17_verified',False),'ONCE_BEFORE_ACTIVITY')
 d._cold_absence(time.monotonic_ns()+15_000_000_000)
 export=d._export_private(case['context']['run'],case['root']/'native-restart-metadata.tar',
  deadline_ns=time.monotonic_ns()+60_000_000_000,metadata_only=True,maximum_bytes=64*2**20,product_full_closed=True)
 d._cold_absence(time.monotonic_ns()+15_000_000_000)
 proof=replay(owner,export,checkpoint)
 forecast=generation_forecast(proof['activeJournals'],owner.root.name,remaining_generations=remaining_generations)
 bind_existing(owner,case,deadline_ns=time.monotonic_ns()+30_000_000_000)
 d.migration17_verified=True;case.update(storageAnchorRC02=checkpoint,storageProofBeforeRC02=proof,generationForecastRC01=forecast)
 case['native'].continuation_storage_anchor=checkpoint
 owner.write('native-storage-before-rc02.json',{'candidateSHA256':owner.digest,'proof':proof,'generationForecast':forecast,'authorityRestorable':False})
 return proof

def qualify_closed(owner,case,node):
 checkpoint=case['storageAnchorRC02'];export=case['native'].closed_export['export']
 selected=[x['snapshot']['input']['journal']['generation']for x in case['native'].archived_lifecycles]+[case['native'].closed_snapshot['input']['journal']['generation']]
 current={**checkpoint,'registryHead':case['storageProofBeforeRC02']['registryHead']}
 proof=replay(owner,export,current,selected);raw=encoded(proof);need(len(raw)<=65536,'COLD_PROOF64K')
 path=owner.root/'reports/native-journal17-archive-proof.json';r=owner.budget.write('external_task',path,raw)
 case['archiveProofRef17']={'path':str(path),'bytes':len(raw),'sha256':r['sha256']}
 # This is a data checkpoint. Escrow will not advance past this owner until
 # crypto/seal, managed closure and SDK exit0 have also succeeded.
 owner.write('native-storage-anchor-rc02.json',{**checkpoint,'registryHead':proof['registryHead'],
  'nativeTARSHA256':export['sha256'],'authorityRestorable':False})
 return proof
