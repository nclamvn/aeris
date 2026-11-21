"""Finite source publication/physical proof; no candidate/actor acceptance."""
from pathlib import Path
from contextlib import contextmanager,ExitStack
from unittest.mock import patch
import base64,hashlib,importlib,json,os,random,sys,tempfile,unittest
AREA=Path(__file__).resolve().parents[1];ROOT=AREA.parents[2]
sys.path[:0]=[str(AREA/'runtime/source'),str(ROOT)]
P='planning.betasimrc02.runtime-budget20.'
T=importlib.import_module(P+'typed_diagnostic');D=importlib.import_module(P+'diagnostic_pack');L=importlib.import_module(P+'lifecycle');A=importlib.import_module(P+'administrative');S=importlib.import_module(P+'funding_scope')
SHA='a'*64

def error(character='!',frames=4,primitive=True):
 value={'format':'aeris-unified-source-error-prefix','kind':character*64,'observedBytes':0,'observedSHA256':'e'*64,'prefixBase64':base64.b64encode(bytes(range(96))).decode(),'prefixComplete':True}
 if frames>=0:value['sourceFrames']=[{'filePrefix':character*96,'functionPrefix':character*48,'line':0}for _ in range(frames)]
 if primitive:value['primitiveArgumentCaptured']=True
 return value

def phase():return {'format':'aeris-runtimebudget20-preactor-source-eligibility','version':1,'supported':True,'fixedAdministrativeAllocationProfile140KiB':True,'typedDiagnostic4KiBProfile':True,'typedDiagnosticProfileSHA256':'d'*64,'reasons':[],'sourceSHA256':'d'*64,'requiredRootAndAdminFlags':['-I','-S','-B'],'offlineAuditExecutedByRuntime':False,'preactorEmittedBytes':8192,'preactorContainerBytes':32768,'runtimeRawBytes':131072,'runtimeFailureBytes':163840,'historyFailureBytes':32768,'knownOSWritersSourceChecked':True,'originalAuthorizationSchemaUnchanged':True,'actorAuthorityGranted':False}

def intent():
 root=L.ROOT/'evidence/betarc01/reports'
 return {'kind':'intent','version':1,'role':'fresh-install','candidate':SHA,'argvSHA256':'b'*64,'argvSourceRef':{'path':str(root/'runtimebudget20-fresh-install-host01.json'),'bytes':0,'sha256':'b'*64},'authorizationRef':{'path':str(root/'runtimebudget20-fresh-install-authorization01.json'),'bytes':0,'sha256':'b'*64},'adminSourceSHA256':'c'*64,'maximumSeconds':600,'captureBoundBytes':131072,'phaseEligibility':phase(),'rawStart':{'stdout':0,'stderr':0},'startedHostNs':0}

def result(raw):
 return {'runtimeFailureObserved':True,'kind':'result','version':1,'role':'fresh-install','candidate':SHA,'status':'FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE','rootPID':0,'rootExit':1,'durationNs':0,'wrapperFailure':error(), 'originalCaptureComplete':False,'flightAcceptance':False,
 'raw':{k:{'path':str(A.RAW[k]),'offset':0,'bytes':len(v),'sha256':hashlib.sha256(v).hexdigest()}for k,v in raw.items()},
 'observedRaw':{k:{'observedBytes':len(v),'observedSHA256':hashlib.sha256(v).hexdigest(),'capturedPrefixBytes':len(v),'capturedPrefixSHA256':hashlib.sha256(v).hexdigest(),'durableBytes':len(v),'durableComplete':True}for k,v in raw.items()},
 'physicalRawSuffix':{k:{'offset':0,'fileBytes':len(v),'fullFileSHA256':hashlib.sha256(v).hexdigest()}for k,v in raw.items()}}

def terminal():return {'format':'aeris-unified-controller-failed-final','version':1,'status':'FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE','failure':error(),'rawOriginals':{k:{'path':str(A.RAW[k]),'status':'UNSAFE_OR_UNCERTAIN_NOT_READ','secondary':error()}for k in A.RAW},'candidateSHA256':SHA,'flightAcceptance':False,'authorityRestored':False,'resultAppendRetried':False}

