"""Read-only original candidate/input verification and append-only result."""
from pathlib import Path
import datetime,hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[3];E=ROOT/'evidence/betasim-g3-live'
BASE='9b4b244db30d1f75459034d20619c8aae6a0595ce75bd404a359a12832e24948'
def digest(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for raw in iter(lambda:f.read(1024*1024),b''):h.update(raw)
 return h.hexdigest()
def main():
 p=subprocess.run([sys.executable,'-B','planning/betasimrc01/protect.py'],cwd=ROOT,capture_output=True,timeout=180)
 if p.returncode:raise RuntimeError('ORIGINAL_PROTECTION_READER_FAILED:'+p.stderr.decode(errors='replace')[:1024])
 result=json.loads(p.stdout);candidate=ROOT/'evidence/nativejournal17/candidates'/BASE
 m=json.loads((candidate/'candidate.json').read_bytes());pins=m['productInputClosure']['pins']
 drift=[name for name,sha in pins.items()if not(ROOT/name).is_file()or digest(ROOT/name)!=sha]
 source_drift=[name for name,sha in m['sourceSHA256'].items()if not(candidate/'source'/name).is_file()or digest(candidate/'source'/name)!=sha]
 before=json.loads((ROOT/'evidence/betasim-g3/preservation-before.json').read_bytes())
 result.update(observedAtUTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),
  codeMockCandidateSHA256=BASE,heldExternalPins=len(pins),heldExternalDrift=drift,
  immutableCandidateSourceFiles=len(m['sourceSHA256']),immutableCandidateSourceDrift=source_drift,
  baselineDifferencesUnchanged=result['different']==before['different'])
 ok=not drift and not source_drift and result['baselineDifferencesUnchanged']and result['status'].startswith('PASS')
 result['thisTaskPreservationStatus']='PASS'if ok else'FAIL'
 n=1
 while(E/f'preservation-after{n:02d}.json').exists():n+=1
 dest=E/f'preservation-after{n:02d}.json'
 with dest.open('x')as f:json.dump(result,f,indent=2);f.write('\n')
 print(json.dumps({'report':str(dest.relative_to(ROOT)),'status':result['thisTaskPreservationStatus'],
  'protectedPaths':result['protectedPaths'],'externalPins':len(pins),'externalDrift':len(drift),'sourceDrift':len(source_drift)}))
 return 0 if ok else 1
if __name__=='__main__':raise SystemExit(main())
