"""Actual original cold joins + new changed-state adversarial tests, no SDK/AP."""
from pathlib import Path
import copy,hashlib,io,json,os,subprocess,sys,tarfile,tempfile,unittest
from unittest.mock import patch
B=Path(__file__).resolve().parent;R=B.parents[2];os.environ['AERIS_REPOSITORY_ROOT']=str(R);sys.path[:0]=[str(B/'source'),str(R)]
from planning.betarc01.continuation_h13 import anchor as h
from aeris_runtime.release_plan_h13 import slot,plan
from aeris_runtime.once_reader import read_ref,read_receipts
from aeris_runtime.reconcile_h13 import require_qualification
RAW=R/h.M801;SHA=h.M801_SHA;ASSET=h.asset();G105=R/h.G105/'android-api';SNAP=h.decode(read_ref(G105,read_receipts(G105,'request')[2]['snapshotRef']))
KW={'source_candidate':'a'*64,'native_apk_sha':ASSET['APKSHA256'],'native_source_sha':ASSET['nativeSourceSHA256']}
def changed_tar(dst,mode):
 with tarfile.open(RAW,'r:')as old,tarfile.open(dst,'w',format=tarfile.GNU_FORMAT)as new:
  for m in old:
   n=m.name.rstrip('/');raw=None if m.isdir()else old.extractfile(m).read();m=copy.copy(m)
   if mode=='missingDTO'and n==ASSET['additionalFiles'][2]:continue
   if mode=='missingJournal'and n==ASSET['additionalFiles'][0]:continue
   if n=='files/betasim-workspace01/HEAD':
    if mode=='mode':m.mode=0o644
    elif mode=='uid':m.uid=1000
    elif mode=='gid':m.gid=1000
    elif mode=='workspace':raw=raw.replace(b'1 ',b'2 ',1)
   if n==h.INDEX and mode=='registry':raw=raw[:-1]+b'x'
   if raw is not None:m.size=len(raw)
   new.addfile(m,None if raw is None else io.BytesIO(raw))
  if mode=='extra':m=tarfile.TarInfo('files/unexpected.txt');m.mode=0o600;m.uid=m.gid=10141;m.size=1;new.addfile(m,io.BytesIO(b'x'))
 return hashlib.sha256(dst.read_bytes()).hexdigest()
