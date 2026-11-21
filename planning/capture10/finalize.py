"""Readonly source/old-evidence verification, no actor authority."""
import hashlib,importlib.util,json,os,stat
from pathlib import Path
from sealed_selection import AREA,REPO,HERE,PIN,BASE_PATH,selection
sha=lambda raw:hashlib.sha256(raw).hexdigest()
sp=importlib.util.spec_from_file_location('protected_baseline',REPO/'planning/beta-sim-integrated02/baseline.py');bl=importlib.util.module_from_spec(sp);sp.loader.exec_module(bl)
expected,missing,changed=bl.audit();assert not missing and not changed
oldcounts={}
for name in('artifact-storage06','lock-contract07','source-zip08','inventory09'):
 area=REPO/'planning'/name;rows=json.loads((area/'files-sha256.json').read_text())['files']
 for n,r in rows.items():assert sha((area/n).read_bytes())==r['sha256'],str(area/n)
 oldcounts[name]=len(rows)
old=json.loads((REPO/'planning/inventory09/integrity.json').read_text())
for n,r in old['failureEvidenceFiles'].items():
 p=REPO/n;assert sha(p.read_bytes())==r['sha256']and p.stat().st_size==r['bytes']and stat.S_IMODE(p.stat().st_mode)==r['mode']
mock=json.loads((AREA/'sealed-mock.json').read_text());diag=json.loads((AREA/'diagnosis.json').read_text());assert mock['status']=='PASS'and mock['tests']==12 and mock['temporaryFixturesRemoved']
assert diag[0]['failure']=='ValueError:FAILURE_RESERVED_NO_REENROLLMENT'and diag[0]['collisions'][0]['sameID']and diag[0]['collisions'][0]['oldWeakrefDead']and not diag[0]['collisions'][0]['sameLease']and not diag[0]['collisions'][0]['oldLeaseStillInFlight']
assert diag[1]['failure']is None and diag[1]['commandsDispatched']==80 and diag[1]['registryEntries']==0
lock=json.loads((AREA/'release-lock.json').read_text());assert sha((HERE/'polygon-capsule.zip').read_bytes())==PIN==lock['candidateSHA256'];assert sha((REPO/lock['supervisor']['path']).read_bytes())==lock['supervisor']['sha256']
with selection()as(base,s):
 from aeris_runtime.pipeline_contract import require_closed_contract
 from aeris_runtime.failed_owner import proof,current_plan
 from aeris_runtime.storage_profile import GUARDIAN_NORMAL_KIB,profile_contract
 from aeris_runtime.candidate import allocated_artifact_union
 from aeris_runtime.launch_namespace import retained_campaigns
 from aeris_runtime.integrated_release import roles,config
 contract=require_closed_contract();p=proof();assert 'aeris_runtime/assets/failed-owner-plan.json'not in s
 assert sha((REPO/p['ledgerPath']).read_bytes())==p['failedLedgerSHA256']and len(p['files'])==47
 state=json.loads((REPO/p['ledgerPath']).read_text());normal=sum(GUARDIAN_NORMAL_KIB[k]*1024 for k in roles());peak=profile_contract()['guardianActivePeakBytes'];gross=normal+peak;protected=state.get('normalReserve',{}).get('guardian',0)+state.get('normalCleanupReserve',{}).get('guardian',0);required=max(0,gross-protected);left=state['remaining']['guardian'];deficit=required-left
 artifact=allocated_artifact_union(BASE_PATH.parent)+sum(r['artifactBytes']for r in retained_campaigns())+sum((HERE/n).stat().st_blocks*512 for n in('launcher.py','polygon_capsule.py','polygon-capsule.zip'))+5*2**20
 assert artifact==42352640<=42356736 and deficit==20736
 assert not any((REPO/'evidence/betarc01'/v['slot']).exists()for v in config()['steps'])
 assert not(REPO/config()['metadataRoot']).exists()and not(REPO/config()['profileHome']).exists()
 # No unsealed source drift relative to the built bytes for changed modules.
 for n in('metadata_budget.py','once_store.py','failed_owner.py'):assert s['aeris_runtime/'+n]==(AREA/'source'/n).read_bytes()
screen=json.loads((AREA/'admission-screen.json').read_text());stderr=(AREA/'admission.stderr').read_text();needle='A9_SOURCE_ADMISSION_REFUSED:';failure=json.loads(stderr[stderr.rfind(needle)+len(needle):].strip())
assert screen['exit']==1 and failure['blockers']==['SOURCE_PROFILE_REMAINING_GUARDIAN_AND_ACTIVE_PEAK']and failure['locksHeld']==6 and failure['actorAuthorityGranted']is False and failure['registryPublished']is False
assert failure['candidateSHA256']==PIN and failure['lineage']['quarantineCount']==29
assert failure['lineage']['quarantineBytes']==4079872 and failure['lineage']['refundBytes']==0 and failure['power']['AC']and failure['diskFreeBytes']>=failure['diskRequiredBytes']
assert not list(AREA.glob('.capture10-*'))
value={'status':'CAPTURE_FIX_SEALED_MOCK_PASS_ADMISSION_REFUSED_GUARDIAN','candidateSHA256':PIN,'causeReproduced':'REUSED_OBJECT_ID_OF_DEAD_WEAKREF_AFTER_SUCCESSFUL_LEASE_RELEASE_NOT_SAME_LEASE','oldCommandsBeforeRefusal':diag[0]['commandsDispatched'],'newSequentialCommands':80,'sealedMockCases':12,'independentReview':False,'actualAndroid':'NOT_CHECKED','AndroidSITLShort':'NOT_CHECKED_ADMISSION_REFUSED','actorAuthorityGranted':False,'newSlotsOpened':[],'oldProtectedFilesChecked':len(expected),'oldMilestoneFilesChecked':oldcounts,'m5901OriginalEvidenceFilesChecked':len(old['failureEvidenceFiles']),'oldSHAAndModesChanged':False,'failedLeasesHeld':29,'failedLeaseBytesHeld':4079872,'failedLeaseRefundBytes':0,'currentGuardianRemainingBytes':left,'requiredGuardianNetBytes':required,'requiredGuardianGrossBytes':gross,'protectedGuardianHoldsBytes':protected,'normalGuardianRolesBytes':normal,'activeGuardianPeakBytes':peak,'guardianDeficitBytes':deficit,'artifactProjectedBytes':artifact,'artifactCapBytes':42356736,'artifactReserveBytes':5*2**20,'artifactMarginBytes':42356736-artifact,'deltaCount':lock['deltaCount'],'capsRaised':False,'runtimeGuardsChanged':False,'ENDUREModified':False,'APKBuildOrSigning':False,'contract':contract,'actualAdmission':failure,'scratchRemaining':[],'requirementCoverage':{'diagnosisAndFix':'PASS_FINITE_REPRODUCTION','nativePreparationPathMock':'PASS_SYNTHETIC_ADB_REAL_COMMAND_LEDGER_CAPTURE','failureGuardsAndNestedOperations':'PASS','sealedCandidatePinsAndBudget':'PASS','actualSupervisorAdmission':'REFUSED_GUARDIAN_CAPACITY','AndroidSITLShort':'NOT_CHECKED_NOT_ADMITTED'}}
(AREA/'completion.json').write_text(json.dumps(value,sort_keys=True,indent=2)+'\n')
print(json.dumps({k:value[k]for k in('status','sealedMockCases','guardianDeficitBytes','oldProtectedFilesChecked','artifactMarginBytes','deltaCount')}))
