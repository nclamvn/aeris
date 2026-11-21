"""Read-only cold private capture, not qualification or journal recovery."""
from pathlib import Path
import base64,hashlib,json,re
from .fresh_qualification import anchor,original,need
from .once_reader import read_ref,read_receipts
from .release_plan_h13 import role_for_slot
from planning.betarc01.tar_profile_h7.reader import native_tar
from .paths import repository
import sys
_reader_path=str(repository()/'planning/nativejournal17')
sys.path.insert(0,_reader_path)
try:
 from planning.betaandroid02.archive_index import verify_archive_index
finally:sys.path.remove(_reader_path)
need_receiver=Path(sys.modules['receiver17'].__file__).resolve()==repository()/'planning/nativejournal17/receiver17.py'
if not need_receiver:raise ValueError('DOMAIN_FORENSIC_READER_SOURCE_ORIGIN')
from planning.betaandroid01.fresh import runner as P
def failure_anchor():
 from .paths import PACKAGE_ROOT,repository
 a=json.loads((PACKAGE_ROOT/'assets/domain-forensic-anchor.json').read_bytes())
 for name,h in a['sourcePins'].items():
  p=repository()/name;need(p.is_file()and not p.is_symlink()and sha(p)==h,'FAILED_G1_ORIGINAL_PIN:'+name)
 return a
MAXIMUM=64*2**20
NAMES=('native-restart-metadata.tar','native-journal17-after-first-close.tar')
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb')as f:
  for b in iter(lambda:f.read(65536),b''):h.update(b)
 return h.hexdigest()
def capture(root,ref,device,index):
 p=Path(ref['path']);need(p==root.parent/NAMES[index]and p.is_file()and not any(q.is_symlink()for q in[p,*p.parents])and 0<p.stat().st_size==ref['bytes']<=MAXIMUM and sha(p)==ref['sha256'],'FORENSIC_WHOLE_CAPTURE_SHA')
 r=json.loads(read_ref(root,ref['captureReceiptRef']));need(r in read_receipts(root,'diagnostic')and r['path']==str(p)and r['captureComplete']is True and r['failure']is None and type(r['exit'])is int and r['exit']==0 and r['fullOriginalFiles']is True and r['cleanupErrors']==[]and r['exportReservationRetained']is False and r['bytesRetained']==r['bytesAcceptedByWriter']==r['bytesObservedLowerBound']==p.stat().st_size and read_ref(root,r['stderrRef'])==b'','FORENSIC_ORIGINAL_CAPTURE')
 need(json.loads(read_ref(root,r['argvRef']))==[device.adb,'-s','emulator-5582',*P.TAR],'FORENSIC_READONLY_ROOT_TAR');return r

def inspect(path,digest,candidate):
 a=anchor();scan=native_tar(path,digest,allow_empty_active=True);proof=verify_archive_index(scan,a['registryHead'],source_candidate=candidate,archive_receivers={},fresh_authorization=a['authorizationSHA256']);rows={}
 # This second view follows only the already validated Registry17 event stream.
 raw=scan['inputOriginals']['files/product-input-registry17/highwater.aj17']
 for line in raw.splitlines()[1:]:
  f=line.decode().split('\t');fields=base64.b64decode(f[3]).decode().split('\t')
  if f[2]=='GEN_COMMIT':rows[fields[1]]={'generation':fields[1],'closed':False,'disposition':'OPEN'}
  elif f[2]=='CLOSE':rows[fields[0]].update(closed=True,disposition=fields[4])
 return {'format':'aeris-cold-registry-state-without-lifecycle-action','registryProof':proof,'journalStates':list(rows.values()),'allObservedJournalsClosed':all(v['closed']for v in rows.values()),'archiveDispatched':False,'resetDispatched':False,'G1Acceptance':False,'wholePrivateTARSHA256':digest,'inspectionOnly':True}

def verify_context(owner,v):
 a=anchor();need(role_for_slot(owner.root.name)[0]=='forensic'and v['format']=='aeris-domain-cold-forensic-observation'and v['candidateSHA256']==owner.digest and v['APKSHA256']==owner.manifest['native']['APK_SHA256']==a['APK_SHA256']and all(v[k]is False for k in('ActivityStarted','APStarted','APKInstalled','authorityRestorable','archiveDispatched','resetDispatched','G1Acceptance')),'FORENSIC_SCOPE')
 d=owner.case['device'];store=d.root;prep=json.loads(read_ref(store,v['preparationRef']));need(prep in read_receipts(store,'diagnostic')and prep['actualUID0']is True and prep['confirmation']=='READONLY_UID0_AND_SAME_KERNEL_BOOT_OBSERVED','FORENSIC_PREPARATION')
 boot=original(owner,v['refs']['boot'],list(P.BOOT))[1].decode().strip();need(re.fullmatch('[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}',boot)and boot==prep['kernelBootUUID']==v['kernelBootUUID']and boot!=failure_anchor()['priorKernelBootUUID'],'FORENSIC_BOOT')
 need(original(owner,v['refs']['profile'],list(P.PROFILE))[1].decode().strip()=='aeris-beta-m1'and original(owner,v['refs']['user'],['shell','am','get-current-user'])[1]==b'0\n','FORENSIC_PROFILE')
 need(original(owner,v['refs']['path'],list(P.PM_PATH))[1].decode().strip()=='package:'+a['baseAPK']and original(owner,v['refs']['apk'],['shell','sha256sum',a['baseAPK']])[1].decode().split()==[a['APK_SHA256'],a['baseAPK']],'FORENSIC_INSTALLED_APK')
 need(re.fullmatch(f'directory {a["privateUID"]} {a["privateUID"]} [1-9][0-9]*\n'.encode(),original(owner,v['refs']['stat'],['shell','sh','-c',P.PRIVATE_STAT])[1])is not None,'FORENSIC_ACTUAL_UID')
 before=original(owner,v['refs']['coldBefore'],['shell','sh','-c',P.COLD]);after=original(owner,v['refs']['coldAfter'],['shell','sh','-c',P.COLD]);need(before[1]==after[1]==b'ABSENT\n','FORENSIC_COLD_BOTH_ENDS');caps=[capture(store,x,d,i)for i,x in enumerate(v['captures'])];need(len(caps)==2 and before[0]['endedHostNs']<=caps[0]['startedHostNs']<=caps[0]['finishedHostNs']<=caps[1]['startedHostNs']<=caps[1]['finishedHostNs']<=after[0]['startedHostNs'],'FORENSIC_CAUSAL_EXPORTS')
 return caps

def verify_capture(owner,proof):
 need(type(proof)is dict and set(proof)=={'domainColdForensic'},'FORENSIC_TYPED_PROOF');v=proof['domainColdForensic'];verify_context(owner,v)
 need(v['captures'][0]['sha256']==v['captures'][1]['sha256']and v['captures'][0]['bytes']==v['captures'][1]['bytes'],'FORENSIC_TWO_ORIGINAL_READS_SAME');return {'rawCaptureComplete':True,'twoReadsByteIdentical':True,'wholePrivateTARSHA256':v['captures'][0]['sha256'],'inspectionOnly':True,'SDKQualificationClaimed':False,'G1Acceptance':False,'flightAcceptance':False}
