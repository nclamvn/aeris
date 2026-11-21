"""Public preview -> unchanged selected campaign/Inventory; no actor grant.
The proposed package-aware alias keeps its REAL source path and SHA. Neither
native signature nor selected-candidate module-origin qualification is implied.
"""
from pathlib import Path
from unittest.mock import patch
import hashlib,importlib,importlib.util,json,os,sys,types,unittest
HERE=Path(__file__).resolve().parent;AREA=HERE.parent;ROOT=AREA.parents[2]
C0='e91bfcc3e377fb18a23f389cf07301e0144884ae8bd177c14a2ca61b69ff5939';CANDIDATE=ROOT/'evidence/nativejournal17/candidates'/C0
sys.path[:0]=[str(CANDIDATE/'source'),str(ROOT)];sys.dont_write_bytecode=True
os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT),AERIS_CANDIDATE_DIR=str(CANDIDATE),AERIS_CANDIDATE_SHA256=C0)
O=importlib.import_module('aeris_runtime.preview10');M=importlib.import_module('aeris_runtime.metadata_campaign');I=importlib.import_module('aeris_runtime.inventory');G=importlib.import_module('aeris_runtime.integrated_release')
NAME='aeris_runtime.preview_inventory18_independent';SPEC=importlib.util.spec_from_file_location(NAME,AREA/'preview10.py');P=importlib.util.module_from_spec(SPEC);sys.modules[NAME]=P;SPEC.loader.exec_module(P)

