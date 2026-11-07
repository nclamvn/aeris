"""Source-held single-role entry for the integrated release; no automatic retry."""
from pathlib import Path
import argparse,hashlib,json,os,runpy,sys
P=Path(__file__).resolve();ROOT=P.parents[3]
CODE_MOCK_HOLD_LABEL='betasim-rc02-code-mock-hold'
def main():
 identity={'--candidate','--candidate-sha','--role','--execute-authorization','--execute-authorization-sha','--inspect'};seen=set()
 for arg in sys.argv[1:]:
  key=arg.split('=')[0]
  if key in identity:
   if key in seen:raise SystemExit('RC02_DUPLICATE_IDENTITY_ARGUMENT')
   seen.add(key)
 p=argparse.ArgumentParser(allow_abbrev=False)
 for k in('candidate','candidate-sha','role'):p.add_argument('--'+k,required=True)
 p.add_argument('--inspect',action='store_true');p.add_argument('--execute-authorization');p.add_argument('--execute-authorization-sha')
 a,rest=p.parse_known_args();selected=Path(a.candidate).absolute()
 os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT),AERIS_CANDIDATE_DIR=str(selected),AERIS_CANDIDATE_SHA256=a.candidate_sha,PYTHONDONTWRITEBYTECODE='1')
 sys.dont_write_bytecode=True
 sys.path[:0]=[str(selected/'source'),str(ROOT)]
 from aeris_runtime.candidate import load
 from aeris_runtime.entry import module_origin_receipt
 from aeris_runtime.product_inputs import validate
 from aeris_runtime.release_plan_h13 import role,plan,require_execution
 from aeris_runtime.integrated_release import need,config
 m=load(selected,a.candidate_sha);module_origin_receipt(selected);graph=validate(m['productInputClosure']);r=role(a.role)
 need(graph['pins'].get(str(P.relative_to(ROOT)))==hashlib.sha256(P.read_bytes()).hexdigest(),'SOURCE_HELD_ROOT')
 forbidden={'--candidate','--candidate-sha','--role','--slot','--campaign-slot','--run','--seconds','--remaining-generations','--scenario','--spec'}
 need(not any(x.split('=')[0]in forbidden for x in rest),'NO_IDENTITY_OR_ROLE_OVERRIDE')
 # An engineering handoff is not an executable qualification candidate. The
 # held manifest label is covered by candidate SHA, never supplied by the CLI.
 # Refuse before even host admission/authorization; inspect stays read-only.
 hold=m.get('label')==CODE_MOCK_HOLD_LABEL
 if hold and not a.inspect:raise SystemExit('CODE_MOCK_PACKAGE_NOT_RUNTIME_QUALIFIED_NO_ACTORS')
 from planning.betasimrc02.admission import assess
 q=assess()
 if a.inspect or not q['diskWholeAdmitted']or not q['artifactWholeAdmitted']or not q['metadataSourceInventoryAdmitted']:
  print(json.dumps({'role':a.role,'planned':r,'admission':q,'actorsStarted':False,
   'executionHold':CODE_MOCK_HOLD_LABEL if hold else None}))
  if not a.inspect:raise SystemExit('WHOLE_RELEASE_ADMISSION_REFUSED_NO_SLOT')
  return
 require_execution(a.role,a.candidate_sha,a.execute_authorization,a.execute_authorization_sha)
 os.environ['AERIS_H13_EXECUTION_AUTH']=a.execute_authorization;os.environ['AERIS_H13_EXECUTION_SHA']=a.execute_authorization_sha
 drivers={'sdk':ROOT/'planning/betaandroid02/runtime/sdk.py','native':ROOT/'planning/betaandroid02/runtime/native.py',
  'forensic':P.with_name('fresh.py'),'owner':P.with_name('owner.py'),'maintenance':P.with_name('archive.py')}
 need(r['driver']in drivers,'SOURCE_HELD_DRIVER_KIND')
 if a.role=='fresh-install':
  from planning.betasimrc02.profile import provision
  provision()
 d=drivers[r['driver']];need(graph['pins'].get(str(d.relative_to(ROOT)))==hashlib.sha256(d.read_bytes()).hexdigest(),'SOURCE_HELD_DRIVER')
 argv=[str(d),'--candidate',str(selected),'--candidate-sha',a.candidate_sha,'--spec',str(ROOT/config()['profileSpec']),*rest]
 if r['driver']=='sdk':argv+=['--role',a.role]
 if r['driver']=='native':argv+=['--slot',r['slot'],'--run',r['run']]
 if r['driver']=='maintenance':argv+=['--campaign-slot',r['slot'],'--run',r['run']]
 if r['driver']=='owner':argv+=['--campaign-slot',r['slot'],'--run',r['run'],'--seconds',str(r['seconds']),'--remaining-generations',str(r['remainingGenerations']),'--scenario',str(ROOT/plan()['sourceScenario'])]
 if r['driver']in('forensic','sdk'):argv+=['--execute-authorization',a.execute_authorization,'--execute-authorization-sha',a.execute_authorization_sha]
 sys.argv=argv;runpy.run_path(d,run_name='__main__')
if __name__=='__main__':main()
