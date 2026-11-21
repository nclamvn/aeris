"""One fixed QA-only round2. Original runner/runtime/source remain unchanged."""
from pathlib import Path
import argparse,hashlib,json,sys,zlib
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
BASE_SHA='206de9ba56be71dd5208403b83ba2b877da887023281050e960349937bda3ee8'
PLAN=ROOT/'evidence/betasim-g3-life/qualify12/qualification-plan02.json.gz'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def need(value,name):
 if not value:raise ValueError('QUALIFY12_ROUND2_'+name)
def checked(path,expected):
 need(path==PLAN and not any(p.is_symlink()for p in[path,*path.parents]),'FIXED_PLAN_SCOPE')
 raw=path.read_bytes();need(0<len(raw)<=4096 and sha(raw)==expected,'PLAN_COMPRESSED_SHA4K')
 d=zlib.decompressobj(31);plain=d.decompress(raw,32769);need(len(plain)<=32768 and d.eof and not d.unused_data and not d.unconsumed_tail,'PLAN_LOGICAL_BOUND')
 plan=json.loads(plain);base_raw=(HERE/'qualification-plan.json').read_bytes();need(sha(base_raw)==BASE_SHA,'ORIGINAL_PLAN_PRESERVED');base=json.loads(base_raw)
 need(plan.get('basePlanSHA256')==BASE_SHA and type(plan.get('revision'))is int and plan['revision']==2,'FIXED_REVISION')
 test='planning/betasimrc02/g0qualify12/qa/test_admin_capture.py';own=str(Path(__file__).relative_to(ROOT));old=base['qaFiles'];current=plan['qaFiles']
 need(set(current)==set(old)|{own}and all(current[k]==v for k,v in old.items()if k!=test),'FINITE_QA_HASH_DELTA')
 need(current[test]!=old[test]and sha((ROOT/test).read_bytes())==current[test]and sha(Path(__file__).read_bytes())==current[own],'NEW_FIXTURE_AND_HELPER_SHA')
 need(plan.get('preservedTestSHA256')==old[test]==sha((HERE/'test_admin_capture-full01.source').read_bytes()),'ORIGINAL_FIXTURE_PRESERVED')
 need(all(plan[k]==v for k,v in base.items()if k!='qaFiles'),'UNCHANGED58_IDS_SOURCE_GUARDS_SCHEDULE')
 need(len(plan['testIDs'])==58 and plan['sourceManifest']['sha256']=='5d7a81aa4c175d0924aecec18125b54b914f4e8c58e398eb724aa35b3b0c630d','FIXED_SOURCE_PLAN')
 runner='planning/betasimrc02/g0qualify12/qa/qualification_capture.py';need(sha((ROOT/runner).read_bytes())==old[runner],'ORIGINAL_RUNNER_PRESERVED')
 return plan
def main():
 p=argparse.ArgumentParser();p.add_argument('--plan',required=True);p.add_argument('--plan-sha',required=True);p.add_argument('--run-id',required=True);p.add_argument('--workload-only',action='store_true');a=p.parse_args();path=Path(a.plan);plan=checked(path,a.plan_sha)
 sys.path.insert(0,str(ROOT));from planning.betasimrc02.g0qualify12.qa import qualification_capture as Q
 result=Q.run(plan,a.run_id,a.workload_only);checked(path,a.plan_sha);return result
if __name__=='__main__':raise SystemExit(main())
