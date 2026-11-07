from pathlib import Path
import copy,datetime,hashlib,importlib.util,json,sys,tempfile
ROOT=Path(__file__).resolve().parents[3];QA=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'planning/betasimrc02/g3/runtime/source'),str(ROOT)]
s=importlib.util.spec_from_file_location('qa_fixture',QA/'transport_fixture.py');fixture=importlib.util.module_from_spec(s);s.loader.exec_module(fixture)
from aeris_runtime.g3_lifecycle import verify_airborne_original,replay_transport
from aeris_runtime.telemetry import CommittedTransportReader
source=ROOT/'planning/betasimrc02/g3/runtime/source/aeris_runtime/g3_lifecycle.py';before=hashlib.sha256(source.read_bytes()).hexdigest();results=[]
with tempfile.TemporaryDirectory(prefix='codex-tmp-g3-qa-airborne-20261107-',dir=QA) as t:
 def make(name,airborne=True,extra=()):
  case,projection=fixture.fixture(Path(t)/name,airborne=airborne,extra_events=extra);reader=CommittedTransportReader(case['root']/'raw/transport-journal',case['context']);reader.advance(projection)
  return case,{'requestHostNs':10_003_000_000,'airborneOriginal':{'heartbeat':copy.deepcopy(reader.witness.h),'position':copy.deepcopy(reader.witness.p),'committedPrefix':dict(reader.witness.prefix)}}
 def probe(name,case,request,expected):
  try:verify_airborne_original(case,request);accepted=True;error=None
  except Exception as exc:accepted=False;error=str(exc)
  results.append(dict(name=name,accepted=accepted,expectedAccepted=expected,error=error))
 c,q=make('valid');probe('actual_crc_airborne',c,q,True)
 c,q=make('ground',False);q['airborneOriginal']['heartbeat']['armed']=True;q['airborneOriginal']['position']['relativeAltitudeMm']=4000;probe('ground_crc_with_forged_airborne_fields',c,q,False)
 c,q=make('stale');q['requestHostNs']=12_000_000_000;probe('stale_actual_crc_airborne',c,q,False)
 c,q=make('wrongsha');q['airborneOriginal']['committedPrefix']['sha256']='f'*64;probe('wrong_committed_prefix_sha',c,q,False)
 event={'eventKind':'CUT_REQUEST','data':dict(run=fixture.CONTEXT['run'],epoch=fixture.CONTEXT['epoch'],boot=fixture.CONTEXT['boot'],action='CUT_NATIVE_LINK',nonce='e'*32,hostNs=10_002_000_000)}
 c,q=make('futureprefix',extra=[event]);probe('prefix_includes_fault_request_should_not_be_prefault',c,q,False)
 for name in ('bad_crc','claimed_fields','old_boot','time_regression'):
  case,_=fixture.fixture(Path(t)/name,airborne=True,mutation=name)
  try:replay_transport(case);accepted=True;error=None
  except Exception as exc:accepted=False;error=str(exc)
  results.append(dict(name='raw_'+name,accepted=accepted,expectedAccepted=False,error=error))
after=hashlib.sha256(source.read_bytes()).hexdigest()
v=dict(format='aeris-g3-independent-prefault-crc-review',atUTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),sourceSHA256=before,sourceChangedDuringCheck=before!=after,fixtureProvenance='SYNTHETIC_RAW_PACKET_BYTES_FROM_PINNED_MAVGEN_ORACLE',results=results,unexpected=[r for r in results if r['accepted']!=r['expectedAccepted']],actorsStarted=False,scratchRemaining=[])
n=1
while (QA/f'prefault-crc-review{n:02d}.json').exists():n+=1
with (QA/f'prefault-crc-review{n:02d}.json').open('x') as out:json.dump(v,out,indent=2);out.write('\n')
print(json.dumps(dict(checks=len(results),unexpected=v['unexpected'],sourceDrift=v['sourceChangedDuringCheck'],report=f'prefault-crc-review{n:02d}.json')))
raise SystemExit(1 if v['unexpected']or v['sourceChangedDuringCheck']else 0)
