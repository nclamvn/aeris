import ast,difflib,hashlib,importlib.util,json,sys
from pathlib import Path
from selected import AREA,REPO,HERE,BASE_PATH,PIN,original,read,selection

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def dump(name,value):(AREA/name).write_text(json.dumps(value,sort_keys=True,indent=2)+'\n')
sp=importlib.util.spec_from_file_location('old_integrity',REPO/'planning/beta-sim-integrated02/baseline.py');b=importlib.util.module_from_spec(sp);sp.loader.exec_module(b)
expected,missing,changed=b.audit();assert not missing and not changed
release=json.loads((REPO/'planning/evidence-candidate04/release-lock.json').read_bytes())
rows=[release['candidate'],release['profile'],release['supervisor'],*release['bootstrap'].values()]
assert all(sha(REPO/r['path'])==r['sha256']for r in rows)
old=json.loads((REPO/'planning/beta-sim-integrated02/completion.json').read_bytes());assert all(sha(REPO/n)==r['sha256']for n,r in old['capture'].items())
base,source=original();diff=[];overlay={};preserved={}
for p in sorted((AREA/'source').glob('*.py')):
 raw=p.read_bytes();prior=read('aeris_runtime/'+p.name,source);compile(raw,str(p),'exec')
 overlay[p.name]={'bytes':len(raw),'sha256':sha(p)}
 diff+=difflib.unified_diff(prior.decode().splitlines(keepends=True),raw.decode().splitlines(keepends=True),fromfile='C4/'+p.name,tofile='unsealed/'+p.name)
 def constants(t):return [ast.dump(n,include_attributes=False)for n in ast.parse(t).body if isinstance(n,(ast.Assign,ast.AnnAssign))and not(isinstance(n,ast.Assign)and any(isinstance(v,ast.Name)and v.id=='OWNER_CATALOGUE'for v in n.targets))]
 if p.name!='storage_profile.py':preserved[p.name]=constants(prior)==constants(raw)
assert all(preserved.values());(AREA/'source.diff').write_text(''.join(diff))
with selection()as(_,selected):
 from aeris_runtime.member_pack import read_reference
 from aeris_runtime.failed_owner import proof,original as read_old
 p=proof();assert all(read_old(REPO,n,r)is not None for n,r in p['files'].items())
 from aeris_runtime.metadata_budget import OWNERS,CLOSING_OWNERS,CAP,LIMITS
 from aeris_runtime.storage_profile import GUARDIAN_NORMAL_KIB,AUDIT_WINDOW,CONSOLE_WINDOW,AUDIT_PERMITS,MEMBER_LOGICAL_CAP,MAX_BATCH_ROWS,COALESCE_NS
 assert sum(GUARDIAN_NORMAL_KIB.values())==1472 and AUDIT_WINDOW==98304 and CONSOLE_WINDOW==528384 and AUDIT_PERMITS==64 and MAX_BATCH_ROWS==8 and COALESCE_NS==250000000 and CAP==105906176 and LIMITS['guardianRows']==4200
 assert MEMBER_LOGICAL_CAP['console.txt']==512000 and MEMBER_LOGICAL_CAP['health-audit.bin']==2080768
 assert OWNERS['guardian']==3145728 and OWNERS['child_output']==4194304 and OWNERS['monitor']==3145728 and OWNERS['lifecycle']==8388608
 # Reader stayed byte-identical, and decodes every committed member from test ledgers.
 decoded=[]
 for path in sorted((AREA/'evidence').glob('*/metadata-ledger.json')):
  state=json.loads(path.read_bytes());pack=path.parent/'normal-evidence.pack';count=0
  for name,ref in state.get('logicalMemberRefs',{}).items():
   raw=read_reference(pack,ref,require_sealed=ref['memberSealed']and not ref['failureOnly']);assert len(raw)==ref['logicalBytes']and hashlib.sha256(raw).hexdigest()==ref['logicalSHA256'];count+=1
  decoded.append({'case':path.parent.name,'committedMembersDecoded':count})
verify=json.loads((AREA/'verify.json').read_bytes());assert verify['status']=='PASS_SOURCE_PRODUCER_MOCK'and len(verify['cases'])==9 and all(r['conservationVerified']for r in verify['cases'])
a=json.loads((AREA/'admission-source.json').read_bytes());assert a['feasibility']['capacityAdmitted']and a['feasibility']['guardianNetMarginBytes']==44800 and a['authorityIssued']is False
for name,r in a['sourceOverlay'].items():assert sha(AREA/name)==r['sha256']
draft=json.loads((AREA/'draft-manifest-check.json').read_bytes());assert draft['status'].startswith('PASS')and draft['changedEntries']==32 and draft['artifactFits']is False and draft['candidateWritten']is False
assert not any((REPO/'evidence/betarc01'/slot).exists()for _,slot,_ in release['roles'])
scratch=[str(p)for p in REPO.glob('.gb05-*')];assert not scratch
value={'status':'SOURCE_MOCK_AND_GUARDIAN_FEASIBILITY_PASS_EXECUTION_NOT_ADMITTED','source':overlay,'oldTopLevelConstantsPreservedExceptExplicitFundingProfileAndProducerCatalogue':preserved,'historicalExpected':len(expected),'historicalMissing':missing,'historicalChanged':changed,'C4ReleaseTupleUnchanged':True,'oldFailureLogsUnchanged':True,'predecessorProofFilesMatched':len(p['files']),'failedQuarantineCount':14,'failedQuarantineBytes':2285824,'refundedBytes':0,'retainedMockReplay':decoded,'mockCasesPassed':9,'guardianRegularRequiredBytes':1556480,'guardianRegularAvailableBytes':1601280,'guardianMarginBytes':44800,'artifactFreeForNewCandidateBytes':0,'minimumNewZIPAllocatedBytes':draft['minimumZIPAllocationBytes'],'capsRaised':False,'timingGuardsChanged':False,'codecChanged':False,'consoleOrAuditLimitsLowered':False,'candidateWritten':False,'actorAuthorityIssued':False,'AndroidSITL':'NOT_CHECKED','ENDUREHistoryModified':False,'temporaryDirectoriesRemaining':scratch,'reviewIndependent':False}
dump('integrity.json',value);dump('completion.json',{**value,'report':'planning/guardian-budget05/COMPLETION.md'})
print(json.dumps({k:value[k]for k in ('status','historicalExpected','mockCasesPassed','guardianMarginBytes','artifactFreeForNewCandidateBytes','candidateWritten','AndroidSITL')}))
