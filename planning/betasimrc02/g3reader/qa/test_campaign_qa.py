"""Independent campaign, accounting and pre-actor reader checks; no SDK actors."""
from pathlib import Path
import copy
import contextlib
import hashlib
import io
import json
import os
import sys
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
STAGE=ROOT/'planning/betasimrc02/g3reader/runtime/source'
sys.path[:0]=[str(STAGE),str(ROOT)]
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
from planning.betasimrc02.g3reader import root,reader_contract as reader

def sha(b):return hashlib.sha256(b).hexdigest()

def source_owner():
    graph=json.loads((STAGE/'aeris_runtime/assets/product-input-closure.json').read_bytes())
    native=json.loads((ROOT/'evidence/betaandroid01/fresh-native-build01.json').read_bytes())
    path=ROOT/reader.SPEC;raw=path.read_bytes()
    return SimpleNamespace(repo=ROOT,manifest={'label':'reader-qa-new-source-only',
        'productSourceSHA256':graph['pins'],'productInputClosure':graph,
        'native':{'sourcePins':native['sourcePins']}},spec_path=path,
        specSHA256=sha(raw),spec=json.loads(raw))

class GenuineRehearsalQA(unittest.TestCase):
    def test_actual_held_readers_receiver_spec_and_loaded_code(self):
        owner=source_owner()
        # No patch or spy replaces source_pin/read_index, no actor API called.
        proof=reader.rehearse(owner)
        self.assertEqual(proof['status'],'PASS_REAL_READERS_NOT_ANDROID_QUALIFICATION')
        self.assertEqual(len(proof['inputs']),8)
        self.assertTrue(proof['actualSourcePinAndReadIndex'])
        self.assertTrue(proof['runnerDynamicReplaySourceRead'])
        self.assertFalse(proof['actorStarted']);self.assertFalse(proof['executionAuthorized'])
        self.assertEqual({x['path'] for x in proof['inputs']},
                         {p for _,p in reader.MODULES}|{reader.RECEIVER,reader.SPEC})

    def test_registry_omission_cannot_hide_reader_self_verification(self):
        owner=source_owner()
        with patch.object(reader,'MODULES',reader.MODULES[:-1]):
            with self.assertRaises(ValueError):reader.rehearse(owner)

    def test_wrong_native_receiver_or_spec_pin_rejected_by_real_readers(self):
        owner=source_owner();owner.manifest=copy.deepcopy(owner.manifest)
        owner.manifest['native']['sourcePins'][reader.RECEIVER]='f'*64
        with self.assertRaisesRegex(ValueError,'RECEIVER|NATIVE'):reader.rehearse(owner)
        owner=source_owner();owner.specSHA256='f'*64
        with self.assertRaisesRegex(ValueError,'SPEC'):reader.rehearse(owner)

    def test_missing_selected_source_pin_rejects_with_no_profile_or_process(self):
        owner=source_owner();owner.manifest=copy.deepcopy(owner.manifest)
        relative='planning/betaandroid01/fresh/runner.py'
        owner.manifest['productSourceSHA256'].pop(relative)
        # Preserve equality of the two exact maps, then real reader rejects.
        owner.manifest['productInputClosure']['pins'].pop(relative,None)
        with self.assertRaisesRegex(ValueError,'BOOTSTRAP_MODULE_NOT_HELD'):
            reader.rehearse(owner)

    def test_guardian_hook_runs_real_reader_rejection_before_start(self):
        owner=source_owner();owner.guardian=SimpleNamespace(start=lambda *a:None)
        with patch.object(owner.guardian,'start') as actor, \
             patch.object(reader.protocol,'__file__',str(ROOT/'wrong-source-origin.py')):
            with self.assertRaisesRegex(ValueError,'MODULE_ORIGIN'):
                reader.adapter.start_guardian(owner,[])
            actor.assert_not_called()

    def test_root_real_reader_rejects_before_history_profile_authorization_dispatch(self):
        from aeris_runtime import candidate,entry,product_inputs
        from planning.betasimrc02.g3reader import profile
        from aeris_runtime import release_plan_h13
        owner=source_owner();selected=ROOT/'evidence/nativejournal17/candidates'/('a'*64)
        argv=[str(ROOT/'planning/betasimrc02/g3reader/root.py'),'--candidate',str(selected),
              '--candidate-sha','a'*64,'--role','fresh-install']
        with patch.object(sys,'argv',argv), \
             patch.object(candidate,'load',return_value=owner.manifest), \
             patch.object(entry,'module_origin_receipt',return_value={}), \
             patch.object(reader.protocol,'__file__',str(ROOT/'wrong-source-origin.py')), \
             patch.object(root,'historical_gate') as history, \
             patch.object(profile,'provision') as provision, \
             patch.object(root.runpy,'run_path') as dispatch, \
             patch.object(release_plan_h13,'require_execution') as auth, \
             patch.object(root.subprocess,'Popen') as process:
            with self.assertRaisesRegex(ValueError,'MODULE_ORIGIN'):root.main()
            for actor in [history,provision,dispatch,auth,process]:actor.assert_not_called()

