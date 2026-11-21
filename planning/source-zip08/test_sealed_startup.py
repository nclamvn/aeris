"""Actual Guardian run/admission/cleanup with explicit SDK/power/clock seams."""
import hashlib,json,os,subprocess,sys,time
from pathlib import Path
from contextlib import ExitStack
from tempfile import TemporaryDirectory
from unittest.mock import patch
from sealed_selection import AREA,REPO,selection

class MockStopAtSDKSpawn(RuntimeError):pass
class Trace:
 def snapshot(self):return {'mockOnly':True}
class Health:
 def __init__(self,*a,**kw):self.disk=None;self.power_trace=Trace();self.audit=type('Audit',(),{'trace':Trace()})();self.failure=None;self.inventory_fault=None
 def start(self):return {'actualPrime':{'mockOnly':True},'power':{'AC':True,'batteryPercent':100,'mockOnly':True}}
 def barrier(self):return {'mockOnly':True}
 def check(self):return None
 def quiesce_failure(self,error):return {'mockOnly':True,'failureOnly':True}
 def drain_failure(self,error):return {'mockOnly':True,'durablyDrained':False,'failureOnly':True}
class Campaign:
 def __init__(self,*a,**kw):self.deadline_ns=time.monotonic_ns()+180_000_000_000
 def check(self):return None
class Socket:
 def __enter__(self):return self
 def __exit__(self,*a):pass
 def bind(self,*a):pass

def worker(case,root):
 with ExitStack()as st:
  st.enter_context(selection())
  from aeris_runtime import metadata_budget as mb,metadata_campaign as mc,emulator as em,host_health as hh
  from aeris_runtime.member_pack import read_reference
  st.enter_context(patch.object(mb.MetadataBudget,'source_identity',lambda self:'1'*64));st.enter_context(patch.object(mc,'metadata_root',lambda:root.parent/'release'))
  st.enter_context(patch.object(mb.MetadataBudget,'require_real_actor',lambda self:None))
  budget=mb.MetadataBudget.attach(root/'metadata-budget',allow_mock=True)
  for obj,name,value in((em,'Campaign',Campaign),(em,'prepare_adb_server',lambda *a,**kw:{'mockOnly':True}),(em,'_query',lambda *a,**kw:''),(hh,'HostHealth',Health)):
   st.enter_context(patch.object(obj,name,value))
  st.enter_context(patch.object(em.socket,'socket',lambda *a,**kw:Socket()))
  sdk=root/'sdk';avd=root/'avd';avd.mkdir();config=avd/'config.ini';config.write_bytes(b'fixture=source-zip08\n');config.chmod(0o444)
  spec={'SDK':str(sdk),'ADB':str(sdk/'platform-tools/adb'),'AVD':str(avd),'ANDROID_USER_HOME':str(root/'android'),'argv':[str(sdk/'emulator/emulator'),'-avd','aeris-beta-m1','-port','5582'],'prerequisites':{'fixture':{'path':str(config),'sha256':hashlib.sha256(config.read_bytes()).hexdigest()}},'AVDConfigSHA256':hashlib.sha256(config.read_bytes()).hexdigest()}
  sdk_calls=[]
  def spawn(*a,**kw):sdk_calls.append(True);raise MockStopAtSDKSpawn('EXPECTED_SEAM_NO_EMULATOR')
  st.enter_context(patch.object(em.subprocess,'Popen',spawn))
  expected=hashlib.sha256(em.__loader__.get_data(em.__file__)).hexdigest()
  if case=='baseline':
   # Exact old source, same verified loader path and same startup call.
   before=(AREA/'emulator.py.before.txt').read_bytes();exec(compile(before,em.__file__,'exec',dont_inherit=True),vars(em))
   # Rebind the declared seams overwritten by module execution, no other code.
   em.Campaign=Campaign;em.prepare_adb_server=lambda *a,**kw:{'mockOnly':True};em._query=lambda *a,**kw:''
  if case=='bad-loader':st.enter_context(patch.object(em.__loader__,'get_data',lambda path:b'wrong bytes'))
  if case=='bad-predicate':st.enter_context(patch.object(em,'_caps',lambda value:None))
  rc=em.run(spec,root/'guardian',root/'clock',lambda:{'metadataBytes':0},seconds=180,budget=budget)
  assert rc==1
  state=budget.snapshot();ref=state.get('logicalMemberRefs',{}).get('admission.json')
  if case=='patched':
   assert len(sdk_calls)==1 and ref
   row=json.loads(read_reference(root/'guardian/normal-evidence.pack',ref,require_sealed=True));assert row['sourceSHA256']==expected
   timing=state['logicalMemberRefs']['phase-timing.json'];value=json.loads(read_reference(root/'guardian/normal-evidence.pack',timing,require_sealed=False));assert value['guardianSourceSHA256']==expected
  else:assert not sdk_calls and ref is None
  assert state['phase']=='FAILURE_DRAIN'and state['closed']is False
  result={'case':case,'pass':True,'status':'STARTUP_ADMISSION_AND_FAILURE_DIAGNOSTIC_SOURCE_HASH_VERIFIED'if case=='patched'else'EXPECTED_REFUSAL','admissionWritten':ref is not None,'SDKSpawnSeamReached':bool(sdk_calls),'emulatorStarted':False,'sourceSHA256':expected,'failure':state['failed'],'mockOnly':True,'guardConstantsChanged':False}
  print(json.dumps(result,sort_keys=True))