@contextmanager
def fixture():
 with tempfile.TemporaryDirectory(prefix='budget20-',dir=AREA/'qa')as name,ExitStack()as stack:
  root=Path(name);envelope=root/'evidence/betasim-g3-life';envelope.mkdir(parents=True);home=envelope/'runtime-budget20'
  retained=envelope/'retained.bin';retained.write_bytes(b'P'*(L.LIMIT-140*1024))
  for obj,key,value in((L,'ROOT',root),(L,'ENVELOPE_ROOT',envelope),(L,'EVIDENCE',home),(L,'TERMINAL',envelope/'runtime-budget20-terminal.json'),(L,'_COHORT_BINDING',None),(L,'_ATTEMPT_BINDING',None),(L,'_POISONED',set()),(A,'PACK',home/'control.pack10'),(A,'RAW',{k:home/('root-'+k+'.raw10')for k in('stdout','stderr')})):
   stack.enter_context(patch.object(obj,key,value))
  stack.enter_context(patch.dict(os.environ,{'AERIS_CANDIDATE_SHA256':SHA}));L.arm_attempt(SHA)
  yield root,home,retained

class TypedDiagnosticTests(unittest.TestCase):
 def test_analytic_bound_and_literal_unicode_original_roundtrip(self):
  strings=D.typed_strings();proof=T.terminal_profile_proof(strings,{k:str(p)for k,p in A.RAW.items()})
  self.assertLessEqual(proof['maximumWireBytes'],4096);self.assertLessEqual(T.schema_bounds()['controlWire'],4096)
  v=terminal();raw=T.canonical(v);wire=T.encode_record('terminal',raw,strings);self.assertEqual(T.decode(wire,strings),raw)
  # Literal unknown frames, including the previously failing U+10000 boundary.
  for char in('\x7f','\x80','\u07ff','\u0800','\ud7ff','\ud800','\udfff','\ue000','\uffff','\U00010000','\U0010ffff'):
   value={'unknown':char*300};raw=T.canonical(value);wire=T.encode(raw,strings);self.assertEqual(T.decode(wire,strings),raw)
  # A source-valid eight-KiB terminal with mixed unknown BMP frame values.
  v=terminal();remaining=700
  for item in(v['failure'],v['rawOriginals']['stdout']['secondary'],v['rawOriginals']['stderr']['secondary']):
   for frame in item['sourceFrames']:
    for key in('filePrefix','functionPrefix'):
     n=min(remaining,len(frame[key]));frame[key]='界'*n+frame[key][n:];remaining-=n
  raw=T.canonical(v)
  self.assertLessEqual(len(raw),8192);self.assertEqual(T.decode(T.encode_record('terminal',raw,strings),strings),raw)
 def test_actual_journal_raw_fsync_and_independent_terminal_exact_cap(self):
  rng=random.Random(20004);raw=rng.randbytes(131072)
  for split in(1,65535,131071):
   with self.subTest(split=split),fixture()as(root,home,old):
    before=old.read_bytes();L.initialize_cohort(SHA);strings=D.typed_strings();ctx=S.context(SHA,'b'*64,'c'*64)
    j=D.Journal(A.PACK,ctx,publish=L.write_new);j.append('intent',T.canonical(intent()),role='fresh-install',encoded_limit=2048)
    streams={'stdout':raw[:split],'stderr':raw[split:]};start=A.offsets()
    for label,body in streams.items():
     for n in range(0,len(body),4096):A.append_raw(label,body[n:n+4096],start=start,role_encoded_bytes=2048,expected_offset=n)
    r=result(streams);original=T.canonical(r);self.assertLessEqual(len(original),4096);j.append('result',original,role='fresh-install',failure=True)
    self.assertEqual(D.decode(A.PACK.read_bytes(),expected_context=ctx)['rows'][-1]['raw'],original)
    v={'format':'aeris-runtimebudget20-qualified-child-failure','version':1,'status':'FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE','candidateSHA256':SHA,'role':'fresh-install','originalCaptureResult':r,'rawDurabilityScope':'ORIGINAL_CAPTURE_OBSERVATION_NOT_CURRENT_REVALIDATION','flightAcceptance':False,'resultAppendRetried':False}
    A.final_record_once(v);self.assertEqual(T.decode(L.TERMINAL.read_bytes(),strings),T.canonical(v));self.assertLessEqual(A.PACK.stat().st_blocks*512,4096);self.assertLessEqual(L.TERMINAL.stat().st_blocks*512,4096)
    self.assertEqual(A.RAW['stdout'].read_bytes()+A.RAW['stderr'].read_bytes(),raw);self.assertEqual(old.read_bytes(),before);self.assertLessEqual(L.physical(L.ENVELOPE_ROOT),L.LIMIT)
 def test_partial_pack_is_preserved_and_terminal_has_no_pack_dependency(self):
  with fixture()as(root,home,old):
   L.initialize_cohort(SHA);j=D.Journal(A.PACK,S.context(SHA,'b'*64,'c'*64),publish=L.write_new);real=os.pwrite;calls=[]
   def partial(fd,raw,offset):
    if calls:raise OSError('ORIGINAL_PARTIAL_PACK')
    calls.append(1);return real(fd,raw[:7],offset)
   with patch.object(L.os,'pwrite',side_effect=partial):
    with self.assertRaises(OSError):j.append('intent',T.canonical(intent()),role='fresh-install')
   prefix=A.PACK.read_bytes();self.assertTrue(prefix)
   with self.assertRaises(ValueError):j.append('intent',T.canonical(intent()),role='fresh-install')
   A.final_record_once(terminal());self.assertEqual(A.PACK.read_bytes(),prefix);self.assertTrue(L.TERMINAL.exists())
 def test_pre_genesis_fsync_failure_terminal_and_no_retry(self):
  with fixture()as(root,home,old):
   real=os.fsync
   def fail(fd):
    if home.exists()and os.fstat(fd).st_ino==home.stat().st_ino:raise OSError('ORIGINAL_GENESIS_FSYNC')
    return real(fd)
   with patch.object(L.os,'fsync',side_effect=fail):
    with self.assertRaises(OSError):L.initialize_cohort(SHA)
   value=terminal();A.final_record_once(value);self.assertEqual(T.decode(L.TERMINAL.read_bytes(),D.typed_strings()),T.canonical(value))
   with self.assertRaises(ValueError):A.final_record_once(value)
 def test_header_padding_dictionary_corruption_and_unknown_shape(self):
  strings=D.typed_strings();raw=T.canonical(terminal());wire=T.encode_record('terminal',raw,strings)
  for index in(0,5,7,20,len(wire)-1):
   bad=bytearray(wire);bad[index]^=1
   with self.assertRaises((ValueError,UnicodeError)):T.decode(bytes(bad),strings)
  with self.assertRaises(ValueError):T.decode(wire,tuple(strings)+('foreign-source',))
  value=terminal();value['unknown']='preserved only by refusing unsupported schema'
  with self.assertRaises(ValueError):T.encode_record('terminal',T.canonical(value),strings)
 def test_funded_peak_keeps_outer_guards(self):
  profile=S.scope_profile();self.assertEqual(profile['futurePhysicalBytes'],140*1024);self.assertEqual(profile['finalPhysicalBytes'],4096);self.assertEqual(profile['originalFinalLogicalHardBytes'],8192);self.assertEqual(profile['originalCohortFailurePhysicalHardBytes'],140*1024);self.assertEqual(profile['rawCaptureHardBytes'],131072)
  self.assertTrue(S.initial_funding(S.DIAGNOSTIC_CAP-140*1024)['admitted']);self.assertFalse(S.initial_funding(S.DIAGNOSTIC_CAP-140*1024+1)['admitted'])
if __name__=='__main__':unittest.main()