class CampaignInvariantQA(unittest.TestCase):
    def test_new_plan_changes_only_declared_identity_fields(self):
        from aeris_runtime.integrated_release import config
        current=config();old=json.loads((ROOT/'planning/betasimrc02/g3gate/runtime/source/aeris_runtime/assets/integrated-release.json').read_bytes())
        self.assertEqual(current['guards'],old['guards'])
        for k in ['artifactCapBytes','metadataCapBytes','repairReserve','automaticRetries','automaticArchive','authorityRestorable','format','version']:
            self.assertEqual(current[k],old[k])
        self.assertEqual(current['metadataRoot'],'evidence/betarc01/release-g3-reader')
        self.assertEqual(current['profileHome'],'.local/betaintegrated01/betasim-g3-reader')
        self.assertEqual(current['profileSpec'],reader.SPEC)
        self.assertEqual(len(current['steps']),21)
        for before,after in zip(old['steps'],current['steps']):
            for k in before.keys()-{'slot','run'}:self.assertEqual(before[k],after[k])
            self.assertEqual(after['slot'],before['slot'].replace('m26','m27').replace('g5','g6'))
            self.assertTrue(after['run'].startswith('beta-rc01-rdr-'))
        self.assertNotIn('m2601',{s['slot']for s in current['steps']})

    def test_guard_contract_and_original_failed_slot_byte_preservation(self):
        from aeris_runtime.pipeline_contract import require_closed_contract
        proof=require_closed_contract();self.assertTrue(proof['allOtherRuntimeGatesStillRequired'])
        old=json.loads((ROOT/'evidence/betasim-g3-gate/failure-readback01.json').read_bytes())
        self.assertEqual(len(old['slotFiles']),38)
        for n,v in old['slotFiles'].items():
            self.assertEqual(sha((ROOT/n).read_bytes()),v['sha256'])
        base=json.loads((ROOT/'planning/betasimrc02/g3gate/derivation02.json').read_bytes())
        for n,h in base['sourceSHA256'].items():
            self.assertEqual(sha((ROOT/'planning/betasimrc02/g3gate/runtime/source'/n).read_bytes()),h)

class ActualMetadataQA(unittest.TestCase):
    def fixture(self,base):
        from aeris_runtime import inventory
        repo=Path(base);e=repo/'evidence/betarc01/g601';planning=repo/'planning/betarc01';avd=repo/'avd'
        for p in [e,planning,avd,repo/'aeris_runtime',repo/'native/mission-runtime',repo/'native/betasim-integrated01',repo/'native/betasim-application09']:
            p.mkdir(parents=True,exist_ok=True)
        obj=object.__new__(inventory.Inventory)
        obj._scan_local=threading.local();obj.evidence=e;obj.planning=planning;obj.avd=avd
        obj.history=();obj.preview=False;obj.artifact_root=e/'candidates';obj.native=None
        obj.baseline={'fileAllocations':{}};obj.selected_input_names=()
        return inventory,repo,obj

    def test_failed_slot_and_both_diagnostics_charge_current_metadata(self):
        from aeris_runtime import input_roles10
        with tempfile.TemporaryDirectory(prefix='codex-tmp-reader-metadata-qa-20261108-',dir=HERE)as d:
            inv,repo,obj=self.fixture(d)
            with patch.object(inv,'repository',return_value=repo),patch.object(inv,'artifact_roots',side_effect=lambda p:(p,)),patch.object(input_roles10,'inputs',return_value=[]):
                before=obj()['metadataBytes'];files=[]
                for n,body in [('evidence/betarc01/m2601/failure.json',b'failure retained'),('evidence/betasim-g3-gate/old-check.json',b'x'*4097),('evidence/betasim-g3-reader/new-check.json',b'new diagnosis')]:
                    p=repo/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(body);files.append(p)
                after=obj()
                self.assertEqual(after['metadataBytes']-before,sum(p.stat().st_blocks*512 for p in files))
                self.assertEqual(after['historicalMetadataBytesDisclosedNotCurrentQuota'],0)

    def test_new_arbitrary_prelude_and_diagnostic_alias_rejected(self):
        with tempfile.TemporaryDirectory(prefix='codex-tmp-reader-metadata-qa-20261108-',dir=HERE)as d:
            inv,repo,obj=self.fixture(d)
            (repo/'evidence/betarc01/release-arbitrary').mkdir()
            with patch.object(inv,'repository',return_value=repo),self.assertRaisesRegex(ValueError,'UNDECLARED_PRELUDE_ROOT'):obj()
        with tempfile.TemporaryDirectory(prefix='codex-tmp-reader-metadata-qa-20261108-',dir=HERE)as d:
            inv,repo,obj=self.fixture(d)
            p=repo/'evidence/betasim-g3-reader';p.symlink_to(repo/'avd',target_is_directory=True)
            with patch.object(inv,'repository',return_value=repo),self.assertRaises(ValueError):obj()

if __name__=='__main__':unittest.main()
