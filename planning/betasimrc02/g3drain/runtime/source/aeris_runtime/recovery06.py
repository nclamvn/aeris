"""Original-command and full-private recovery verifier. No write authority."""
from pathlib import Path
import json,re
from .fresh_qualification import need,original,anchor
from .domain_forensic import verify_context
from .once_reader import read_ref
from .paths import repository
from planning.betaandroid06.replay import make_plan,parse,receive,sha,number
from . import product_inputs

def verify_capture(owner,typed):
 need(type(typed)is dict and set(typed)=={'g110Recovery06'},'RECOVERY_TYPED_PROOF');v=typed['g110Recovery06'];cold=v['cold'];caps=verify_context(owner,cold);need(owner.root.name=='m2505','RECOVERY_EXACT_SLOT');a=anchor();root=owner.case['device'].root;plan_ref=v['planRef'];pp=Path(plan_ref['path']);need(pp==owner.root/'reports/recovery06-plan.record'and pp.is_file()and not pp.is_symlink(),'RECOVERY_PLAN_ORIGINAL_PATH');raw=pp.read_bytes();need(len(raw)==plan_ref['bytes']and sha(raw)==plan_ref['sha256'],'RECOVERY_PLAN_ORIGINAL_SHA')
 pins=owner.manifest['productInputClosure']['pins'];helper=pins['planning/betaandroid06/recovery06.jar'];need(re.fullmatch('[a-f0-9]{32}',v['nonce'])and raw==make_plan(owner.digest,helper,v['nonce']),'RECOVERY_ORIGINAL_BASELINE_PLAN');guest='/data/local/tmp/aeris-recovery06-'+v['nonce'];need(v['guest']==guest,'RECOVERY_GUEST_SCOPE');expected=['shell','sh',guest+'/run.sh',cold['kernelBootUUID'],v['guardDev'],v['guardIno'],a['baseAPK']]
 row,out=original(owner,v['helperCommandRef'],expected);need(caps[0]['finishedHostNs']<=row['startedHostNs']<=row['endedHostNs']<=caps[1]['startedHostNs'],'RECOVERY_HELPER_CAUSALITY')
 for key,h in [('helper',helper),('wrapper',pins['planning/betaandroid06/run-guest.sh']),('plan',sha(raw))]:
  path=guest+('/recovery06.jar'if key=='helper'else'/run.sh'if key=='wrapper'else'/plan.record');record,data=original(owner,v['remoteHashRefs'][key],['shell','sha256sum',path]);need(data.decode().split()==[h,path]and record['endedHostNs']<=row['startedHostNs'],'RECOVERY_STAGED_ORIGINAL_SHA')
 report=receive(Path(cold['captures'][0]['path']),cold['captures'][0]['sha256'],Path(cold['captures'][1]['path']),cold['captures'][1]['sha256'],raw);result=parse(out,'AERIS_RECOVERY06_COMMITTED_V1',set('proofSHA registrySHA registryHead commitStartedNs commitFinishedNs status'.split()));start=number(result['commitStartedNs']);end=number(result['commitFinishedNs']);evidence=report['recoveryProof'];need(result['status']=='UNUSED_RECOVERY_COMMITTED_NOT_FLIGHT'and result['proofSHA']==report['proofSHA256']and result['registryHead']==report['registryProof']['registryHead']and result['registrySHA']==report['registryProof']['originalInputFiles']['files/product-input-registry17/highwater.aj17']['sha256']and number(evidence['doubleReadFinishedNs'])<=start<=end<start+200_000_000 and end<number(evidence['acquiredNs'])+2_000_000_000,'RECOVERY_COMPLETE_ORIGINAL_COMMIT')
 need(evidence['currentBoot']==cold['kernelBootUUID']and evidence['guardDev']==v['guardDev']and evidence['guardIno']==v['guardIno'],'RECOVERY_KERNEL_FENCE_BINDING');return report
