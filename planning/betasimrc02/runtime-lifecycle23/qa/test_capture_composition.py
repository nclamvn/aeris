"""Actual capture, whole control, cold materialization and independent final.
All observed OS pipe bytes are real; processes/H13 originals are explicit DATA.
Current source eligibility executes genuinely; this is not C0/mission acceptance.
"""
from pathlib import Path
import importlib,json,os,subprocess,sys,unittest
AREA=Path(__file__).resolve().parents[1];ROOT=AREA.parents[2]
def worker():
 sys.path.insert(0,str(ROOT));C=importlib.import_module('planning.betasimrc02.runtime-lifecycle23.qa.capture_fixture');E,H,L,A,D,F,T=C.E,C.H,C.L,C.A,C.D,C.F,C.T
 rows=[]
 # Close to the unchanged 2KiB original per-role admin bound, seven retained
 # outputs exceed the obsolete fresh-only8KiB allowance without losing a byte.
 normal=json.dumps({'status':'UNSEEN_OS_DATA','payload':'x'*1660},separators=(',',':')).encode()+b'\n'
 assert 1650<len(normal)<1750
 for prefix in range(8):
  with C.world()as w:
   expected=[];references=[]
   for role in F.ROLES[:prefix]:
    value=C.capture(w,role,out=normal);assert value['status'].startswith('ROOT_EXIT0'),value;assert value['originalCaptureComplete']
    expected.append((role,normal,b''));state=A.open_journal().state;references.append(state['rows'][-1]['raw'])
    cut=D.full_campaign_budget(allocated=L.physical(L.ENVELOPE_ROOT),cap=L.LIMIT,source_eligibility=w.phase)
    assert cut['admitted'],cut;assert cut['projectedBytes']==L.LIMIT,cut
    assert cut['diagnosticPublicationCut']['completedRoles']==list(F.ROLES[:len(expected)])
   if prefix<7:
    # Fill only the remaining global quota, never promise another128KiB.
    remaining=131072-prefix*len(normal);out=os.urandom(remaining//2);err=os.urandom(remaining-len(out))
    role=F.ROLES[prefix];value=C.capture(w,role,out=out,err=err,code=7);expected.append((role,out,err))
    assert not value['originalCaptureComplete']and value['status'].startswith('FAILED'),value
    assert value['wrapperFailure']['prefixComplete']is True
    assert sum(value['observedRaw'][s]['observedBytes']for s in('stdout','stderr'))==remaining,value
    assert all(value['observedRaw'][s]['durableComplete']for s in('stdout','stderr')),value
    terminal={'format':'aeris-runtimelifecycle23-qualified-child-failure','version':1,'status':'FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE','candidateSHA256':'a'*64,'role':role,'originalCaptureResult':value,'rawDurabilityScope':'ORIGINAL_CAPTURE_OBSERVATION_NOT_CURRENT_REVALIDATION','flightAcceptance':False,'resultAppendRetried':False}
    original=F.canonical(terminal);A.final_record_once(terminal)
    assert T.decode(L.TERMINAL.read_bytes(),D.typed_strings())==original
   else:
    assert prefix*len(normal)>8192
    A.final_failure_once(ValueError('FINAL_DATA_CLOSURE_AFTER_SEVEN_ORIGINALS'),role='corridor')
   state=D.decode(A.PACK.read_bytes(),expected_context=A.context());assert D.verify_ranges(state)
   # Independent geometry reconstruction, not production range decoder.
   raw=A.ARENA.read_bytes();stdout=b''.join(out for _,out,_ in expected);stderr=b''.join(err for _,_,err in expected)
   assert raw[:len(stdout)]==stdout
   assert(raw[-len(stderr):][::-1]if stderr else b'')==stderr
   for before,after in zip(references,[r['raw']for r in state['rows']if r['kind']=='result']):assert before==after
   cut=D.full_campaign_budget(allocated=L.physical(L.ENVELOPE_ROOT),cap=L.LIMIT,source_eligibility=w.phase)
   assert not cut['admitted']and cut['projectedBytes']<=L.LIMIT,cut
   assert L.physical(L.EVIDENCE)<=136*1024 and L.TERMINAL.stat().st_blocks*512<=4096
   assert L.physical(L.ENVELOPE_ROOT)==L.LIMIT
   rows.append({'normalPrefix':prefix,'rawCommitted':len(stdout)+len(stderr),'wholeAllocated':L.physical(L.ENVELOPE_ROOT),'currentSourceEligibility':True,'actorQualification':False})
 print(json.dumps({'composition':rows,'allObservedBytesLossless':True,'oldEvidenceUnchanged':True,'actualCaptureAndPublisher':True,'newCandidateQualified':False},sort_keys=True))

class CaptureCompositionQA(unittest.TestCase):
 def test_actual_capture_control_materialization_final_all_zero_to_seven_prefixes(self):
  result=subprocess.run([sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),'--worker'],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=120)
  self.assertEqual(result.returncode,0,result.stderr.decode()+'\n'+result.stdout.decode()[-3000:]);summary=json.loads(result.stdout.decode().splitlines()[-1]);self.assertEqual(len(summary['composition']),8);self.assertFalse(summary['newCandidateQualified'])
if __name__=='__main__':
 if '--worker'in sys.argv:worker()
 else:unittest.main()
