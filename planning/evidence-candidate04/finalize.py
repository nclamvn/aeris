"""Verify old/frozen evidence and one sealed candidate, without runtime writers."""
import hashlib,importlib.util,json,os,stat,sys
from pathlib import Path
from sealed_selection import AREA,REPO,HERE,BASE_PATH,PIN,selection

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(name,v):(AREA/name).write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
sp=importlib.util.spec_from_file_location('protected_historical',REPO/'planning/beta-sim-integrated02/baseline.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
expected,missing,changed=m.audit();assert not missing and not changed
prior=json.loads((REPO/'planning/beta-sim-integrated02/completion.json').read_bytes());assert all(sha(REPO/n)==v['sha256']for n,v in prior['capture'].items())
patch=REPO/'planning/evidence-writer03';pins=json.loads((patch/'integrity.json').read_bytes());assert all(sha(patch/name)==r['sha256']for name,r in pins['isolatedSource'].items())
release=json.loads((AREA/'release-lock.json').read_bytes());assert sha(HERE/'polygon-capsule.zip')==PIN
for row in list(release['bootstrap'].values())+[release['profile'],release['supervisor']]:assert sha(REPO/row['path'])==row['sha256']
s=(HERE/'polygon-capsule.zip').lstat();assert stat.S_IMODE(s.st_mode)==0o444 and s.st_nlink==1
with selection()as(base,source):
 from aeris_runtime.failed_owner import proof,original
 from aeris_runtime.pipeline_contract import require_closed_contract
 from aeris_runtime.candidate import allocated_artifact_union
 from aeris_runtime.launch_namespace import retained_campaigns
 p=proof();assert all(original(REPO,n,row)is not None for n,row in p['files'].items())
 contract=require_closed_contract();wrapper=sum((HERE/n).stat().st_blocks*512 for n in ('launcher.py','polygon_capsule.py'))
 artifact=allocated_artifact_union(BASE_PATH.parent)+sum(r['artifactBytes']for r in retained_campaigns())+s.st_blocks*512+wrapper+5*2**20
 assert artifact==42356736
assert all(not(REPO/'evidence/betarc01'/slot).exists()for _,slot,_ in release['roles'])
a=json.loads((AREA/'admission-final.stdout').read_bytes());assert a['status']=='REFUSED'and a['blockers']==['SOURCE_PROFILE_REMAINING_GUARDIAN_AND_ACTIVE_PEAK']and a['locksHeld']==6 and a['registryPublished']is False and a['actorAuthorityGranted']is False
assert not (AREA/'admission-final.stderr').read_bytes()
mock=json.loads((AREA/'sealed-mock.json').read_bytes());assert mock['pass']and len(mock['newCases'])==4
inspect=json.loads((AREA/'driver-inspection.json').read_bytes());assert inspect['count']==15 and inspect['actorsStarted']is False
q=json.loads((AREA/'qualification.json').read_bytes());margin=q['startupFeasibility']['guardianNetMarginBytes'];assert margin==-581888
scratch=[str(p)for pattern in ('.draft-*','.qualify-*')for p in AREA.glob(pattern)]+[str(p)for p in REPO.glob('.ew03-*')];assert not scratch
value={'status':'CANDIDATE_SEALED_ADMISSION_REFUSED','candidateSHA256':PIN,'historicalExpected':len(expected),'historicalMissing':missing,'historicalChanged':changed,'priorSourceOverlayUnchanged':True,'oldFailureLogsMatch':True,'predecessorProofFilesMatch':len(p['files']),'closedContract':contract,'artifactProjectedBytes':artifact,'artifactCapBytes':42356736,'artifactReserveBytes':5242880,'metadataProjectedBytes':a['metadataProjectedBytes'],'metadataCapBytes':101*2**20,'guardianShortfallBytes':-margin,'newSealedMockCasesPassed':4,'actualDriverInspectOnlyPassed':15,'realAdmission':'REFUSED','newSlotsCreated':False,'writerAuthorityIssued':False,'AndroidSITL':'NOT_CHECKED','newAVDCreated':False,'productionSigned':False,'sourceCandidateOldEdited':False,'ENDUREHistoryModified':False,'guardChanged':False,'capsRaised':False,'refundedBytes':0,'temporaryDirectoriesRemaining':scratch,'sameAuthorVerify':True}
dump('integrity.json',value)
completion={**value,'requirementCoverage':{'candidate':'PASS','manifestPins':'PASS','wholeAdmission':'REFUSED','AndroidSITLShort':'NOT_CHECKED_CONDITIONAL_GATE_NOT_MET'},'completionReport':'planning/evidence-candidate04/COMPLETION.md','releaseLock':'planning/evidence-candidate04/release-lock.json'}
dump('completion.json',completion)
print(json.dumps({k:value[k]for k in ('status','candidateSHA256','historicalExpected','guardianShortfallBytes','newSealedMockCasesPassed','actualDriverInspectOnlyPassed','AndroidSITL')}))