class ContinuationH11(unittest.TestCase):
 def test_genuine_m801_originals_g103_g105_status_and_registry_replay(self):
  v=h.source_replay();self.assertEqual(len(v['table']['files']),83);self.assertEqual(len(v['table']['directories']),9);self.assertEqual(v['observationProof']['count'],6);self.assertEqual(v['registryProof']['counters']['committedGenerations'],10);self.assertEqual(len(v['closedUnused']),2)
 def test_actual_current_raw_and_framing_equivalent_export_conserve_all_metadata(self):
  v=h.reconcile(RAW,SHA,**KW);self.assertFalse(v['historicalG105Accepted']);self.assertFalse(v['authorityRestorable']);self.assertEqual(v['fileCount'],83)
  with tempfile.TemporaryDirectory(prefix='h11-',dir=B)as d:
   p=Path(d)/'fresh-export.tar';digest=changed_tar(p,'unchanged');self.assertEqual(h.reconcile(p,digest,**KW)['fileTableSHA256'],v['fileTableSHA256'])
 def test_old75_file_snapshot_cannot_be_reused_as_current(self):
  p=R/h.G105/'native-restart-metadata.tar'
  with self.assertRaisesRegex(ValueError,'CURRENT_COMPLETE83FILE'):h.reconcile(p,hashlib.sha256(p.read_bytes()).hexdigest(),**KW)
 def test_cold_tampering_missing_extra_metadata_workspace_registry_all_refused(self):
  with tempfile.TemporaryDirectory(prefix='h11-',dir=B)as d:
   for mode in ['missingDTO','missingJournal','mode','uid','gid','workspace','registry','extra']:
    p=Path(d)/(mode+'.tar');digest=changed_tar(p,mode)
    with self.subTest(mode=mode),self.assertRaises(ValueError):h.reconcile(p,digest,**KW)
 def test_wrong_raw_sha_native_source_apk_and_candidate_type_refused(self):
  with self.assertRaises(ValueError):h.reconcile(RAW,'0'*64,**KW)
  for field in KW:
   k=dict(KW);k[field]=True if field=='source_candidate'else'0'*64
   with self.subTest(field=field),self.assertRaises(ValueError):h.reconcile(RAW,SHA,**k)
 def test_source_status_flags_refuse_unknown_or_unclosed_zero_input(self):
  h._closed_unused(SNAP,h.MAGIC)
  for field,value in [('closed',False),('configured',True),('failed',True),('pending',True),('closeRequested',False),('workerTerminated',False),('ioReservations',1),('terminalReleaseUnknown',{}),('sequence',1)]:
   s=copy.deepcopy(SNAP);s['input'][field]=value
   with self.subTest(field=field),self.assertRaises(ValueError):h._closed_unused(s,h.MAGIC)
 def test_source_original_map_drift_refused_without_editing_any_original(self):
  original=Path.read_bytes;target=R/'evidence/betarc01/m801/reports/forensic-capture-h10.json'
  def read(p):return original(p)+b' 'if p==target else original(p)
  with patch.object(Path,'read_bytes',read),self.assertRaisesRegex(ValueError,'ORIGINAL_INPUT_SHA'):h.asset()
 def test_foreign_or_old_sdk_qualification_cannot_authorize_new_case(self):
  # The scope rejects non-evidence paths before parsing any fake acceptance.
  with tempfile.TemporaryDirectory(prefix='h11-',dir=B)as d:
   p=Path(d)/'old-proof.json';p.write_text('{}\n')
   with self.assertRaises(ValueError):require_qualification(p,hashlib.sha256(p.read_bytes()).hexdigest(),'a'*64)
 def test_shared_state_asset_descriptor_exact_and_future_counts(self):
  d=h.state_descriptor();self.assertEqual(d['state'],ASSET['state']);self.assertEqual(d['assetSHA256'],hashlib.sha256((B/'source/aeris_runtime/assets/continuation-m801-originals.json').read_bytes()).hexdigest());self.assertEqual(d['state']['lifetimeGenerations']+d['state']['newCaseMaximumGenerations'],12)
 def test_actual_node_shared_asset_and_terminal_closed_unused_predicates(self):
  with tempfile.TemporaryDirectory(prefix='h11-node-',dir=B)as d:
   root=Path(d);logical='aeris_runtime/assets/continuation-m801-originals.json';p=root/'source'/logical;p.parent.mkdir(parents=True);raw=(B/'source'/logical).read_bytes();p.write_bytes(raw);planraw=(B/'source/aeris_runtime/assets/release-plan-h13.json').read_bytes();(root/'source/aeris_runtime/assets/release-plan-h13.json').write_bytes(planraw);m={'sourceSHA256':{logical:hashlib.sha256(raw).hexdigest(), 'aeris_runtime/assets/release-plan-h13.json':hashlib.sha256((B/'source/aeris_runtime/assets/release-plan-h13.json').read_bytes()).hexdigest()}};encoded=json.dumps(m,sort_keys=True,separators=(',',':'));manifest=root/'candidate.json';manifest.write_text(encoded+'\n');descriptor={'context':{'run':plan()['roles']['native-gate']['run']},'releasePlanH13':{'role':'native-gate','assetSourcePath':'aeris_runtime/assets/release-plan-h13.json','assetSHA256':hashlib.sha256(planraw).hexdigest()},'candidateSHA256':hashlib.sha256(encoded.encode()).hexdigest(),'continuationH11':h.state_descriptor(),'native':{'APK_SHA256':ASSET['APKSHA256'],'sourceSHA256':ASSET['nativeSourceSHA256']}}
   q=subprocess.run(['/usr/local/bin/node',str(B/'test-state-h13.mjs'),'--manifest',str(manifest)],input=json.dumps({'descriptor':descriptor,'snapshot':SNAP}).encode(),cwd=R,capture_output=True,timeout=10);self.assertEqual(q.returncode,0,q.stderr.decode());v=json.loads(q.stdout);self.assertEqual(v['checks'],24);self.assertFalse(v['flightAcceptance'])
 def test_source_guard_values_and_new_scope_paths_unchanged(self):
  from aeris_runtime import candidate,metadata_budget,rc01,mission16
  from aeris_runtime.product_writer import RPC_NS,MAX_PAYLOAD
  self.assertEqual((candidate.CAP,metadata_budget.CAP,RPC_NS,MAX_PAYLOAD),(20*2**20,100*2**20,200000000,65536));self.assertEqual(metadata_budget.observer_envelope()['totalFutureBytes'],60686336);self.assertEqual(len(candidate.artifact_roots(R/'evidence/nativejournal17/candidates')),11)
  self.assertEqual(rc01.generation_forecast(2,slot('native-gate'),remaining_generations=0)['projectedMaximumActive'],6);self.assertEqual(mission16.SLOTS[slot('forensic')],180)
if __name__=='__main__':unittest.main(verbosity=2)
