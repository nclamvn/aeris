"""Capture reproducible mock/regression checks; admission cannot become acceptance."""
from pathlib import Path
import datetime,hashlib,json,os,re,shutil,subprocess,sys
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;E=ROOT/'evidence/betasimrc02'
def main():
 if shutil.disk_usage(ROOT).free<10*2**30+64*2**20:raise SystemExit('MOCK_DISK_RESERVE_FLOOR')
 n=1
 while(E/f'verification{n:02d}').exists():n+=1
 out=E/f'verification{n:02d}';out.mkdir();checks={}
 commands={
  'runtimeIntegration':[sys.executable,'-B','-m','unittest','planning.betasimrc02.test_runtime','-v'],
  'freshArchiveOriginalReceiver':[sys.executable,'-B','-m','unittest','planning.betasimrc02.test_archive','-v'],
  'faultRolesAndColdMaintenance':[sys.executable,'-B','-m','unittest','planning.betasimrc02.test_fault_roles','-v'],
  'pythonSourceClosure':[sys.executable,'-B','-m','unittest','planning.betasimrc02.test_source_closure','-v'],
  'codeMockPackageHoldAndNativeSource':[sys.executable,'-B','-m','unittest','planning.betasimrc02.test_package_hold','-v'],
  'existingStrictUsedArchive':[sys.executable,'-B','planning/betarc01/archive/test_archive_rc01.py'],
  'existingSignedUsedArchive':['node','planning/betarc01/archive/test_used_crypto.mjs'],
  'actualPublicCorpusServer':['node','--test','--test-reporter=tap','planning/betasimrc02/corpus.test.mjs'],
  'previousContractAndOriginalReplay':[sys.executable,'-B','-m','unittest','planning.betasimrc01.test_control','planning.betasimrc01.test_genesis','-v'],
  'actualProductWithMockProviders':['node','--test','--test-reporter=tap','planning/betaandroid01/terminal.test.mjs','planning/betaandroid01/session.test.mjs'],
  'freshRunnerFaults':[sys.executable,'-B','-m','unittest','discover','-s','planning/betarc01/fresh-registry17','-p','test_*.py','-v'],
  'readOnlyAdmission':[sys.executable,'-B','planning/betasimrc02/admission.py']}
 for name,argv in commands.items():
  try:p=subprocess.run(argv,cwd=ROOT,capture_output=True,timeout=60,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'});code,stdout,stderr=p.returncode,p.stdout,p.stderr
  except subprocess.TimeoutExpired as error:code,stdout,stderr=None,error.stdout or b'',error.stderr or b''
  for suffix,raw in(('stdout',stdout),('stderr',stderr)):
   with(out/f'{name}-{suffix}.bin').open('xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
  row={'argv':argv,'exit':code,'stdoutSHA256':hashlib.sha256(stdout).hexdigest(),'stderrSHA256':hashlib.sha256(stderr).hexdigest()}
  m=re.search(rb'Ran (\d+) tests?',stderr)or re.search(rb'# tests (\d+)',stdout)
  row['scenarios']=int(m[1])if m else 0
  if name=='readOnlyAdmission'and code==0:row['admission']=json.loads(stdout)
  checks[name]=row;print(json.dumps({'check':name,'exit':code,'scenarios':row['scenarios']}),flush=True)
 v={'format':'aeris-rc02-integration-self-verification','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
  'checks':checks,'codeMockStatus':'PASS'if all(x['exit']==0 for x in checks.values())else'FAIL',
  'uniqueScenarioCount':sum(x['scenarios']for x in checks.values()),'overallStatus':'NOT_READY_ANDROID_SITL_NOT_RUN',
  'independentReviewer':False,'actualAndroid':False,'actualSITL':False,
  'newProfileCreated':(ROOT/'.local/betaintegrated01/betasimrc02').exists(),
  'temporaryDirectoriesRemaining':[str(p)for p in HERE.glob('codex-tmp-*')],
  'coverageLimits':['20 metadata transactions use small mock payloads; not full video retention capacity.',
   'Fresh archive executor is component-mocked, not qualified on actual Android or current original signed flight sources.',
   'G3 expected-interruption closure, unknown native producer continuation and fresh new-AP observation are not integrated; G4 is blocked.',
   'Signed-used test script reports its own internal cases; framework counts are recorded separately, never added as flights.',
   'No new candidate selected or production signature.']}
 with(out/'report.json').open('x')as f:json.dump(v,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({'report':str((out/'report.json').relative_to(ROOT)),'codeMockStatus':v['codeMockStatus'],'scenarios':v['uniqueScenarioCount'],'overallStatus':v['overallStatus']}))
 return 0 if v['codeMockStatus']=='PASS'else 1
if __name__=='__main__':raise SystemExit(main())
