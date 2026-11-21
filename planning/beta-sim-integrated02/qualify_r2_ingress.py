"""Run all 15 actual transformed CLI inspection branches before actor authority.

An unpublished ZIP is selected using the production inspector and original six
locks. Supervisor helpers construct future argv; no registry or slot is written.
"""
from contextlib import redirect_stdout
from io import StringIO
import json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from types import ModuleType,SimpleNamespace
from seal_r2 import draft,publish,BASE_PATH,AREA,HERE,load,sha,use_selected
from supervisor_r2_build import produce

class Inspected(Exception):pass

def main():
 base,_,source,policy_raw,raw=draft()
 with TemporaryDirectory(prefix='.ingress-',dir=AREA)as temp:
  path=Path(temp)/'draft.zip';publish(path,raw);digest=sha(raw)
  data=load(path,digest,BASE_PATH,base)
  publish(HERE/'emulator-spec.json',source['emulator-spec.json'])
  namespace={'__file__':str(AREA.parents[1]/'planning/betarc01/beta-sim-integrated02-r2-supervisor.py'),'__name__':'_inspected_supervisor'}
  exec(compile(produce(digest,'runtime-r2'),namespace['__file__'],'exec'),namespace)
  original_launcher=namespace['launcher']
  namespace['launcher']=SimpleNamespace(BUNDLE=path,BASE_PATH=BASE_PATH,BASE=BASE_PATH.name)
  policy=ModuleType('draft_policy');exec(compile(policy_raw,'<draft policy>','exec'),vars(policy))
  checked=[]
  with use_selected(path,data[1]):
   from aeris_runtime.admission_supervisor import inspect
   from aeris_runtime.integrated_release import roles,config
   from aeris_runtime.runtime_zip import inspect_driver
   from aeris_runtime.launch_namespace import retained_campaigns
   def preflight(role):
    rows=roles();spec=AREA.parents[1]/config()['profileSpec']
    # The actual driver validates this source-held file against selected bytes.
    # It is a draft spec only, in the new isolated, actor-free namespace.
    publish(spec,source['emulator-spec.json'])
    args=SimpleNamespace(image=None,gate_proof=[])
    for name,row in rows.items():
     inputs=namespace['role_inputs'](name,base,args,dispatchable=False)
     argv=namespace['driver_args'](name,row,spec,inputs)
     with redirect_stdout(StringIO())as out:receipt=inspect_driver(name,path,digest,argv)
     result=json.loads(out.getvalue())
     assert result['status']=='DRIVER_ARTIFACT_PATHS_VERIFIED',result
     assert result['slot']==row['slot'] and result['actorsStarted']is False and result['slotCreated']is False
     checked.append({'role':name,'slot':row['slot'],'programSHA256':receipt['programSHA256'],'result':result})
    raise Inspected
   allocated=data[3]+sum((HERE/n).stat().st_blocks*512 for n in('launcher.py','polygon_capsule.py'))+sum(row['artifactBytes']for row in retained_campaigns())
   try:
    result=inspect(digest,BASE_PATH,base,data[0],data[1],allocated,policy,lambda:load(path,digest,BASE_PATH,base)==data,writer_preflight=preflight,writer_consumer=lambda _:(_ for _ in()).throw(ValueError('NO_WRITER_FOR_INSPECTION')),launcher=HERE/'launcher.py',requested_role='fresh-install')
   except Inspected:pass
   else:raise ValueError('INGRESS_ADMISSION_REFUSED:'+json.dumps(result,sort_keys=True))
  result={'status':'ALL_FIFTEEN_REAL_CLI_INSPECTIONS_PASSED','candidateDraftSHA256':digest,'checked':checked,'actorsStarted':False,'registryPublished':False,'draftZIPNotSealedAcceptance':True}
  (AREA/'r2-ingress-qualification.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
  print(json.dumps({'status':result['status'],'roles':len(checked),'sha256':digest}))
if __name__=='__main__':main()
