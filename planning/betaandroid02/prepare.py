"""Stage only fresh qualification deltas; never edit a retained candidate."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];H=Path(__file__).resolve().parent;S=R/'planning/betaandroid01/runtime/source/aeris_runtime'
def sha(b):return hashlib.sha256(b).hexdigest()
def exact(s,a,b):
 if s.count(a)!=1:raise ValueError('G1_EXACT_ANCHOR:'+a[:60])
 return s.replace(a,b,1)
def main():
 E=R/'evidence/betaandroid02';E.mkdir(exist_ok=True);before={}
 p=S/'assets/release-plan-h13.json';before[str(p.relative_to(R))]=sha(p.read_bytes());plan=json.loads(p.read_bytes())
 for name,slot,run in [('sdk-first','m2001','beta-rc01-fresh-sdk-first'),('sdk-second','m2002','beta-rc01-fresh-sdk-second'),('native-gate','g110','beta-rc01-fresh-native-g1')]:
  assert not(R/'evidence/betarc01'/slot).exists();plan['roles'][name]['slot']=slot;plan['roles'][name]['run']=run
 p.write_text(json.dumps(plan,sort_keys=True,separators=(',',':'))+'\n')
 p=S/'product_runtime.py';raw=p.read_text();before[str(p.relative_to(R))]=sha(p.read_bytes())
 raw=exact(raw,"  elif role_name in('sdk-first','sdk-second'):\n   from .reconcile_h13 import verify_sdk\n   verify_sdk(self,proof)","  elif role_name in('sdk-first','sdk-second'):\n   from .fresh_qualification import verify_sdk\n   verify_sdk(self,proof)")
 raw=exact(raw,"   from .current_state10 import state_descriptor\n   value['continuationH11']=state_descriptor()","   from .fresh_qualification import state_descriptor\n   value['continuationH11']=state_descriptor()")
 raw=exact(raw,"'archiveVerifierSHA256':self.manifest['productInputClosure']['pins']['planning/nativejournal17/archive_verifier17.py']","'archiveVerifierSHA256':self.manifest['productInputClosure']['pins']['planning/betaandroid02/archive_index.py']")
 p.write_text(raw)
 p=S/'product_inputs.py';before[str(p.relative_to(R))]=sha(p.read_bytes());raw=p.read_text();old="'pilot/apstream40/definitions.mjs':'pilot/field02/flight/vendor/apstream40-definitions.mjs'";new=old+",'planning/nativejournal17/native-unused17.mjs':'planning/betaandroid02/native-unused.mjs'";p.write_text(exact(raw,old,new))
 original=R/'planning/nativejournal17/archive_verifier17.py';code=original.read_text().split("if __name__=='__main__':")[0]
 code=exact(code,'require_selected_closed=()):','require_selected_closed=(),fresh_authorization=None):')
 code=exact(code,"  if kind=='ENROLL_BEGIN':","  if ordinal==1 and fresh_authorization is not None:need(kind=='FRESH_INIT','FRESH_GENESIS_REQUIRED')\n  if kind=='FRESH_INIT':\n   need(fresh_authorization is not None and ordinal==1 and not enrolled and pending is None and f==[hash64(fresh_authorization)],'FRESH_GENESIS_AUTHORIZATION')\n   enrolled=True\n  elif kind=='ENROLL_BEGIN':")
 (H/'archive_index.py').open('x').write(code)
 report={'format':'aeris-betaandroid02-preparation','originalMutableStageSHA256':before,'originalArchiveVerifierSHA256':sha(original.read_bytes()),'frozenCandidatesEdited':False,'newAPK':False}
 (E/'preparation01.json').open('x').write(json.dumps(report,indent=2)+'\n')
 print(json.dumps(report))
if __name__=='__main__':main()
