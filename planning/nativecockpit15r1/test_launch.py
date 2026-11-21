"""Real preparation CLI and adversarial manifest/argument refusal, no actors."""
import contextlib,importlib.util,io,json,subprocess,sys,tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1];checks=[]
sp=importlib.util.spec_from_file_location('prepared_native_launch',AREA/'launch.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
root=REPO/'evidence/betarc01/release-runtime-nativecockpit15r1';assert not root.exists()
result=m.inspect_product();assert result['nextRole']=='fresh-install'and result['fullAdmissionPerformed']is False and result['emulatorStartedByInspect']is False
assert not root.exists()and not(REPO/'evidence/betarc01/m6501').exists();checks.append('actual_new_namespace_inspection_no_mkdir_no_actor')
with tempfile.TemporaryDirectory(prefix='.launch-',dir=AREA)as tmp:
 t=Path(tmp);manifest=json.loads((AREA/'product-manifest.json').read_text());name=next(iter(manifest['files']));manifest['files'][name]['sha256']='0'*64;(t/'product-manifest.json').write_text(json.dumps(manifest));(t/'release-lock.json').write_bytes((AREA/'release-lock.json').read_bytes())
 with patch.object(m,'AREA',t):
  try:m.inspect_product()
  except ValueError as e:assert str(e).startswith('PRODUCT_EXACT_FILE_SHA:')
  else:raise AssertionError('modified product identity accepted')
checks.append('corrupt_exact_source_file_sha_refused_before_runtime')
for flags in (['--inspect','--execute-next'],['--inspect','--image','sha256:'+'0'*64],['--role','integrated']):
 r=subprocess.run([sys.executable,'-B',str(AREA/'launch.py'),*flags],cwd=REPO,capture_output=True,text=True,timeout=10);assert r.returncode==2 and r.stdout==''
 checks.append('argument_refusal_'+flags[0]+'_'+flags[-1][:20])
with patch.object(sys,'argv',[str(AREA/'launch.py'),'--execute-next']),patch.object(m.shutil,'disk_usage',return_value=SimpleNamespace(free=0)),patch.object(m.subprocess,'run',side_effect=AssertionError('NO_CHILD_ALLOWED_BEFORE_DISK_PRECHECK')),contextlib.redirect_stdout(io.StringIO()):
 try:m.main()
 except SystemExit as e:assert str(e)=='DISK_PRECHECK_REFUSED_NO_ACTORS_OR_NEW_RECEIPTS'
 else:raise AssertionError('insufficient disk did not refuse')
assert not root.exists()and not(AREA/'admission.stdout').exists()and not(AREA/'fresh-install-execute.json').exists();checks.append('simulated_zero_free_execute_request_refused_before_child_or_receipts')
report={'status':'PASS_PREPARATION_LAUNCH_BOUNDARIES_NOT_ANDROID_ACCEPTANCE','checks':checks,'passed':len(checks),'runtimeRolesExecuted':0,'AndroidStarted':False,'APStarted':False,'sourceRootCreated':False,'scratchRemoved':not t.exists()};(AREA/'launch-mock.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
