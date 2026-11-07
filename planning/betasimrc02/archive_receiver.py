"""Independent cold-byte receiver for a fresh release's explicit archive.

No Android calls, mutation, automatic source approval or flight acceptance.
The original RC01 P256/status/clock approval chain remains mandatory for used
generations. A fresh genesis is not an enrollment of historical generations.
"""
from pathlib import Path
import argparse,base64,json,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'planning/nativejournal17')]
from planning.betarc01.archive.common_rc01 import canonical,decode,need,original_ref,sha
from planning.betarc01.archive.closed_sources import closed_sources
from planning.betarc01.archive.receiver_rc01 import qualify_active
from planning.betarc01.tar_profile_h7.reader import native_tar

def bind_sources(owner,checkpoint,additional):
 from aeris_runtime.metadata_campaign import Escrow
 from aeris_runtime.integrated_release import metadata_root,config
 from planning.betarc01.archive.common_rc01 import approved_capsule
 need(type(additional)is list,'EXPLICIT_SOURCE_REF_LIST')
 refs=[*checkpoint['approvedSources'],*additional]
 need(len(refs)<=8 and len({r['sha256']for r in refs})==len(refs),'SOURCE_COUNT_AND_NO_REPLAY')
 state,_,_=Escrow(metadata_root(),owner.digest,config()).read()
 need(state is not None and state['active']['slot']==owner.root.name,'CURRENT_ARCHIVE_OWNER')
 completed={x['slot']for x in state['history']}
 kinds={x['slot']:x['kind']for x in config()['steps']}
 for ref in refs:
  request,options,_,_=approved_capsule(ref)
  case=Path(request['caseRoot'])
  need(request['candidateSHA256']==owner.digest and request['candidatePath']==str(owner.candidate)
   and case.parent==owner.repo/'evidence/betarc01' and case.name in completed
   and kinds[case.name]in('polygon','corridor','integrated')
   and options['descriptor']['native']==owner.manifest['native'],'SAME_RELEASE_COMPLETED_SOURCE_ONLY')
 # Rehash each complete original inventory and original Node capture. This
 # does not issue Root approval from a summary or turn a failed case into success.
 proofs=closed_sources(refs)
 need(all(q['candidateSHA256']==owner.digest for q in proofs.values()),'SAME_RELEASE_CRYPTO_SOURCES')
 return {**checkpoint,'approvedSources':refs},proofs

