"""Unknown literal Unicode, independent bit oracle and actual publishers.
All fixtures are owned mock lifetimes; no candidate or actor qualification.
"""
from pathlib import Path
from unittest.mock import patch
import copy,hashlib,importlib,json,os,random,struct,unittest
F=importlib.import_module('planning.betasimrc02.runtime-budget20.qa.test_diagnostic_typed')
T,D,L,A,S=F.T,F.D,F.L,F.A,F.S

def near8k(strings):
 value=F.terminal();errors=[value['failure'],value['rawOriginals']['stdout']['secondary'],value['rawOriginals']['stderr']['secondary']]
 for index,error in enumerate(errors):
  error['observedBytes']=96;error['prefixComplete']=True;error['kind']='!'+str(index)+'k'*62
  for number,frame in enumerate(error['sourceFrames']):frame.update(filePrefix=('!'+str(index)+str(number)+'p'*96)[:96],functionPrefix=('!'+str(index)+str(number)+'f'*48)[:48],line=1)
 raw=T.canonical(value);assert len(raw)<8192
 for error in errors:
  for frame in error['sourceFrames']:
   for key in('filePrefix','functionPrefix'):
    for index,char in enumerate(frame[key]):
     proposed=frame[key][:index]+'界'+frame[key][index+1:]
     old=frame[key];frame[key]=proposed
     if len(T.canonical(value))>8192:frame[key]=old;break
 gap=8192-len(T.canonical(value));assert 0<=gap<5
 errors[0]['sourceFrames'][0]['line']=10**gap
 raw=T.canonical(value);assert len(raw)==8192
 return value,raw

class DiagnosticIndependentQA(unittest.TestCase):
 def test_exact_old8k_unknown_frames_do_not_get_rejected_or_truncated(self):
  strings=D.typed_strings();value,raw=near8k(strings);self.assertEqual(len(raw),8192)
  proof=T.terminal_profile_proof(strings,{k:str(p)for k,p in A.RAW.items()});wire=T.encode_record('terminal',raw,strings)
  self.assertLessEqual(len(wire),proof['maximumWireBytes']);self.assertLessEqual(len(wire),4096);self.assertEqual(T.decode(wire,strings),raw)
  # Dictionary is source-only: these literal frame strings were not harvested.
  for error in(value['failure'],value['rawOriginals']['stdout']['secondary'],value['rawOriginals']['stderr']['secondary']):
   for frame in error['sourceFrames']:self.assertNotIn(frame['filePrefix'],strings)
  for field in('format','status'):
   foreign=copy.deepcopy(value);foreign[field]='intent'
   with self.assertRaises(ValueError):T.encode_record('terminal',T.canonical(foreign),strings)
  foreign=copy.deepcopy(value);foreign['failure']['format']='intent'
  with self.assertRaises(ValueError):T.encode_record('terminal',T.canonical(foreign),strings)
 def test_codepoint_boundaries_match_independent_bit_oracle_and_padding_refuses(self):
  numbers=[0,1,0x7f,0x80,0x7ff,0x800,0xd7ff,0xd800,0xdfff,0xe000,0xffff,0x10000,0x10001,0x10ffff]
  value=''.join(chr(x)for x in numbers)*3
  bits=''.join(('0'+format(x,'07b'))if x<128 else('10'+format(x,'016b'))if x<=65535 else('11'+format(x,'021b'))for x in numbers)*3
  padded=bits+'0'*((-len(bits))%8);expected=bytes(int(padded[i:i+8],2)for i in range(0,len(padded),8))
  self.assertEqual(T._codepoints(value),expected);self.assertEqual(T._uncodepoints(expected,len(value)),value)
  strings=D.typed_strings();raw=T.canonical({'unknown':value});self.assertEqual(T.decode(T.encode(raw,strings),strings),raw)
  padded=T._codepoints('\u0800');self.assertNotEqual(18%8,0);bad=bytearray(padded);bad[-1]|=1
  with self.assertRaisesRegex(ValueError,'PADDING'):T._uncodepoints(bytes(bad),1)
 def test_actual_independent_terminal8k_logical_is4k_physical_before_genesis(self):
  with F.fixture()as(root,home,old):
   before=old.read_bytes();self.assertFalse(home.exists());strings=D.typed_strings();value,raw=near8k(strings)
   A.final_record_once(value);self.assertFalse(home.exists());wire=L.TERMINAL.read_bytes();self.assertEqual(T.decode(wire,strings),raw);self.assertEqual(L.TERMINAL.stat().st_blocks*512,4096)
   self.assertEqual(old.read_bytes(),before);self.assertLessEqual(L.physical(L.ENVELOPE_ROOT),L.LIMIT)
   with self.assertRaises(ValueError):A.final_record_once(value)
 def test_real_poisoned_control_full_raw_and_independent_selfcontained_final(self):
  rng=random.Random(200098);raw=rng.randbytes(131072)
  with F.fixture()as(root,home,old):
   L.initialize_cohort(F.SHA);strings=D.typed_strings();journal=D.Journal(A.PACK,S.context(F.SHA,'b'*64,'c'*64),publish=L.write_new);journal.append('intent',T.canonical(F.intent()),role='fresh-install')
   # Randomized chunking/interleaving, all original bytes retained; split1 gives
   # the genuine two-file132KiB rounding maximum without131k fsyncs.
   streams={'stdout':raw[:1],'stderr':raw[1:]};positions={k:0 for k in streams};start=A.offsets()
   while any(positions[k]<len(streams[k])for k in streams):
    keys=[k for k in streams if positions[k]<len(streams[k])];key=rng.choice(keys);offset=positions[key];body=streams[key][offset:offset+rng.randint(1,8192)];A.append_raw(key,body,start=start,role_encoded_bytes=2048,expected_offset=offset);positions[key]+=len(body)
   result=F.result(streams);original=T.canonical(result);real=os.pwrite;calls=[]
   def partial(fd,body,offset):
    if calls:raise OSError('CONTROL_PARTIAL_WRITE_ORIGINAL')
    calls.append(True);return real(fd,body[:9],offset)
   with patch.object(L.os,'pwrite',side_effect=partial):
    with self.assertRaises(OSError):journal.append('result',original,role='fresh-install',failure=True)
   prefix=A.PACK.read_bytes();self.assertTrue(prefix);self.assertEqual(A.RAW['stdout'].read_bytes()+A.RAW['stderr'].read_bytes(),raw)
   terminal={'format':'aeris-runtimebudget20-qualified-child-failure','version':1,'status':'FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE','candidateSHA256':F.SHA,'role':'fresh-install','originalCaptureResult':result,'rawDurabilityScope':'ORIGINAL_CAPTURE_OBSERVATION_NOT_CURRENT_REVALIDATION','flightAcceptance':False,'resultAppendRetried':False}
   A.final_record_once(terminal);self.assertEqual(A.PACK.read_bytes(),prefix);self.assertEqual(T.decode(L.TERMINAL.read_bytes(),strings),T.canonical(terminal));self.assertEqual(L.TERMINAL.stat().st_blocks*512,4096)
   self.assertEqual(sum(p.stat().st_blocks*512 for p in A.RAW.values()),132*1024);self.assertLessEqual(A.PACK.stat().st_blocks*512,4096);self.assertLessEqual(L.physical(L.ENVELOPE_ROOT),L.LIMIT)
   with self.assertRaises(ValueError):journal.append('result',original,role='fresh-install',failure=True)

if __name__=='__main__':unittest.main()
