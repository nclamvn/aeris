"""Read-only post-restoration audit. No build, signing, Android or AP launch."""
from pathlib import Path
from types import SimpleNamespace
import datetime,hashlib,json,os,stat,subprocess,sys,time

ROOT=Path(__file__).resolve().parents[2]
EV=ROOT/'evidence/betaandroid01'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def run(argv,timeout=30):
 env={k:v for k,v in os.environ.items()if k not in('JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','_JAVA_OPTIONS')}
 env['PYTHONDONTWRITEBYTECODE']='1'
 env['JAVA_HOME']='/opt/homebrew/opt/openjdk/libexec/openjdk.jdk/Contents/Home'
 p=subprocess.run([str(x)for x in argv],cwd=ROOT,env=env,capture_output=True,text=True,timeout=timeout)
 return{'argv':[str(x)for x in argv],'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
def main():
 sys.path[:0]=[str(ROOT/'planning/betarc01/active/source'),str(ROOT),str(ROOT/'planning/betarc01/fresh-registry17')]
 os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
 from aeris_runtime.candidate import allocated_artifact_union,artifact_roots,OLD15_MEMBERS,OLD15_ARTIFACTS,load
 from guarded_transport import verify_selected_receiver
 report={'format':'aeris-artifact31-post-restoration-verification','version':1,
  'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'EXACT_RESTORE_INTEGRITY_SIGNATURES_AND_ADMISSION_SCREEN',
  'AndroidStarted':False,'SITLStarted':False,'newSignature':False,'guardChanged':False}
 receipt=json.loads((EV/'artifact31-restoration-final01.json').read_bytes())
 report['restoredPaths']=[]
 for row in receipt['rows']:
  p=ROOT/row['target'];ok=p.is_file()and not p.is_symlink()and sha(p.read_bytes())==row['sha256']
  report['restoredPaths'].append({'path':row['target'],'expectedSHA256':row['sha256'],'matched':ok})
 report['all31SHA256Verified']=len(report['restoredPaths'])==31 and all(x['matched']for x in report['restoredPaths'])
 pins=json.loads((ROOT/'planning/betarc01/active/source/aeris_runtime/assets/pipeline-writer-pins.json').read_bytes())['productInputClosure']['pins']
 source_bad=[n for n,h in pins.items()if not(ROOT/n).is_file()or(ROOT/n).is_symlink()or sha((ROOT/n).read_bytes())!=h]
 report['sourceClosure']={'total':len(pins),'matched':len(pins)-len(source_bad),'issues':source_bad}
 cache={};checked=0;issues=[];count=0
 def digest(p):
  s=p.stat();key=(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)
  if key not in cache:cache[key]=sha(p.read_bytes())
  return cache[key]
 for pool in artifact_roots(ROOT/'evidence/nativejournal17/candidates'):
  if not pool.exists():continue
  for p in pool.rglob('candidate.json'):
   v=json.loads(p.read_bytes());count+=1
   for field,base in [('sourceSHA256',p.parent/'source'),('externalFrozenSHA256',ROOT),('retainedObjects',p.parent)]:
    values=v.get(field)
    if not isinstance(values,dict):continue
    for name,h in values.items():
     if not isinstance(h,str)or len(h)!=64:continue
     q=base/name;checked+=1
     if not q.is_file()or q.is_symlink()or digest(q)!=h:issues.append({'path':str(q.relative_to(ROOT)),'manifest':str(p.relative_to(ROOT))})
 report['allPoolManifestReferences']={'manifests':count,'referencesChecked':checked,'issues':issues}
 report['old15MissingMembers']=[n for n in OLD15_MEMBERS if not(ROOT/OLD15_ARTIFACTS/n).exists()]
 report['allocatedArtifactBytes']=allocated_artifact_union(ROOT/'evidence/nativejournal17/candidates')
 report['signatures']=[]
 receipts=[ROOT/'evidence/runtime-transport15/native/build-01.json',ROOT/'evidence/runtime-transport15/native/build-02.json',
  ROOT/'evidence/nativejournal17/candidates/418e0c1edd044433e8fc63f6d2bd64b22bcfc423740fdeeeefed52e353a27110/native-build-receipt.json']
 for p in receipts:
  v=json.loads(p.read_bytes());apk=ROOT/v['apk'];result=run(['/opt/homebrew/share/android-commandlinetools/build-tools/36.0.0/apksigner','verify','--verbose','--print-certs',apk])
  verified=result['exit']==0 and 'Signer #1 certificate SHA-256 digest: '+v['certificateSHA256']in result['stdout']and sha(apk.read_bytes())==v['sha256']
  report['signatures'].append({'receipt':str(p.relative_to(ROOT)),'receiptSHA256':sha(p.read_bytes()),'expectedCertificateSHA256':v['certificateSHA256'],'verified':verified,**result})
 report['resourcePreflight']=run([sys.executable,'-B',ROOT/'planning/betarc01/fresh-install-preflight.py'])
 try:report['resourceScreen']=json.loads(report['resourcePreflight']['stdout'])
 except ValueError:report['resourceScreen']=None
 # Deliberately call the original selected-receiver gate on the reference.
 # A valid old signature/resource screen cannot select the staged fresh APK.
 baseline='418e0c1edd044433e8fc63f6d2bd64b22bcfc423740fdeeeefed52e353a27110'
 manifest=load(ROOT/'evidence/nativejournal17/candidates'/baseline,baseline)
 try:
  verify_selected_receiver(SimpleNamespace(repo=ROOT,manifest=manifest))
  report['freshSelectedReceiverGate']={'status':'PASS'}
 except (ValueError,KeyError)as error:report['freshSelectedReceiverGate']={'status':'BLOCKED','reason':str(error)}
 report['freshAVDExists']=(ROOT/'.local/betaintegrated01/fresh-registry17/avd/aeris-beta-m1.avd').exists()
 report['recoveryStatus']='PASS'if(report['all31SHA256Verified']and not source_bad and not issues
  and not report['old15MissingMembers']and all(x['verified']for x in report['signatures']))else'FAIL'
 report['runtimeAdmission']='NOT_ADMITTED' # This tool is read-only and creates no owner, selection or AVD.
 report['evidenceSHA256']={n:sha((EV/n).read_bytes())for n in('artifact31-restoration-final01.json','artifact31-sharing01.json')}
 n=1
 while(EV/f'artifact31-verification{n:02d}.json').exists():n+=1
 out=EV/f'artifact31-verification{n:02d}.json'
 with out.open('x')as f:json.dump(report,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({'report':str(out.relative_to(ROOT)),'recoveryStatus':report['recoveryStatus'],
  'restored':len(report['restoredPaths']),'sourceClosure':report['sourceClosure'],
  'allPoolManifestReferences':report['allPoolManifestReferences'],'allocatedArtifactBytes':report['allocatedArtifactBytes'],
  'signatureChecksPassed':sum(x['verified']for x in report['signatures']),
  'resourceScreenStatus':(report['resourceScreen']or{}).get('status'),'freshSelectedReceiverGate':report['freshSelectedReceiverGate'],
  'freshAVDExists':report['freshAVDExists'],'runtimeAdmission':report['runtimeAdmission']}))
 return 0 if report['recoveryStatus']=='PASS'else 1
if __name__=='__main__':raise SystemExit(main())
