#!/usr/bin/env python3
"""One finite Root CLI. Root alone dispatches after independent QA and fresh original admission."""
from pathlib import Path
import argparse,hashlib,os,runpy,sys
P=Path(__file__).resolve();R=P.parents[3]
def parse(argv=None):
 argv=list(sys.argv[1:]if argv is None else argv);ap=argparse.ArgumentParser(description=__doc__,allow_abbrev=False);identity={'--candidate','--candidate-sha','--role','--execute-authorization','--execute-authorization-sha','--inspect'};seen=set()
 for arg in argv:
  flag=arg.split('=')[0]
  if flag in identity:
   if flag in seen:ap.error('duplicate identity/role/authorization flag: '+flag)
   seen.add(flag)
 ap.add_argument('--candidate',required=True);ap.add_argument('--candidate-sha',required=True);ap.add_argument('--role',required=True);ap.add_argument('--execute-authorization');ap.add_argument('--execute-authorization-sha');ap.add_argument('--inspect',action='store_true');a,rest=ap.parse_known_args(argv)
 if '--'in rest:ap.error('option terminator is not a role metadata argument')
 if any(x.split('=')[0]in('--slot','--campaign-slot','--run','--seconds','--scenario','--remaining-generations')for x in rest):ap.error('role plan owns slot/run/duration/scenario/generation budget')
 reserved=identity|{'--slot','--campaign-slot','--run','--seconds','--scenario','--remaining-generations'}
 if any(x.startswith('--')and x.split('=')[0]not in reserved and any(flag.startswith(x.split('=')[0])for flag in reserved)for x in rest):ap.error('abbreviated identity/role-derived option refused')
 return a,rest
def main():
 a,rest=parse();candidate=Path(a.candidate).resolve();os.environ.update(AERIS_REPOSITORY_ROOT=str(R),AERIS_CANDIDATE_DIR=str(candidate),AERIS_CANDIDATE_SHA256=a.candidate_sha,PYTHONDONTWRITEBYTECODE='1');sys.path[:0]=[str(candidate/'source'),str(R)]
 from aeris_runtime.candidate import load
 from aeris_runtime.product_inputs import validate
 from aeris_runtime.entry import module_origin_receipt
 from aeris_runtime.release_plan_h13 import role,plan,require_execution,need
 manifest=load(candidate,a.candidate_sha);module_origin_receipt(candidate);graph=validate(manifest['productInputClosure']);r=role(a.role);need(all(x.split('=')[0]not in('--role','--slot','--campaign-slot','--run','--seconds','--scenario','--remaining-generations')for x in rest),'NO_CALLER_ROLE_OR_BUDGET_OVERRIDE')
 drivers={'sdk':'sdk.py','native':'native.py','owner':'owner.py','maintenance':'maintenance.py','forensic':'forensic.py'};driver=P.parent/drivers[r['driver']]if r['driver']!='observe'else candidate/'source/aeris_runtime/reboot_rc01.py'
 for path in((P,driver)if r['driver']!='observe'else(P,)):need(graph['pins'].get(str(path.relative_to(R)))==hashlib.sha256(path.read_bytes()).hexdigest(),'SOURCE_HELD_ROOT_ENTRY')
 if not a.inspect:require_execution(a.role,a.candidate_sha,a.execute_authorization,a.execute_authorization_sha)
 os.environ['AERIS_H13_EXECUTION_AUTH']=a.execute_authorization or'';os.environ['AERIS_H13_EXECUTION_SHA']=a.execute_authorization_sha or''
 if r['driver']=='observe':need(manifest['sourceSHA256'].get('aeris_runtime/reboot_rc01.py')==hashlib.sha256(driver.read_bytes()).hexdigest(),'SOURCE_HELD_OBSERVATION_MODULE')
 argv=[str(driver),'--candidate',str(candidate),'--candidate-sha',a.candidate_sha,*rest]
 if a.inspect:argv.append('--inspect')
 if r['driver']=='sdk':argv+=['--role',a.role]
 elif r['driver']=='native':argv+=['--slot',r['slot'],'--run',r['run']]
 elif r['driver']=='owner':argv+=['--campaign-slot',r['slot'],'--run',r['run'],'--seconds',str(r['seconds']),'--remaining-generations',str(r['remainingGenerations']),'--scenario',str(R/plan()['sourceScenario'])]
 elif r['driver']in('maintenance','observe'):argv+=['--campaign-slot',r['slot'],'--run',r['run']]
 else:argv+=['--slot',r['slot']]
 sys.argv=argv
 if r['driver']=='observe':
  from aeris_runtime.reboot_rc01 import main as observe_main
  observe_main(argv[1:])
 else:runpy.run_path(driver,run_name='__main__')
if __name__=='__main__':main()
