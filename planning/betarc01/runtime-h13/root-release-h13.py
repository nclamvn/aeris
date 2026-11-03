#!/usr/bin/env python3
"""One finite Root CLI. Current task is code/mock only; no execution capsule."""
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
 drivers={'sdk':'root-sdk-h13.py','native':'root-native-h13.py','owner':'root-owner-h13.py','maintenance':'root-maintenance-h13.py','forensic':'root-capture-h13.py'};driver=P.parent/drivers[r['driver']]
 for path in(P,driver):need(graph['pins'].get(str(path.relative_to(R)))==hashlib.sha256(path.read_bytes()).hexdigest(),'SOURCE_HELD_ROOT_ENTRY')
 if not a.inspect:require_execution(a.role,a.candidate_sha,a.execute_authorization,a.execute_authorization_sha)
 os.environ['AERIS_H13_EXECUTION_AUTH']=a.execute_authorization or'';os.environ['AERIS_H13_EXECUTION_SHA']=a.execute_authorization_sha or''
 argv=[str(driver),'--candidate',str(candidate),'--candidate-sha',a.candidate_sha,*rest]
 if a.inspect:argv.append('--inspect')
 if r['driver']=='sdk':argv+=['--role',a.role]
 elif r['driver']=='native':argv+=['--slot',r['slot'],'--run',r['run']]
 elif r['driver']=='owner':argv+=['--campaign-slot',r['slot'],'--run',r['run'],'--seconds',str(r['seconds']),'--remaining-generations',str(r['remainingGenerations']),'--scenario',str(R/plan()['sourceScenario'])]
 elif r['driver']=='maintenance':argv+=['--campaign-slot',r['slot'],'--run',r['run']]
 else:argv+=['--slot',r['slot']]
 sys.argv=argv;runpy.run_path(driver,run_name='__main__')
if __name__=='__main__':main()
