"""Read-only checks of old evidence; publish results only in this isolated area."""
import ast,hashlib,importlib.util,json,shutil,sys
from pathlib import Path
from selected import AREA,REPO,originals,read,selection

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def dump(name,value):(AREA/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
_,source=originals();guards={};files={};diffs={}
for path in sorted((AREA/'source').glob('*.py')):
 raw=path.read_bytes();compile(raw,str(path),'exec');files[str(path.relative_to(AREA))]={'bytes':len(raw),'sha256':sha(path)}
 name='aeris_runtime/'+path.name
 try:original=read(name,source)
 except FileNotFoundError:continue
 def assignments(value):return [ast.dump(n,include_attributes=False)for n in ast.parse(value).body if isinstance(n,(ast.Assign,ast.AnnAssign))]
 guards[name]=assignments(original)==assignments(raw)
 import difflib
 diffs[name]=''.join(difflib.unified_diff(original.decode().splitlines(keepends=True),raw.decode().splitlines(keepends=True),fromfile='frozen/'+name,tofile='isolated/'+name))
(AREA/'source.diff').write_text(''.join(diffs.values()))
spec=importlib.util.spec_from_file_location('historical_baseline',REPO/'planning/beta-sim-integrated02/baseline.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
expected,missing,changed=module.audit()
old=json.loads((REPO/'planning/beta-sim-integrated02/completion.json').read_bytes())
old_logs={name:sha(REPO/name)==row['sha256']for name,row in old['capture'].items()}
pins={'runtime':'de6bd86c63633bd3e2b1ea17d5f1d133a78791836ace262870af97d9b488ce85','runtime-r1':'5be822c706b1fced0083a07a8b5b5b5b9d9b0edaa4646f7ac223a9edee88cf87','runtime-r2':'a83f7c6983f7cf53bc44d9f5d7505489464458a968e8ee4066ea5c6e2c9c6cf2'}
capsules={name:sha(REPO/'planning/beta-sim-integrated02'/name/'polygon-capsule.zip')==pin for name,pin in pins.items()}
retained=[]
with selection():
 from aeris_runtime.member_pack import read_reference
 for path in sorted((AREA/'mock-evidence').glob('*/manifest.json')):
  values=json.loads(path.read_bytes());assert values['mockOnly']and values['sourceIdentityIsFixture']
  for row in values['files']:
   actual=path.parent/row['path'];assert actual.stat().st_size==row['bytes']and sha(actual)==row['sha256']
  ledger=json.loads((path.parent/'metadata-budget/metadata-ledger.json').read_bytes());count=0
  for name,ref in ledger.get('logicalMemberRefs',{}).items():
   raw=read_reference(path.parent/'guardian/normal-evidence.pack',ref,require_sealed=name=='launch.json');assert len(raw)==ref['logicalBytes']and hashlib.sha256(raw).hexdigest()==ref['logicalSHA256'];count+=1
  retained.append({'case':path.parent.name,'hashedFiles':len(values['files']),'decodedCommittedMembers':count,'pass':True})
verify=json.loads((AREA/'verify.json').read_bytes());assert verify['pass']and len(verify['cases'])==15
assert not missing and not changed and all(guards.values())and all(capsules.values())and all(old_logs.values())
integrity={'historicalExpected':len(expected),'historicalMissing':missing,'historicalChanged':changed,'priorCapsulesMatch':capsules,'oldFailureLogsMatch':old_logs,'topLevelConstantsUnchanged':guards,'isolatedSource':files,'retainedMockEvidence':retained,'diskFreeBytes':shutil.disk_usage(AREA).free,'temporaryDirectoriesRemaining':[str(p)for p in REPO.glob('.ew03-*')],'candidateCreated':False,'AndroidSITLRun':False,'ENDUREHistoryModified':False,'reviewIsIndependent':False}
assert not integrity['temporaryDirectoriesRemaining'];dump('integrity.json',integrity)
dump('budget.json',{'newCaps':False,'metadataCapBytes':101*2**20,'guardianOwnerCapBytes':3*2**20,'rootQueryOwner':'host_queries','rootQueryOwnerCapBytes':2**20,'maximumRootClientsPerRole':2,'rootQueryPreCaptureReservationBytes':32768,'rootQueryMaximumRetainedAllocatedPerRoleBytes':20480,'rootQuery15RoleAllocatedBoundBytes':15*20480,'diagnosticReceiptOwner':'command_receipts','diagnosticReceiptOwnerCapBytes':5*2**20,'diagnosticReceiptPredispatchReservationPerChildBytes':16384,'unchangedMaximumDiagnosticChildren':4,'diagnosticReceiptMaximumAdditionalHeldPerRoleBytes':4*16384,'receiptPayloadLimitBytes':4096,'failureLeaseRefundBytes':0,'sharedActorLeaseCountIncrease':0,'rootQueryLeasePeakIncrease':1,'fullCampaignAdmission':'NOT_CHECKED_NOT_A_NEW_CANDIDATE','basis':'Each reservation debits existing regular owner balances before query/spawn; failure keeps the original lease. No credit from emergency receipt, compression prediction, or historic quarantine.'})
print(json.dumps({'tests':15,'mock':'PASS','historicalExpected':len(expected),'capsulesAndOldLogs':'PASS','independentRetainedDecode':'PASS','guards':'UNCHANGED','candidate':'NOT_CREATED','AndroidSITL':'NOT_CHECKED'}))
