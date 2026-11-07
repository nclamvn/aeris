"""Independent synthetic original-byte native verifier attacks; no Android IO."""
from pathlib import Path
import copy,hashlib,json,os,sys,tempfile,time
ROOT=Path(__file__).resolve().parents[3]; SRC=ROOT/'planning/betasimrc02/g3/runtime/source'
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.path[:0]=[str(SRC),str(ROOT)]
from aeris_runtime import g3_native as n
from planning.betasimrc02.g3.native.fixtures import fixture,verify,tar
QA=Path(__file__).parent
paths=[SRC/'aeris_runtime/g3_native.py',SRC/'aeris_runtime/g3_device.py',ROOT/'planning/betasimrc02/g3/native/AndroidG3Native.java']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
before={str(p.relative_to(ROOT)):sha(p)for p in paths}; results=[]
with tempfile.TemporaryDirectory(prefix='codex-tmp-g3-native-independent-20261107-',dir=QA)as td:
 td=Path(td)
 def check(name,mutate=None,accepted=False,**kwargs):
  f=fixture(td/name,**kwargs)
  if mutate:mutate(f)
  try:r=verify(f);ok=True;err=None
  except (ValueError,KeyError,TypeError)as e:ok=False;err=str(e)
  results.append({'name':name,'expectedAccepted':accepted,'actualAccepted':ok,'pass':ok==accepted,'error':err})
 def badremote(f):
  name=f.capture['guest']+'/native-g3.jar'
  f.capture['remoteHashRefs']['helper']=f.command(['shell','echo',json.loads(Path(f.capture['helperBuildRef']['path']).read_bytes())['binarySHA256']],f'{json.loads(Path(f.capture['helperBuildRef']['path']).read_bytes())['binarySHA256']}  {name}\n'.encode(),start=35)
 def latehash(f):
  name=f.capture['guest']+'/native-g3.jar'
  f.capture['remoteHashRefs']['helper']=f.command(['shell','sha256sum',name],f'{json.loads(Path(f.capture['helperBuildRef']['path']).read_bytes())['binarySHA256']}  {name}\n'.encode(),start=1000)
 def missing(f):f.capture['remoteHashRefs'].pop('plan')
 def planfalse(f):
  p=Path(f.capture['planRef']['path']);o=json.loads(p.read_bytes());o['authorityRestorable']=True;p.write_bytes(n.encoded(o));f.capture['planRef']=n.file_ref(p,f.root);f.capture['planSHA256']=n.sha(p.read_bytes())
 def reserveonly(f):
  files=copy.deepcopy(f.after_files);base=f.before_files[n.INDEX];files[n.INDEX]=base+files[n.INDEX][len(base):].splitlines(keepends=True)[0];f.capture['after']=tar(f.root/'partial-only.tar',files)
 def changedopen(f):
  files=copy.deepcopy(f.after_files);files['files/product-input01/'+f.binding['generation']+'.aj02']+=b'X';f.capture['after']=tar(f.root/'changed-open.tar',files)
 def missingold(f):
  files=copy.deepcopy(f.after_files);files.pop('files/product-input01/'+'5'*32+'.aj02');f.capture['after']=tar(f.root/'missing-old.tar',files)
 check('positive-empty-original-native-commit',accepted=True)
 check('positive-used-original-preserved',accepted=True,used=True,recover=False)
 check('echo-correct-hash-text-is-not-sha-command',badremote)
 check('hash-after-identity-is-not-preidentity',latehash)
 check('missing-plan-original-hash',missing)
 check('self-authored-plan-authority-restorable',planfalse)
 check('reserve-is-not-recovery-commit',reserveonly)
 check('unknown-open-cannot-append',changedopen,recover=False)
 check('prior-generation-cannot-disappear',missingold,multiple=True)
 check('capture-context-rebound',lambda f:f.capture.update(context={'run':'foreign'}))
 check('old-snapshot-source-rebound',lambda f:f.capture['binding'].update(nativeSourceSHA256='f'*64))
 check('host-summary-true-does-not-recover-used',lambda f:f.capture.update(nativeRecoveryCommitted=True),used=True,recover=True)
report={'format':'aeris-g3-independent-native-review','version':1,'provenance':'SYNTHETIC_ORIGINAL_FORMAT_NO_ANDROID_HELPER_BUILD_OR_ACTOR','verifierPatched':False,'tests':results,'count':len(results),'passed':sum(q['pass']for q in results),'sourceBefore':before,'sourceAfter':{str(p.relative_to(ROOT)):sha(p)for p in paths},'scratchRemoved':not Path(td).exists(),'flightAcceptance':False}
report['status']='PASS'if all(q['pass']for q in results)and report['sourceBefore']==report['sourceAfter']else'FAIL'
p=QA/'native-independent-review.json';p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'passed':report['passed'],'count':report['count'],'report':str(p)}))
