"""Current executing source gates stay independent of good old receipt DATA."""
from pathlib import Path
import hashlib,importlib,json,os,sys,types,unittest
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;BASE=HERE.parent;ROOT=BASE.parents[2]
sys.path[:0]=[str(BASE/'runtime/source'),str(ROOT),str(HERE)];sys.dont_write_bytecode=True
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
from test_receipt_independent import fixture_receipt
from aeris_runtime import receipt_codec as C,audit_receipt as R
E=importlib.import_module('planning.betasimrc02.runtime-boundary14.entry')
H=importlib.import_module('planning.betasimrc02.runtime-boundary14.history_phase')
class CurrentSourceIndependentQA(unittest.TestCase):
 def test_actual_executing_helper_drift_cannot_hide_behind_good_receipt_or_alias(self):
  C.decode_receipt(C.canonical(fixture_receipt()))
  names=('history_phase.py','entry.py','lifecycle.py','administrative.py','reader_contract.py')
  graph={'pins':{str((BASE/n).relative_to(ROOT)):hashlib.sha256((BASE/n).read_bytes()).hexdigest()for n in names}}
  executing=types.ModuleType('boundary14_qa_actual');executing.__file__=str(BASE/'entry.py');executing.__package__='planning.betasimrc02.runtime-boundary14'
  exec(compile((BASE/'entry.py').read_bytes(),str(BASE/'entry.py'),'exec'),executing.__dict__)
  with patch.dict(sys.modules,{'__main__':executing,'boundary14_qa_actual':executing}):
   proof=H.support_contract(graph);self.assertTrue(proof['supported'],proof['reasons']);original=E.supervisor_RAW_CAPTURE_BYTES;executing.supervisor_RAW_CAPTURE_BYTES=1
   with patch('subprocess.Popen',side_effect=AssertionError('NO_OS_ACTOR'))as spawn:
    result=H.support_contract(graph);self.assertFalse(result['supported']);self.assertEqual(E.supervisor_RAW_CAPTURE_BYTES,original);spawn.assert_not_called()
 def test_good_old_receipt_cannot_authorize_a_foreign_or_missing_current_candidate(self):
  good=C.decode_receipt(C.canonical(fixture_receipt()));self.assertEqual(good['currentCandidateQualification'],'NOT_CHECKED')
  candidate='0'*63+'1';missing=ROOT/'evidence/nativejournal17/candidates'/candidate;self.assertFalse(missing.exists())
  with patch.dict(os.environ,{'AERIS_REPOSITORY_ROOT':str(ROOT),'AERIS_CANDIDATE_SHA256':candidate,'AERIS_CANDIDATE_DIR':str(missing)}),patch('subprocess.Popen',side_effect=AssertionError('NO_OS_ACTOR'))as spawn:
   with self.assertRaises((ValueError,FileNotFoundError,RuntimeError)):R.require_runtime_receipt()
   spawn.assert_not_called()
if __name__=='__main__':unittest.main()
