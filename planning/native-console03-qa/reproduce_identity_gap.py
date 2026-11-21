"""Filesystem falsification of the actual draft inventory reader, no actor/budget."""
import hashlib,importlib.util,json,os,sys,tempfile
from pathlib import Path
A=Path(__file__).resolve().parent;R=A.parents[1];sys.path[:0]=[str(R/'planning/native-e2e02'),str(R)]
from sealed_selection import selection
source=R/'planning/native-console03/sdk_raw_console.py';raw=source.read_bytes();pin=hashlib.sha256(raw).hexdigest()
with selection()as(_,_s):
 name='aeris_runtime.qa_sdk_raw_console';spec=importlib.util.spec_from_file_location(name,source);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 plan=m.plan();role,slot=next(iter(plan['roles'].items()))
 with tempfile.TemporaryDirectory(prefix='.raw-reader-',dir=A)as tmp:
  root=Path(tmp)/slot;(root/'metadata-budget').mkdir(parents=True);path=root/'guardian-sdk-raw/console.raw';path.parent.mkdir();path.write_bytes(b'original sdk bytes');s=path.stat()
  row=dict(format=m.FORMAT,version=1,slot=slot,role=role,source='2'*64,release='1'*64,planSHA256=m.sha(m.canonical(plan)),path='guardian-sdk-raw/console.raw',claimBytes=m.CLAIM,logicalMaximumBytes=m.LIMIT,parentPID=os.getpid(),nonce='3'*32,state='SEALED',device=s.st_dev,inode=s.st_ino,producerPID=12345)
  state={'sourceIdentity':'2'*64,'releaseEscrow':{'release':'1'*64},m.FIELD:row};(root/'metadata-budget/metadata-ledger.json').write_bytes(m.canonical(state));assert m.registered_file(root)==path
  replacement=path.with_name('replacement');replacement.write_bytes(path.read_bytes());os.replace(replacement,path);assert path.stat().st_ino!=s.st_ino
  try:observed=m.registered_file(root);accepted=observed==path;error=None
  except Exception as e:accepted=False;error=type(e).__name__+':'+str(e)
  result={'status':'CONFIRMED_DRAFT_COLD_READER_IDENTITY_GAP'if accepted else'REPLACEMENT_REFUSED','draftModuleSHA256':pin,'API':'actual registered_file(root)','fixture':'SYNTHETIC_LEDGER_AND_REAL_FILES_NO_RUNTIME_AUTHORITY','sameSHAReplacementInodeAccepted':accepted,'guardExpected':'stored binding inode must match actual original','error':error,'actorsStarted':False,'oldEvidenceChanged':False}
 (A/'identity-gap-reproduction.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
