"""Stage one small runtime package and exact fresh-only contract extensions."""
from pathlib import Path
import hashlib,json,os,shutil
R=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;BASE=R/'planning/betarc01/active/source/aeris_runtime';DEST=HERE/'runtime/source/aeris_runtime'
def sha(b):return hashlib.sha256(b).hexdigest()
def patch(s,a,b):
 if s.count(a)!=1:raise ValueError('EXACT_RUNTIME_ANCHOR:'+a[:60])
 return s.replace(a,b,1)
def main():
 assert shutil.disk_usage(R).free>=10*2**30+288*2**20
 assert not DEST.exists(),'ONE_RUNTIME_SOURCE_STAGE'
 files={str(p.relative_to(BASE)):p.read_bytes()for p in BASE.rglob('*')if p.is_file()and p.suffix in('.py','.json','.txt','.parm')and '__pycache__'not in p.parts}
 original={n:sha(b)for n,b in files.items()}
 candidate=files['candidate.py'].decode().replace('MIB=2**20;CAP=20*MIB;','MIB=2**20;CAP=22*MIB;')
 candidate=patch(candidate,"  new='native/nativejournal17/';expected=", "  fresh=receipt.get('freshRegistry17Authorized')is True\n  new='planning/betaandroid01/native/'if fresh else'native/nativejournal17/';expected=")
 candidate=patch(candidate,"  if type(pins)is not dict or set(pins)!=expected:","  if fresh:expected.add(new+'src/vn/rtr/aeris/mission/FreshRegistryReceiver17.java')\n  if type(pins)is not dict or set(pins)!=expected:")
 candidate=patch(candidate,"safe_relative(member.name,'native/nativejournal17/')","safe_relative(member.name,'planning/betaandroid01/native/'if receipt.get('freshRegistry17Authorized')is True else'native/nativejournal17/')")
 # Fresh variant must match the held builder's exact source set and genesis.
 candidate=patch(candidate," if type(pins)is dict and any("," if receipt.get('freshRegistry17Authorized')is True:\n  from .fresh_contract import verify_fresh_native\n  verify_fresh_native(receipt,archive,apk)\n if type(pins)is dict and any(")
 files['candidate.py']=candidate.encode()
 product=files['product_inputs.py'].decode().replace("'planning/betarc01/runtime/product-companion-rc01.mjs':'planning/betarc01/active/companion.mjs'","'planning/betarc01/runtime/product-companion-rc01.mjs':'planning/betaandroid01/runtime/companion.mjs'")
 files['product_inputs.py']=product.encode()
 roles=files['release_plan_h13.py'].decode();roles=patch(roles,"ROLE_NAMES=('sdk-first'","ROLE_NAMES=('fresh-install','sdk-first'")
 roles=patch(roles,"else'forensic'if name=='forensic'","else'forensic'if name in('forensic','fresh-install')")
 files['release_plan_h13.py']=roles.encode()
 plan=json.loads(files['assets/release-plan-h13.json']);plan['roles']['fresh-install']={'slot':'m1905','run':'beta-rc01-fresh-install01','kind':'forensic','driver':'forensic','seconds':180,'remainingGenerations':0,'newGenerations':0,'archiveBoundary':'NO_ARCHIVE_AFTER_POSSIBLY_UNRESOLVED_NATIVE_FAULT','repairOf':None}
 files['assets/release-plan-h13.json']=(json.dumps(plan,sort_keys=True,separators=(',',':'))+'\n').encode()
 runtime=files['product_runtime.py'].decode();runtime=patch(runtime,';self.guardian.start(argv)\n',"\n  if self.root.name=='m1905':\n   from planning.betaandroid01.fresh.guarded_transport import start_guardian\n   start_guardian(self,argv)\n  else:self.guardian.start(argv)\n")
 runtime=patch(runtime,"role_name in('sdk-first','sdk-second','unused-maintenance','used-maintenance','forensic')","role_name in('sdk-first','sdk-second','unused-maintenance','used-maintenance','forensic','fresh-install')")
 runtime=patch(runtime,"  if role_name=='forensic':\n   from .forensic_h13", "  if role_name=='fresh-install':\n   from .fresh_contract import verify_fresh_cold_close\n   verify_fresh_cold_close(self,proof)\n  elif role_name=='forensic':\n   from .forensic_h13")
 files['product_runtime.py']=runtime.encode()
 policy=json.loads(files['assets/resource-policy.json'])
 policy['campaign']['newIsolatedAPKAndArchiveReserve']=22*2**20;policy['campaign']['taskHardPeakBytes']+=2*2**20
 for c in policy['cases'].values():
  b=c['budget'];assert b['categories']['newIsolatedAPKAndArchiveReserve']==20*2**20
  b['categories']['newIsolatedAPKAndArchiveReserve']=22*2**20;b['requiredFreeBytes']+=2*2**20;b['taskHardPeakBytes']+=2*2**20
 files['assets/resource-policy.json']=(json.dumps(policy,sort_keys=True,separators=(',',':'))+'\n').encode()
 # Only the runtime package is copied (about2MiB), never the project.
 for n,b in files.items():
  p=DEST/n;p.parent.mkdir(parents=True,exist_ok=True);p.open('xb').write(b)
 fresh=HERE/'fresh';fresh.mkdir(exist_ok=False)
 for name in('admission.py','avd_gate.py','guarded_transport.py','runner.py','replay.py'):
  raw=(R/'planning/betarc01/fresh-registry17'/name).read_bytes()
  if name=='guarded_transport.py':
   s=raw.decode();s=patch(s,'receiver = HERE / "FreshRegistryReceiver17.java"','receiver = HERE.parent / "native/src/vn/rtr/aeris/mission/FreshRegistryReceiver17.java"')
   # The private read-only observer must be joined on success and failure.
   a=s.index('    device.live_check = owner.check',s.index('def run_owned('));s=s[:a]+'    try:\n'+''.join('    '+line if line.strip()else line for line in s[a:].splitlines(keepends=True))+'    finally:\n        device.close_observer()\n';raw=s.encode()
  (fresh/name).open('xb').write(raw)
 report={'format':'aeris-betaandroid01-runtime-stage','originalSourcePins':{str(BASE.relative_to(R)/Path(n)):h for n,h in original.items()},'stagedSourcePins':{str((DEST/n).relative_to(R)):sha(b)for n,b in files.items()},'originalBytesChanged':False,'wholeProjectCopied':False,'copiedBytes':sum(map(len,files.values()))}
 (R/'evidence/betaandroid01/runtime-stage01.json').open('x').write(json.dumps(report,indent=2)+'\n')
 print(json.dumps({'files':len(files),'bytes':report['copiedBytes'],'runtime':str(DEST.relative_to(R))}))
if __name__=='__main__':main()
