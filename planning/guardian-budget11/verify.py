"""Readonly verification of frozen files and this investigation's finite result."""
import hashlib,importlib.util,json,stat,sys
from pathlib import Path
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
sha=lambda raw:hashlib.sha256(raw).hexdigest()
spec=importlib.util.spec_from_file_location('baseline_readonly',REPO/'planning/beta-sim-integrated02/baseline.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
files,missing,changed=m.audit();assert not missing and not changed
counts={}
for name in('artifact-storage06','lock-contract07','source-zip08','inventory09','capture10'):
 p=REPO/'planning'/name;rows=json.loads((p/'files-sha256.json').read_text())['files']
 for n,r in rows.items():
  f=p/n;assert sha(f.read_bytes())==r['sha256']and f.stat().st_size==r['bytes'],str(f)
 counts[name]=len(rows)
diag=json.loads((AREA/'diagnosis.json').read_bytes());actual=json.loads((AREA/'admission.json').read_text());v=actual['actual'];assert len(diag['mockCases'])==8 and all(r['pass']for r in diag['mockCases'])
assert diag['gapBytes']==20736 and diag['exactQueryOnlyGapBytes']==16640 and v['blockers']==['SOURCE_PROFILE_REMAINING_GUARDIAN_AND_ACTIVE_PEAK']and v['actorAuthorityGranted']is False and v['registryPublished']is False
assert not(REPO/'evidence/betarc01/m6001').exists()and not(REPO/'.local/betaintegrated01/betasim-runtime-capture10').exists()
assert sha((REPO/'evidence/betarc01/m5901/metadata-budget/metadata-ledger.json').read_bytes())==diag['ledgerSHA256']
assert v['lineage']['quarantineCount']==29 and v['lineage']['quarantineBytes']==4079872 and v['lineage']['refundBytes']==0
assert not list(AREA.glob('.guardian11-*'))
value={'status':'NOT_READY_BUDGET_FIX_UNPROVEN_ADMISSION_REFUSED','protectedFilesVerified':len(files),'oldMilestoneFilesVerified':counts,'mockCasesPassed':8,'actualAdmissionAttempts':1,'candidateBuilt':False,'runtimeCodeChanged':False,'guardsChanged':False,'capsIncreased':False,'failedLeasesPreserved':29,'failedLeaseBytesPreserved':4079872,'failedLeaseRefundBytes':0,'ENDUREChanged':False,'actorAuthorityGranted':False,'AndroidSITL':'NOT_CHECKED_ADMISSION_REFUSED','temporaryFixturesRemaining':[],'sameAuthorVerification':True,'workRemaining':'SOURCE_BACKED_FULL_LIFECYCLE_OPTIMIZATION_OR_EXPLICIT_QUALIFICATION_SCOPE_DESIGN_REQUIRED'}
(AREA/'integrity.json').write_text(json.dumps(value,sort_keys=True,indent=2)+'\n');print(json.dumps(value))