def receive_bytes(owner,backup,proof_raw,checkpoint,additional,*,cold_replay):
 """The injected seam in tests replaces only raw Android/candidate replay."""
 from aeris_runtime.integrated_release import step
 from aeris_runtime.fresh_storage import replay
 proof=decode(proof_raw);manifest,android=cold_replay(proof,backup)
 need(manifest==owner.manifest and Path(android)==owner.root/'sessions'/step(owner.root.name)['run']/'android-api',
  'EXACT_CURRENT_COLD_BACKUP_IDENTITY')
 row=step(owner.root.name)
 need(row['kind']=='archive-unused' and type(row['selectedCount'])is int and 1<=row['selectedCount']<=6,'EXPLICIT_ARCHIVE_BOUNDARY')
 current,proofs=bind_sources(owner,checkpoint,additional)
 scan=native_tar(backup,proof['backupSHA256'])
 need(1<=len(scan['journals'])==row['selectedCount']<=6,'EXACT_PLANNED_ACTIVE_COUNT')
 storage=replay(owner,{'path':str(backup),'sha256':proof['backupSHA256']},current,tuple(scan['journals']))
 need(storage['pendingTransactions']==0 and storage['allArchiveReceiversVerified']is True,'COMPLETE_COLD_REGISTRY')
 originals=qualify_active(scan,manifest,proofs)
 report={'format':'aeris-journal17-independent-full-byte-receiver','version':1,
  'status':'COMPLETE_COLD_BACKUP_AND_ORIGINAL_GENERATIONS_VERIFIED_NOT_FLIGHT',
  'package':manifest['native']['package'],'oldAPKSHA256':manifest['native']['APK_SHA256'],
  'oldSourceSHA256':manifest['native']['sourceSHA256'],'newSourceSHA256':manifest['native']['sourceSHA256'],
  'backupSHA256':scan['tarSHA256'],'backupBytes':scan['tarBytes'],'coldProofSHA256':sha(proof_raw),
  'expectedHostRegistryHead':checkpoint['registryHead'],'allPrivateFiles':len(scan['files']),
  'allPrivateLogicalBytes':scan['logicalBytes'],'totalInputArchiveIndexControlBytes':scan['inputBytes'],
  'originals':originals,'authorityRestorable':False,'actualFlightAccepted':False,
  'rootApprovedUsedSources':current['approvedSources'],
  'closedSourceQualification':'ORIGINAL_ADB_STATUS_ACK_P256_RC_CLOCK_REPLAY_NOT_ASSERTED_DISPOSITION'}
 raw=canonical(report)+b'\n';need(len(raw)<=32768,'RECEIVER_REPORT32K')
 fields=[('package',manifest['native']['package']),('oldAPK',report['oldAPKSHA256']),
  ('oldSource',report['oldSourceSHA256']),('newSource',report['newSourceSHA256']),
  ('backup',report['backupSHA256'],str(report['backupBytes'])),('receiver',sha(raw)),
  ('cold',report['coldProofSHA256']),('expectedHead',report['expectedHostRegistryHead'])]
 lines=['AERIS_JOURNAL_LIFECYCLE17\t1',*['\t'.join(x)for x in fields]]
 lines+=['\t'.join(('generation',x['generation'],str(x['bytes']),x['sha256'],x['disposition'],x['proofSHA256']))for x in originals]
 plan=('\n'.join([*lines,'end',''])).encode('ascii');need(len(plan)<=4096,'PLAN4K_EXISTING_ADMIN_BOUND')
 return raw,plan

def main():
 p=argparse.ArgumentParser(allow_abbrev=False)
 for n in('backup','cold-proof','cold-proof-sha','checkpoint','checkpoint-sha'):p.add_argument('--'+n,required=True)
 p.add_argument('--approved-source',action='append',default=[]);a=p.parse_args()
 proof_raw=original_ref({'path':a.cold_proof,'bytes':Path(a.cold_proof).stat().st_size,'sha256':a.cold_proof_sha},32768,within=ROOT/'evidence/betarc01')
 proof=decode(proof_raw)
 # This loads only the exact immutable candidate in a fresh interpreter and
 # verifies actual cold-before/APK/TAR/cold-after command references and clocks.
 from planning.nativejournal17.receiver17 import cold_originals
 manifest,android=cold_originals(proof,a.backup)
 from types import SimpleNamespace
 from aeris_runtime.fresh_storage import anchor
 case=Path(android).parents[2]
 owner=SimpleNamespace(root=case,repo=ROOT,candidate=Path(proof['candidatePath']),digest=proof['candidateSHA256'],manifest=manifest)
 checkpoint=anchor(owner,a.checkpoint,a.checkpoint_sha)
 raw,plan=receive_bytes(owner,a.backup,proof_raw,checkpoint,[decode(x)for x in a.approved_source],
  cold_replay=lambda *_:(manifest,android))
 result={'format':'aeris-journal17-fresh-cold-receiver-result','version':1,
  'reportBase64':base64.b64encode(raw).decode(),'reportSHA256':sha(raw),
  'planBase64':base64.b64encode(plan).decode(),'planSHA256':sha(plan),
  'readOnly':True,'actorsStarted':False,'authorityRestorable':False}
 output=canonical(result)+b'\n';need(len(output)<=65536,'RECEIVER_CLI64K');sys.stdout.buffer.write(output)
if __name__=='__main__':main()
