"""Finite qualification suite. Imported TestCase aliases never add duplicates.

Loading/listing starts no actors or tests. Parent controls the one-shot schedule.
"""
from pathlib import Path
import argparse,importlib,inspect,json,os,sys,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];STAGE=HERE.parent/'runtime/source'
LEGACY=('test_codec','test_member_stage','test_ledger','test_diagnostic','test_admin_capture','test_audit_writer','test_console','test_owner_bounds','test_owner_profile')
NEW=('test_atomic_core','test_atomic_independent','test_phase_independent')
WORKLOAD='planning.betasimrc02.g0qualify12.qa.test_audit_writer.AuditWriterQA.test_genuine_stream_writer_full330_and900_schedules_and_original_cold_semantics'

def source_origin_check():
 for name,module in tuple(sys.modules.items()):
  if name=='aeris_runtime'or name.startswith('aeris_runtime.'):
   path=Path(module.__file__).resolve()
   if not path.is_relative_to(STAGE.resolve()):raise RuntimeError('QUALIFY12_SUITE_FOREIGN_RUNTIME:'+name+':'+str(path))

def load_suite(*,only_workload=False):
 sys.dont_write_bytecode=True;sys.path[:0]=[str(STAGE),str(ROOT)];os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
 selected=[];legacy=[]
 for short in LEGACY+NEW:
  module=importlib.import_module(__package__+'.'+short)
  for _,cls in sorted(vars(module).items()):
   if not inspect.isclass(cls)or not issubclass(cls,unittest.TestCase)or cls.__module__!=module.__name__:continue
   for method in unittest.defaultTestLoader.getTestCaseNames(cls):
    test=cls(method);selected.append(test)
    if short in LEGACY:legacy.append(test.id())
 ids=[test.id()for test in selected]
 if len(legacy)!=39 or len(ids)!=len(set(ids))or ids.count(WORKLOAD)!=1:raise RuntimeError('QUALIFY12_FINITE_UNIQUE_TEST_LIST')
 source_origin_check()
 return unittest.TestSuite([test for test in selected if test.id()==WORKLOAD]if only_workload else selected)

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--list',action='store_true');parser.add_argument('--workload-only',action='store_true');args=parser.parse_args();suite=load_suite(only_workload=args.workload_only)
 if args.list:
  ids=[test.id()for test in suite];print(json.dumps({'tests':len(ids),'ids':ids,'legacyCoverageCount':39,'workloadID':WORKLOAD,'productActorsStarted':False},separators=(',',':')));return 0
 result=unittest.TextTestRunner(verbosity=2,failfast=True).run(suite);source_origin_check();return 0 if result.wasSuccessful()else 1

if __name__=='__main__':raise SystemExit(main())
