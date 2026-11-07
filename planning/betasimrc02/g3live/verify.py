"""Bounded code/mock verification; never starts Android, SITL or helper builds."""
from pathlib import Path
import datetime,hashlib,json,os,re,shutil,subprocess,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
E=ROOT/'evidence/betasim-g3-live'
def main():
 if shutil.disk_usage(ROOT).free<10*2**30+64*2**20:raise SystemExit('MOCK_DISK_RESERVE_FLOOR')
 n=1
 while(E/f'verification{n:02d}').exists():n+=1
 out=E/f'verification{n:02d}';out.mkdir();checks={}
 modules={
  'profilePreparationDefinition':'planning.betasimrc02.g3live.test_profile_prepare',
  'newArtifactClassification':'planning.betasimrc02.g3live.test_charged_artifacts',
  'clockHostGuest':'planning.betasimrc02.g3live.test_clock',
  'rootExecutionHold':'planning.betasimrc02.g3live.test_root',
  'roleBudgetAndGuardContract':'planning.betasimrc02.g3live.test_contract',
  'nativeProducerRecovery':'planning.betasimrc02.g3live.native.test_native',
  'joinedG3Lifecycle':'planning.betasimrc02.g3live.test_lifecycle',
  'priorRuntime':'planning.betasimrc02.test_runtime',
  'priorArchive':'planning.betasimrc02.test_archive',
  'priorRoles':'planning.betasimrc02.test_fault_roles',
  'priorSourceClosure':'planning.betasimrc02.test_source_closure',
  'priorPackageHold':'planning.betasimrc02.test_package_hold',
  'priorControlGenesis':'planning.betasimrc01.test_control',
  'priorGenesis':'planning.betasimrc01.test_genesis'}
 commands={name:[sys.executable,'-B','-m','unittest',module,'-v']for name,module in modules.items()}
 commands.update({
  'priorStrictArchive':[sys.executable,'-B','planning/betarc01/archive/test_archive_rc01.py'],
  'priorSignedArchive':['node','planning/betarc01/archive/test_used_crypto.mjs'],
  'priorCorpus':['node','--test','--test-reporter=tap','planning/betasimrc02/corpus.test.mjs'],
  'priorProductMock':['node','--test','--test-reporter=tap','planning/betaandroid01/terminal.test.mjs','planning/betaandroid01/session.test.mjs'],
  'priorFreshRunner':[sys.executable,'-B','-m','unittest','discover','-s','planning/betarc01/fresh-registry17','-p','test_*.py','-v'],
  'nativeHelperSourceInspection':[sys.executable,'-B','planning/betasimrc02/g3live/native/build_helper.py'],
  'readOnlyAdmission':[sys.executable,'-B','planning/betasimrc02/g3live/admission.py']})
 for name,argv in commands.items():
  start=datetime.datetime.now(datetime.timezone.utc)
  try:
   p=subprocess.run(argv,cwd=ROOT,capture_output=True,timeout=60,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
   code,stdout,stderr=p.returncode,p.stdout,p.stderr
  except subprocess.TimeoutExpired as error:code,stdout,stderr=None,error.stdout or b'',error.stderr or b''
  for suffix,raw in(('stdout',stdout),('stderr',stderr)):
   with(out/f'{name}-{suffix}.bin').open('xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
  m=re.search(rb'Ran (\d+) tests?',stderr)or re.search(rb'# tests (\d+)',stdout)
  row={'argv':argv,'exit':code,'startedAtUTC':start.isoformat(),
   'durationSeconds':(datetime.datetime.now(datetime.timezone.utc)-start).total_seconds(),
   'stdoutSHA256':hashlib.sha256(stdout).hexdigest(),'stderrSHA256':hashlib.sha256(stderr).hexdigest(),
   'frameworkTestCount':int(m[1])if m else 0}
  checks[name]=row;print(json.dumps({'check':name,'exit':code,'tests':row['frameworkTestCount']}),flush=True)
 result={'format':'aeris-g3-code-mock-verification','checks':checks,
  'status':'PASS'if all(v['exit']==0 for v in checks.values())else'FAIL',
  'frameworkTestCount':sum(v['frameworkTestCount']for v in checks.values()),
  'actualAndroid':False,'actualSITL':False,'APKOrHelperBuiltByThisVerifier':False,'helperBuildSeparateFromThisVerification':'evidence/betasim-g3-live/helper-build01-result.json',
  'overallProductStatus':'NOT_READY_LIVE_G3_NOT_RUN',
  'temporaryDirectoriesRemaining':[str(p.relative_to(ROOT))for p in HERE.rglob('codex-tmp-*')],
  'limits':['Synthetic original-format fixtures exercise real parsers and cold verifiers, not actual OS scheduling or fault effects.',
   'Mock actor/transport closure is not native lock, SDK exit or flight acceptance on a device.',
   'This verifier performs no compilation, APK build/signature, fresh AVD or Android/SITL run; separate helper compiler receipts are not Android qualification.',
   'Read-only admission forecasts and source gates do not authorize execution or constitute beta acceptance.']}
 with(out/'report.json').open('x')as f:json.dump(result,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({'report':str((out/'report.json').relative_to(ROOT)),'status':result['status'],'tests':result['frameworkTestCount']}))
 return 0 if result['status']=='PASS'else 1
if __name__=='__main__':raise SystemExit(main())
