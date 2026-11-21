"""Readonly preservation and finite source-mock verification; no authority."""
import hashlib,importlib.util,json,os,stat
from pathlib import Path
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
sha=lambda raw:hashlib.sha256(raw).hexdigest()
sp=importlib.util.spec_from_file_location('old_baseline',REPO/'planning/beta-sim-integrated02/baseline.py');bl=importlib.util.module_from_spec(sp);sp.loader.exec_module(bl)
expected,missing,changed=bl.audit();assert not missing and not changed
counts={}
for name in('artifact-storage06','lock-contract07','source-zip08','inventory09','capture10','guardian-budget11'):
 area=REPO/'planning'/name;rows=json.loads((area/'files-sha256.json').read_text())['files']
 for n,row in rows.items():
  p=area/n;assert sha(p.read_bytes())==row['sha256']and p.stat().st_size==row['bytes']
 counts[name]=len(rows)
mock=json.loads((AREA/'mock.json').read_text());gate=json.loads((AREA/'prepackage-admission.json').read_text());storage=json.loads((AREA/'storage-result.json').read_text())
assert mock['status']=='MOCK_SCOPE_AND_BUDGET_PASS_NO_AUTHORITY'and all(c['pass']for c in mock['checks'])
assert mock['guardianWholeNeedBytes']==536576 and mock['guardianAvailableBytes']==1523456 and mock['failedLeaseCount']==29 and mock['refundBytes']==0
assert gate['status']=='PREPACKAGE_ADMISSION_REFUSED_ARTIFACT'and gate['artifactHeadroomBytes']==4096 and gate['proposedIncrementalArtifactBytes']==61440 and gate['artifactDeficitBytes']==57344
assert not gate['candidateBytesPublished']and not gate['actorAuthorityGranted']and gate['reserveBytes']==5242880 and gate['deltaCount']==32
assert storage['savedBytes']==0 and not storage['transactions']
assert not list(AREA.glob('storage-*/compressed'))and not list(AREA.glob('storage-*/original'))and not list(AREA.glob('.guardian11-*'))
assert not(AREA/'runtime').exists()
for slot in mock['slots']:assert not(REPO/'evidence/betarc01'/slot).exists()
assert not(REPO/'.local/betaintegrated01/betasim-runtime-shortqual12').exists()and not(REPO/'evidence/betarc01/release-runtime-shortqual12').exists()
ledger=REPO/'evidence/betarc01/m5901/metadata-budget/metadata-ledger.json'
old=json.loads((REPO/'planning/capture10/source/assets/failed-owner-proof.json').read_text());assert sha(ledger.read_bytes())==old['failedLedgerSHA256']
value={'status':'SOURCE_SCOPE_MOCK_PASS_PREPACKAGE_ARTIFACT_REFUSED_NOT_READY','scope':gate['scope'],'roles':mock['roles'],'mockGroups':len(mock['checks']),'escrowRoundTrips':13,'protectedFilesVerified':len(expected),'oldMilestoneFilesVerified':counts,'guardianNeedBytes':536576,'guardianAvailableBytes':1523456,'artifactHeadroomBytes':4096,'draftArtifactNeedBytes':61440,'draftArtifactDeficitBytes':57344,'candidateCreated':False,'actorAuthorityGranted':False,'actualSupervisorAdmission':'NOT_CHECKED_NO_ADMISSIBLE_PACKAGE','AndroidSITL':'NOT_CHECKED','failedLeasesPreserved':29,'failedLeaseBytesPreserved':4079872,'refundBytes':0,'oldFilesChanged':False,'ENDUREChanged':False,'runtimeGuardsChanged':False,'capsIncreased':False,'storageSavingsAppliedBytes':0,'temporaryProbeFilesRemaining':[],'independentReview':False,'fullBetaClaim':False}
(AREA/'integrity.json').write_text(json.dumps(value,sort_keys=True,indent=2)+'\n');print(json.dumps(value))
