"""Bounded host verification. Never launches Android, AP or a flight campaign."""
from pathlib import Path
import datetime,hashlib,json,os,re,shutil,subprocess,sys,tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
EVIDENCE=ROOT/'evidence/betaandroid01'
def sha(b):return hashlib.sha256(b).hexdigest()
def check_pins(pins):
 result={'total':len(pins),'matched':0,'missing':[],'drift':[]}
 for name,expected in sorted(pins.items()):
  p=ROOT/name
  if not p.exists():result['missing'].append({'path':name,'expectedSHA256':expected})
  elif p.is_symlink() or not p.is_file() or sha(p.read_bytes())!=expected:result['drift'].append(name)
  else:result['matched']+=1
 return result
def execute(argv,timeout=60,extra_env=None):
 try:
  p=subprocess.run([str(a)for a in argv],cwd=ROOT,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1',**(extra_env or{})},
   capture_output=True,text=True,timeout=timeout)
  return{'argv':[str(a)for a in argv],'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
 except subprocess.TimeoutExpired as e:
  return{'argv':[str(a)for a in argv],'exit':None,'timeoutSeconds':timeout,
   'stdout':(e.stdout or b'').decode()if isinstance(e.stdout,bytes)else e.stdout,
   'stderr':(e.stderr or b'').decode()if isinstance(e.stderr,bytes)else e.stderr}

def main():
 free=shutil.disk_usage(ROOT).free
 if free<10*2**30+288*2**20:raise SystemExit('BELOW_10GIB_FLOOR_PLUS_COMPILER_RESERVE')
 # Create only new evidence; retain every failed attempt.
 n=1
 while(EVIDENCE/f'verification{n:02d}.json').exists():n+=1
 stage=json.loads((EVIDENCE/'stage04.json').read_bytes())
 source_pins=json.loads((ROOT/'planning/betarc01/active/source/aeris_runtime/assets/pipeline-writer-pins.json').read_bytes())['productInputClosure']['pins']
 report={'format':'aeris-betaandroid01-host-verification','version':1,
  'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
  'scope':'HOST_MOCK_REPLAY_AND_ANDROID_JAVA_COMPILE_ONLY','actualAndroid':False,'actualSITL':False,
  'productionSigning':False,'stageReceiptSHA256':sha((EVIDENCE/'stage04.json').read_bytes()),
  'originalSources':check_pins(stage['originalSourcePins']),'stagedSources':check_pins(stage['stagedPins']),
  'legacyClosureBefore':check_pins(source_pins),'actualFreeBytes':free,'checks':{}}
 restoration=json.loads((EVIDENCE/'restoration01.json').read_bytes())
 report['restorationReceiptSHA256']=sha((EVIDENCE/'restoration01.json').read_bytes())
 report['restorationReceipt']=restoration
 report['checks']['node']=execute(['node','--test','--test-reporter=tap',HERE/'terminal.test.mjs',HERE/'session.test.mjs'],20)
 match=re.search(r'^# tests (\d+)$',report['checks']['node']['stdout']or'',re.M)
 report['mockScenarios']=int(match[1])if match else None
 # Compile the exact staged set, not merely the original baseline.
 jdk=Path('/opt/homebrew/opt/openjdk/libexec/openjdk.jdk/Contents/Home/bin')
 sdk=Path('/opt/homebrew/share/android-commandlinetools')
 with tempfile.TemporaryDirectory(prefix='codex-tmp-betaandroid01-20261107-',dir=HERE)as tmp:
  java=sorted((HERE/'native/src').rglob('*.java'))
  report['checks']['stagedAndroidJava']=execute([jdk/'javac','-J-Xmx256m','-source','8','-target','8','-bootclasspath',
   os.pathsep.join(map(str,[sdk/'build-tools/36.0.0/core-lambda-stubs.jar',sdk/'platforms/android-37.0/android.jar'])),
   '-d',Path(tmp)/'classes',*java])
  report['stagedJavaFiles']=len(java)
  report['checks']['freshInstallMock']=execute([sys.executable,'-B','-m','unittest','discover','-s',
   ROOT/'planning/betarc01/fresh-registry17','-p','test_*.py'],60,{'TMPDIR':tmp})
 report['compilerScratchRemoved']=True
 report['checks']['freshRegistryReplay']=execute([sys.executable,'-B',ROOT/'planning/betarc01/fresh-registry17/verify.py'])
 # This is the unchanged read-only preflight. A missing historical path is a
 # blocker, never a free-space credit or permission to bypass the old gate.
 report['checks']['unchangedPreflight']=execute([sys.executable,'-B',ROOT/'planning/betarc01/fresh-install-preflight.py'],30)
 policy=json.loads((ROOT/'planning/betarc01/active/source/aeris_runtime/assets/resource-policy.json').read_bytes())
 short=policy['cases']['180']['budget'];long=policy['cases']['760']['budget']
 extra_fresh=(6144+32-512)*2**20
 shared=short['taskHardPeakBytes']-sum(short['categories'][k]for k in('APRaw','clockJournalQuota','hostMainJournalQuota','transport'))
 lane=lambda b:sum(b['categories'][k]for k in('APRaw','clockJournalQuota','hostMainJournalQuota','transport'))
 # Conservative cap forecast, not a measured allocation or live admission.
 whole=short['floorBytes']+short['reserveBytes']+shared+extra_fresh+2*2**20+10*lane(short)+lane(long)
 report['resourceForecast']={'scope':'CONSERVATIVE_CAP_SUM_NOT_LIVE_ADMISSION',
  'sourcePolicySHA256':sha((ROOT/'planning/betarc01/active/source/aeris_runtime/assets/resource-policy.json').read_bytes()),
  'shortFreshRequiredBytes':short['requiredFreeBytes']+extra_fresh+2*2**20,
  'integratedExistingAVDRequiredBytes':long['requiredFreeBytes']+2*2**20,
  'wholeCampaignRetainedRequiredBytes':whole,
  'scenarioAllocation':{'180sCases':10,'760sCases':1},
  'artifactCapBytes':22*2**20,'metadataCapBytes':100*2**20,
  'note':'Each actual launch still requires original signature, membership, quota, power and owned-profile admission; no automatic deletion.'}
 report['legacyClosureAfter']=check_pins(source_pins)
 report['legacyClosureUnchanged']=report['legacyClosureBefore']==report['legacyClosureAfter']
 report['newCodePins']={str(p.relative_to(ROOT)):sha(p.read_bytes())for p in sorted(HERE.rglob('*'))
  if p.is_file()and '__pycache__'not in p.parts and p.suffix in('.py','.mjs','.java','.xml','.json','.md')}
 code_ok=all(report['checks'][k]['exit']==0 for k in('node','stagedAndroidJava','freshRegistryReplay','freshInstallMock'))
 pins_ok=all(not report[k]['missing']and not report[k]['drift']for k in('originalSources','stagedSources'))
 report['codeMockStatus']='PASS'if code_ok and pins_ok and report['legacyClosureUnchanged']else'FAIL'
 report['milestoneStatus']='NOT_READY'
 report['gates']={'G0':'BLOCKED_LEGACY_SOURCE_CLOSURE'if report['legacyClosureAfter']['missing']or report['legacyClosureAfter']['drift']else'BLOCKED_REFERENCE_PREFLIGHT'if report['checks']['unchangedPreflight']['exit']!=0 else'NOT_CHECKED_PACKAGING',
  'G1':'NOT_CHECKED_ANDROID_FRESH_AND_TWO_COLD_STARTS','G2':'NOT_CHECKED_ANDROID_FLIGHTS_VIDEO_PAYLOAD',
  'G3':'NOT_CHECKED_LINK_REBOOT_SAF_RECEIVER','G4':'NOT_CHECKED_SINGLE_BUILD_600_SECONDS'}
 path=EVIDENCE/f'verification{n:02d}.json'
 with path.open('x')as out:json.dump(report,out,ensure_ascii=False,indent=2);out.write('\n');out.flush();os.fsync(out.fileno())
 print(json.dumps({'report':str(path.relative_to(ROOT)),'codeMockStatus':report['codeMockStatus'],
  'mockScenarios':report['mockScenarios'],'stagedJavaFiles':report['stagedJavaFiles'],
  'missingLegacy':len(report['legacyClosureAfter']['missing']),'legacyDrift':report['legacyClosureAfter']['drift'],
  'unchangedPreflightExit':report['checks']['unchangedPreflight']['exit'],
  'milestoneStatus':report['milestoneStatus'],'resourceForecast':report['resourceForecast']}))
 return 0 if report['codeMockStatus']=='PASS'else 1
if __name__=='__main__':raise SystemExit(main())