class PreviewIndependent(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.config=G.config();cls.evidence=ROOT/'evidence/betarc01/m4001';cls.spec=ROOT/cls.config['profileSpec'];cls.kw=(CANDIDATE,C0,cls.evidence,ROOT/'planning/betarc01',cls.spec)
  cls.base_sha=hashlib.sha256(Path(O.__file__).read_bytes()).hexdigest();cls.proposed_sha=hashlib.sha256(Path(P.__file__).read_bytes()).hexdigest()
  cls.watch_paths=[CANDIDATE/'candidate.json',Path(O.__file__),Path(M.__file__),Path(I.__file__),cls.spec,ROOT/'evidence/betasim-g3-life/runtime-genesis17-terminal.json']
  for home in(ROOT/'evidence/betasim-g3-life/runtime-genesis17',ROOT/'.local/betaintegrated01/betasim-runtime-genesis17'):
   if home.exists():cls.watch_paths.extend(p for p in home.rglob('*')if p.is_file())
  cls.before=cls.fingerprint();assert not cls.evidence.exists()
 @classmethod
 def fingerprint(cls):
  return {str(p):(p.stat().st_dev,p.stat().st_ino,p.stat().st_size,p.stat().st_mtime_ns,p.stat().st_blocks,hashlib.sha256(p.read_bytes()).hexdigest())for p in cls.watch_paths}
 @classmethod
 def tearDownClass(cls):
  if cls.before!=cls.fingerprint():raise AssertionError('SELECTED_SOURCE_PROFILE_OR_EVIDENCE_MUTATED')
  if cls.evidence.exists():raise AssertionError('PREVIEW_CREATED_CASE')
 def test_original_public_preview_reproduces_exact_inventory_none_refusal(self):
  with self.assertRaisesRegex(ValueError,'COLD_EXACT_SELECTED_INVENTORY'):O.preview(*self.kw)
 def public_observed(self,rows=None):
  created=[];observed=[];actual_class=P.Inventory;actual_future=M.future_preview
  def make(*a,**kw):
   value=actual_class(*a,**kw);created.append(value);return value
  def project(slot,current,*,inventory=None):
   value=actual_future(slot,current,inventory=inventory);observed.append((slot,current,inventory,value));return value
  with patch.object(P,'Inventory',side_effect=make),patch.object(M,'future_preview',side_effect=project):
   if rows is None:result=P.preview(*self.kw)
   else:
    with patch.object(P,'avd_allocations',return_value=rows):result=P.preview(*self.kw)
  self.assertEqual(len(created),1);self.assertEqual(len(observed),1);self.assertIs(observed[0][2],created[0]);self.assertIs(type(created[0]),I.Inventory)
  return result,created[0],observed[0]
 def test_proposed_public_api_same_instance_and_authoritative_cut_arithmetic(self):
  result,inventory,row=self.public_observed();slot,oldcurrent,passed,projection=row;cold=projection['coldCut']
  self.assertEqual(Path(P.__file__),AREA/'preview10.py');self.assertNotEqual(Path(P.__file__),Path(O.__file__));self.assertEqual(P.preview.__module__,NAME)
  self.assertEqual(result['metadataCurrentBytes'],cold['currentBytes']);self.assertEqual(result['inventory']['metadataBytes'],cold['currentBytes']);self.assertEqual(result['metadataColdCutSHA256'],cold['filesystemCut'].identity)
  baseline_charge=((result['baselinePublicationBytes']+4095)//4096)*4096+8192
  self.assertEqual(result['baselineUnpublishedFutureBytes'],baseline_charge);self.assertEqual(result['baselineAllocationUpperBound'],baseline_charge)
  self.assertEqual(result['metadataFutureIncludingClosureAndLedger'],projection['futureBytes']+baseline_charge)
  self.assertEqual(result['metadataAdmitted'],projection['admitted']and result['metadataCurrentBytes']+result['metadataFutureIncludingClosureAndLedger']<=result['metadataCap'])
  self.assertEqual(result['metadataHeadroom'],result['metadataCap']-result['metadataCurrentBytes']-result['metadataFutureIncludingClosureAndLedger']);self.assertNotIn('metadataOriginals',result['inventory'])
  self.assertFalse(result['actorsStarted']);self.assertFalse(result['slotCreated']);self.assertFalse(result['ledgerConstructed']);self.assertTrue(result['artifactAdmitted']);self.assertTrue(result['diskAdmitted'])
  with self.assertRaisesRegex(ValueError,'CUT_STALE_OR_MIXED_ACTUAL'):M.read_cut(inventory,'fresh-install',expected_current=cold['currentBytes']+4096)
 def test_exact_inventory_types_and_overridden_scan_are_refused_without_callbacks(self):
  cfg=json.loads(self.spec.read_bytes());avd=Path(cfg['AVD']);rows=I.avd_allocations(avd)
  baseline={'format':'aeris-runtime-avd-baseline','version':1,'path':str(avd.resolve()),'observedHostNs':1,'allocatedBytes':sum(x['allocatedBytes']for x in rows.values()),'fileAllocations':rows,'growthPolicy':'SUM_POSITIVE_PER_PATH_DEVICE_INODE_NO_CONTRACTION_OFFSET'}
  def make(cls=I.Inventory):return cls(self.evidence,ROOT/'planning/betarc01',avd,baseline,artifact_root=CANDIDATE.parent,preview=True)
  class Subclass(I.Inventory):pass
  class Foreign:pass
  for bad in(None,{},Foreign(),make(Subclass)):
   with self.subTest(value=type(bad).__name__):
    with self.assertRaisesRegex(ValueError,'COLD_EXACT_SELECTED_INVENTORY'):M.future_preview('m4001',0,inventory=bad)
  for name in('__call__','cold_control_snapshot'):
   with self.subTest(override=name):
    obj=make();calls=[]
    def evil(*a,**kw):calls.append(True);raise AssertionError('OVERRIDDEN_SCAN_EXECUTED')
    setattr(obj,name,types.MethodType(evil,obj))
    with self.assertRaisesRegex(ValueError,'COLD_NO_INSTANCE_SCAN_OVERRIDE'):M.future_preview('m4001',0,inventory=obj)
    self.assertEqual(calls,[])
 def test_actual_publisher_unicode_alignment_and_original_128k_guard(self):
  from pilot.betaintegrated01.runtime.ap_stage import canonical
  for target in(4095,4096,4097,8191,8192,8193,131071,131072,131073):
   base={'fileAllocations':{'đường-dẫn-é':{'allocatedBytes':17,'device':23,'inode':41}},'padding':''}
   overhead=len(json.dumps(base,sort_keys=True,separators=(',',':'),allow_nan=False).encode())+1;base['padding']='x'*(target-overhead)
   expected=json.dumps(base,sort_keys=True,separators=(',',':'),allow_nan=False).encode()+b'\n';self.assertEqual(len(expected),target);self.assertEqual(expected,canonical(base)+b'\n')
   if target<=131072:self.assertEqual(P.baseline_publication_bytes(base),expected)
   else:
    with self.assertRaisesRegex(ValueError,'BOOTSTRAP_AVD_BASELINE128KiB'):P.baseline_publication_bytes(base)
   self.assertNotEqual(expected,json.dumps(base,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()+b'\n')
 def test_public_preview_unseen_unicode_allocation_data_keeps_future_once(self):
  # OS allocation DATA only. Real selected Inventory and both cold validators
  # remain unchanged; no fake method returns a PASS or changes a budget cap.
  rows={'é'*18000:{'allocatedBytes':4097,'device':731,'inode':991},'unseen-boundary':{'allocatedBytes':8193,'device':733,'inode':997}}
  result,inventory,row=self.public_observed(rows);projection=row[3];baseline=inventory.baseline
  expected=P.baseline_publication_bytes(baseline);self.assertGreater(len(expected),100000)
  charge=((len(expected)+4095)//4096)*4096+8192;self.assertEqual(result['baselinePublicationBytes'],len(expected));self.assertEqual(result['baselineUnpublishedFutureBytes'],charge)
  self.assertEqual(result['metadataCurrentBytes'],projection['coldCut']['currentBytes']);self.assertEqual(result['metadataFutureIncludingClosureAndLedger'],projection['futureBytes']+charge)
  self.assertEqual(result['retainedAVDActualAllocatedBytes'],12290);self.assertEqual(result['nativeLifetimeCounters'],'NOT_RESET; genuine native admission still required after authorized boot')
 def test_counterfactual_negative_projection_cannot_become_arithmetic_pass(self):
  # DATA-only negative: run the real selected projection, then deteriorate its
  # admission bit. Never mint a PASS, alter the cut or bypass a source validator.
  original=M.future_preview;observed=[]
  def deny(slot,current,*,inventory=None):
   actual=original(slot,current,inventory=inventory);observed.append(actual)
   return {**actual,'admitted':False}
  with patch.object(M,'future_preview',side_effect=deny):result=P.preview(*self.kw)
  self.assertEqual(len(observed),1);self.assertTrue(result['metadataCurrentBytes']+result['metadataFutureIncludingClosureAndLedger']<=result['metadataCap'])
  self.assertFalse(result['metadataColdModelAdmitted']);self.assertFalse(result['metadataAdmitted'])
  self.assertEqual(result['metadataCurrentBytes'],observed[0]['coldCut']['currentBytes']);self.assertEqual(result['metadataFutureIncludingClosureAndLedger'],observed[0]['futureBytes']+result['baselineAllocationUpperBound'])
 def test_nonintegrated_branch_data_preserves_legacy_public_arithmetic_and_guards(self):
  # Counterfactual legacy configuration DATA, never this candidate's real mode
  # or actor admission. Both APIs keep genuine selected Inventory/candidate,
  # source/artifact/native/disk checks; only the feature-branch flag is disabled.
  cfg=json.loads(self.spec.read_bytes());ascii_rows=I.avd_allocations(Path(cfg['AVD']));self.assertTrue(all(name.isascii()for name in ascii_rows))
  with patch.object(G,'enabled',return_value=False),patch.object(O,'avd_allocations',return_value=ascii_rows),patch.object(P,'avd_allocations',return_value=ascii_rows):
   old=O.preview(*self.kw);new=P.preview(*self.kw)
  for key in('metadataCurrentBytes','baselineAllocationUpperBound','metadataFutureIncludingClosureAndLedger','metadataCap','metadataAdmitted','metadataHeadroom','artifactUnionBytes','artifactCap','artifactAdmitted','diskAdmitted','retainedAVDActualAllocatedBytes','growthFromOldR08BaselineForDisclosureOnly','nativeLifetimeCounters'):
   self.assertEqual(new[key],old[key],key)
  self.assertEqual(new['baselineUnpublishedFutureBytes'],0);self.assertIsNone(new['metadataColdCutSHA256']);self.assertEqual(new['metadataCurrentBasis'],'LEGACY_BASELINE_ALLOWANCE_IN_CURRENT')

if __name__=='__main__':unittest.main()
