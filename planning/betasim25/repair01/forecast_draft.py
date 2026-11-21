"""Actual DRAFT bytes / existing uncompressed packager allocation DATA.
Never calls freeze, emits a PASS gate, publishes CAS, or grants actor authority.
"""
from pathlib import Path
import hashlib,json,os,sys
ROOT=Path(__file__).resolve().parents[3]
HERE=ROOT/'planning/betasimrc02/runtime-betasim25-repair01'
PKG=HERE/'runtime/source/aeris_runtime'
OLD=ROOT/'evidence/nativejournal17/candidates/19493346618306db86024d017840d586c92f48fa50a251181bcbf1b4f687a8f3'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def enc(v):return canonical(v)+b'\n'
def aligned(n):return((n+4095)//4096)*4096
def forecast():
 sys.path[:0]=[str(PKG.parent),str(ROOT)];os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.dont_write_bytecode=True
 from aeris_runtime.candidate import (allocated_artifact_union,immutable_object_plan,R1_RESERVE_DECISION,
  R1_RESERVE_SHA256,r1_artifact_policy,r1_publication_projection,r1_verify_artifact_namespace)
 policy=r1_artifact_policy()
 from aeris_runtime.pipeline_contract import require_closed_contract
 from aeris_runtime.product_inputs import validate
 checks={}
 for name,fn in [('actualProductClosure',validate),('actualClosedWriterContract',require_closed_contract)]:
  try:checks[name]={'status':'SOURCE_READONLY_CHECK_COMPLETED_NOT_ACTOR_QUALIFICATION','result':fn() if name!='actualProductClosure' else {'pins':len(fn()['pins'])}}
  except BaseException as error:checks[name]={'status':'SOURCE_COMPOSITION_REFUSED_NOT_READY','error':type(error).__name__+':'+str(error)}
 payload={str(Path('aeris_runtime')/p.relative_to(PKG)):p.read_bytes()for p in sorted(PKG.rglob('*'))if p.is_file()and'__pycache__'not in p.parts and p.suffix in('.py','.json','.txt','.parm')}
 source_pins={n:sha(raw)for n,raw in payload.items()}
 product=json.loads((PKG/'assets/product-input-closure.json').read_bytes())
 qa={'format':'aeris-r1-draft-unqualified-allocation-data','version':1,'status':'EVIDENCE_DATA_NOT_QA','sourceSHA256':source_pins,'productSourceSHA256':product['pins'],'nativeBuildReceiptSHA256':sha((OLD/'native-build-receipt.json').read_bytes()),'actorsStarted':False,'compositionChecks':checks}
 qa_raw=enc(qa);qa_bound=max(32768,aligned(len(qa_raw)))
 extras={n:(OLD/n).read_bytes()for n in('native.apk','native-inputs.tar.gz','native-build-receipt.json')};extras['qa-gate.json']=qa_raw
 unique={sha(raw):raw for raw in[*payload.values(),*extras.values()]}
 artifact=ROOT/'evidence/nativejournal17/candidates';origins,reuse=immutable_object_plan(artifact,unique)
 original=json.loads((OLD/'candidate.json').read_bytes())
 manifest={**original,'label':policy['candidateLabel'],'sourceSHA256':source_pins,'retainedObjects':{n:sha(raw)for n,raw in extras.items()},'qaGateSHA256':sha(qa_raw),'productSourceSHA256':product['pins'],'productInputClosure':product,'immutableObjectReuse':reuse}
 manifest['externalFrozenSHA256']={**original['externalFrozenSHA256'],R1_RESERVE_DECISION:R1_RESERVE_SHA256}
 manifest['artifactReserveDecisionSHA256']=R1_RESERVE_SHA256
 raw_manifest=canonical(manifest)+b'\n';digest=sha(canonical(manifest));target=artifact/digest
 if target.exists():raise ValueError('DRAFT_DATA_DESTINATION_UNEXPECTEDLY_EXISTS')
 destinations=[target/'candidate.json',target/'candidate.sha256',*[target/'source'/n for n in payload],*[target/n for n in extras],*[artifact/'objects'/h for h in unique]]
 directories=set()
 for destination in destinations:
  parent=destination.parent
  while parent.is_relative_to(artifact):
   if not parent.exists():directories.add(parent)
   if parent==artifact:break
   parent=parent.parent
 new_objects=sum(aligned(len(raw))for h,raw in unique.items()if h not in origins)
 qa_extra=max(0,qa_bound-aligned(len(qa_raw)))
 namespace=aligned(len(raw_manifest))+aligned(65)+4096*len(directories)
 r1_verify_artifact_namespace(artifact)
 current=allocated_artifact_union(artifact)
 reserve=policy['minimumRemainingReserveBytes'];cap=policy['artifactCapBytes']
 additional=new_objects+namespace+qa_extra
 projection=r1_publication_projection(current,additional,policy['candidateLabel'])
 helpers=[p for p in HERE.rglob('*')if p.is_file()and not p.is_relative_to(HERE/'runtime')]
 return {'format':'aeris-r1-whole-draft-artifact-allocation-data','version':1,'status':'DRAFT_ALLOCATION_DATA_NOT_SEALED_NOT_QA_NOT_CANDIDATE','actorsStarted':False,'candidateCreated':False,'QAStatusFabricated':False,'nativeBuildOrSignPerformed':False,'storageRepresentation':'EXISTING_UNCOMPRESSED_4KiB_PRECHARGE_NO_COMPRESSION_CREDIT','draftSourceFiles':len(payload),'draftSourceSHA256':source_pins,'draftGraphSHA256':sha((PKG/'assets/product-input-closure.json').read_bytes()),'draftProductPins':len(product['pins']),'compositionChecks':checks,'actualCurrentArtifactBytes':current,'capBytes':cap,'heldReserveBytes':reserve,'originalReserveBytes':policy['initialReserveBytes'],'maximumReserveUseBytes':policy['maximumReserveUseBytes'],'authorizedMaximumCandidatePublications':policy['maximumCandidatePublications'],'artifactReserveDecisionSHA256':R1_RESERVE_SHA256,'projectedReserveUseBytes':projection['reserveUseBytes'],'projectedRemainingReserveBytes':projection['remainingReserveBytes'],'availableCandidateBytes':cap-current-reserve,'newUniqueObjects':len([h for h in unique if h not in origins]),'newObjectsPhysicalBoundBytes':new_objects,'QAEvidenceDataBytes':len(qa_raw),'QAEnvelopePhysicalBoundBytes':qa_bound,'QAAdditionalEnvelopeBytes':qa_extra,'candidateManifestDataBytes':len(raw_manifest),'candidateManifestAlignedBytes':aligned(len(raw_manifest)),'directoryCount':len(directories),'namespacePhysicalBoundBytes':namespace,'fullDraftAdditionalPhysicalBoundBytes':additional,'projectedArtifactWithReserveBytes':current+additional+reserve,'deficitUnderCurrentCapAndReserveBytes':max(0,current+additional+reserve-cap),'maximumReserveKeeping40MiBCapBytes':max(0,cap-current-additional),'artifactAdmitted':projection['admitted'],'draftHelpersOutsidePackagedSource':{'files':len(helpers),'logicalBytes':sum(p.stat().st_size for p in helpers),'allocatedFileBytes':sum(p.stat().st_blocks*512 for p in helpers),'classification':'SOURCE_HELD_PRODUCT_INPUTS_NOT_NEW_CAS_SOURCE_OBJECTS_BY_EXISTING_PACKAGER','noCachedArtifactCredit':True},'proofLimit':'QA manifest is explicitly unqualified DATA with a conservative physical envelope, not a valid candidate or activation. Any changed draft/gate/manifest requires recomputation. Creation-peak scratch is not discounted.'}
if __name__=='__main__':
 value=forecast();print(json.dumps(value,sort_keys=True))