if __name__=='__main__':
 if len(sys.argv)>1 and sys.argv[1]=='--worker':sys.stdin.buffer.read(1);worker(sys.argv[2],Path(sys.argv[3]));raise SystemExit
 results=[]
 for case in('baseline','patched','bad-loader','bad-predicate'):
  with TemporaryDirectory(prefix='.source08-',dir=AREA)as tmp,ExitStack()as st:
   st.enter_context(selection())
   from aeris_runtime import metadata_budget as mb,metadata_campaign as mc
   from aeris_runtime.integrated_release import roles
   st.enter_context(patch.object(mb.MetadataBudget,'source_identity',lambda self:'1'*64))
   root=Path(tmp)/roles()['fresh-install']['slot'];root.mkdir();st.enter_context(patch.object(mc,'metadata_root',lambda:root.parent/'release'))
   budget=mb.MetadataBudget(root/'metadata-budget',inventory=lambda:{'metadataBytes':0},mock=True);assert budget.admit()['admitted']
   from aeris_runtime.diagnostic_job import DiagnosticJob
   job=DiagnosticJob(budget,root/'diagnostics/guardian-process',spawn=lambda *a,**kw:subprocess.Popen(*a,stdin=subprocess.PIPE,**kw));job.start([sys.executable,'-B',str(Path(__file__).resolve()),'--worker',case,str(root)]);job.process.stdin.write(b'1');job.process.stdin.close()
   result=job.wait(time.monotonic_ns()+25_000_000_000)
   out=AREA/'sealed-startup-evidence'/case;out.mkdir(parents=True,exist_ok=False)
   for p in root.rglob('*'):
    if p.is_file()and p.stat().st_size<2*2**20:
     dest=out/p.relative_to(root);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(p.read_bytes())
   (out/'parent-receipt.json').write_text(json.dumps(result,indent=2)+'\n');assert result['exit']==0,json.dumps(result)
   capture=result['capture']['stdout'];normal=capture['normalPrefixRef'];raw=(root/normal['path']).read_bytes()[:normal['bytes']]
   assert hashlib.sha256(raw).hexdigest()==normal['sha256']
   tail=capture.get('emergencySuffixRef')
   if tail:
    data=(root/tail['path']).read_bytes();assert len(data)==tail['bytes']and hashlib.sha256(data).hexdigest()==tail['sha256'];raw+=data
   assert hashlib.sha256(raw).hexdigest()==capture['logicalSHA256']
   rows=[json.loads(x)for x in raw.splitlines()]
   row=rows[-1];assert row['pass'];results.append(row)
 (AREA/'sealed-startup.json').write_text(json.dumps({'status':'PASS','cases':results,'realGuardianRunControlFlow':True,'mockSeams':['actor authority check for mock budget','campaign clock','power/health/ADB','SDK spawn boundary','inventory/source identity'],'emulatorStarted':False},sort_keys=True,indent=2)+'\n')
 print(json.dumps({'status':'PASS','cases':len(results)}))
