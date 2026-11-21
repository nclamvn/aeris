"""Focused mock dispatch/accounting checks. No Android, SDK, AP or packaging."""
from pathlib import Path
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
STAGE=HERE/'runtime/source'
sys.dont_write_bytecode=True
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
sys.path[:0]=[str(STAGE),str(ROOT)]
from planning.betasimrc02.g3gate import root,derive


class Derivation(unittest.TestCase):
    def test_inventory_patch_requires_exact_original_preimage(self):
        with self.assertRaisesRegex(ValueError,'EXACT_INVENTORY_PREIMAGE'):
            derive.inventory_bytes(b'not the held original')

    def test_new_source_map_is_finite_three_file_derivation(self):
        record=json.loads((HERE/('derivation02.json'if(HERE/'derivation02.json').exists()else'derivation01.json')).read_bytes())
        self.assertEqual(record['derivedFiles'],182)
        self.assertEqual(record['changedFiles'],[
            'aeris_runtime/assets/pipeline-writer-pins.json',
            'aeris_runtime/assets/product-input-closure.json','aeris_runtime/inventory.py'])
        self.assertEqual(len(record['newEntryPoints']),8)
        for name,digest in record['baseSourceSHA256'].items():
            self.assertEqual(hashlib.sha256((derive.BASE/Path(*Path(name).parts[1:])).read_bytes()).hexdigest(),digest)
        self.assertFalse(record['candidateCreated'])
        self.assertFalse(record['AndroidStarted'])

    def test_staged_runtime_contract_and_guard_values(self):
        from aeris_runtime.pipeline_contract import require_closed_contract
        from aeris_runtime.integrated_release import config
        p=require_closed_contract()
        self.assertEqual(p['sourceFiles'],182)
        self.assertTrue(p['allOtherRuntimeGatesStillRequired'])
        self.assertEqual(config()['guards'],{
            'hostHealthMs':100,'writerMs':200,'inputFreshnessMs':250,
            'speedup':1,'catchupCapMs':500,'diskFloorBytes':10*2**30,
            'dropFrames':False,'fsyncBeforeSensor':True})


class Dispatch(unittest.TestCase):
    def invoke(self,name,*,hold=False,deny_budget=False,missing_driver=False,
               history_failure=False,extra=(),inspect=False):
        from aeris_runtime import candidate,entry,product_inputs,pipeline_contract,release_plan_h13
        from planning.betasimrc02.g3live import admission,profile
        selected=ROOT/'evidence/nativejournal17/candidates'/('a'*64)
        drivers=[HERE/'root.py',HERE/'fresh.py',ROOT/'planning/betaandroid02/runtime/sdk.py',
            ROOT/'planning/betaandroid02/runtime/native.py',ROOT/'planning/betasimrc02/runtime/archive.py',
            ROOT/'planning/betasimrc02/g3live/owner.py',ROOT/'planning/betasimrc02/g3live/reboot_owner.py']
        graph={'pins':{str(p.relative_to(ROOT)):root.digest(p)for p in drivers}}
        if missing_driver:graph['pins'].pop(str((HERE/'fresh.py').relative_to(ROOT)))
        argv=[str(HERE/'root.py'),'--candidate',str(selected),'--candidate-sha','a'*64,
            '--role',name,'--execute-authorization','mock-auth',
            '--execute-authorization-sha','b'*64,*extra]
        if inspect:argv+=['--inspect']
        with contextlib.ExitStack()as stack:
            stack.enter_context(patch.object(sys,'argv',argv))
            stack.enter_context(patch.object(candidate,'load',return_value={
                'label':'betasim-rc02-code-mock-hold'if hold else'new-test-qualification',
                'productInputClosure':graph}))
            stack.enter_context(patch.object(entry,'module_origin_receipt',return_value={}))
            stack.enter_context(patch.object(product_inputs,'validate',return_value=graph))
            stack.enter_context(patch.object(pipeline_contract,'require_closed_contract',return_value={}))
            hist=stack.enter_context(patch.object(root,'historical_gate',
                side_effect=ValueError('mock-history-failure')if history_failure else None,
                return_value={'historicalEligibilityOnly':True,'actorsAuthorized':False}))
            budget=stack.enter_context(patch.object(admission,'assess',return_value={
                'diskWholeAdmitted':not deny_budget,'artifactWholeAdmitted':True,
                'metadataSourceInventoryAdmitted':True,'currentHostMetadataBytes':0,
                'futureSharedMetadataBytes':0,'metadataCapBytes':100*2**20}))
            auth=stack.enter_context(patch.object(release_plan_h13,'require_execution'))
            provision=stack.enter_context(patch.object(profile,'provision'))
            run=stack.enter_context(patch.object(root.runpy,'run_path'))
            stream=stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
            error=None
            try:root.main()
            except BaseException as caught:error=caught
            return {'error':error,'history':hist.call_count,'budget':budget.call_count,
                'auth':auth.call_count,'profile':provision.call_count,'run':run.call_count,
                'argv':list(sys.argv),'output':stream.getvalue()}

    def test_all21_roles_dispatch_exact_plan_no_implicit_retry(self):
        from aeris_runtime.integrated_release import roles
        rows=roles()
        self.assertEqual(len(rows),21)
        for name,row in rows.items():
            with self.subTest(role=name):
                result=self.invoke(name)
                self.assertIsNone(result['error'])
                self.assertEqual(result['history'],1)
                self.assertEqual(result['auth'],1)
                self.assertEqual(result['run'],1)
                self.assertEqual(result['profile'],int(name=='fresh-install'))
                if row['driver']=='owner':
                    argv=result['argv']
                    self.assertEqual(argv[argv.index('--campaign-slot')+1],row['slot'])
                    self.assertEqual(argv[argv.index('--seconds')+1],str(row['seconds']))

    def test_old_code_mock_candidate_cannot_relabel_via_cli(self):
        r=self.invoke('fresh-install',hold=True)
        self.assertIsInstance(r['error'],SystemExit)
        self.assertEqual((r['history'],r['auth'],r['profile'],r['run']),(0,0,0,0))

    def test_missing_held_fresh_driver_stops_before_any_profile(self):
        r=self.invoke('fresh-install',missing_driver=True)
        self.assertIn('HELD_DRIVER',str(r['error']))
        self.assertEqual((r['history'],r['auth'],r['profile'],r['run']),(0,0,0,0))

    def test_role_identity_override_rejected(self):
        for extra in [('--seconds','760'),('--campaign-slot','g541'),('--spec','other'),
                      ('--role','integrated')]:
            r=self.invoke('fresh-install',extra=extra)
            self.assertIsNotNone(r['error'])
            self.assertEqual((r['history'],r['profile'],r['run']),(0,0,0))

    def test_history_failure_never_creates_profile(self):
        r=self.invoke('fresh-install',history_failure=True)
        self.assertIn('mock-history-failure',str(r['error']))
        self.assertEqual((r['auth'],r['profile'],r['run']),(0,0,0))

    def test_budget_refusal_cannot_start_on_history_eligibility(self):
        r=self.invoke('fresh-install',deny_budget=True)
        self.assertIn('WHOLE_RELEASE_ADMISSION',str(r['error']))
        self.assertEqual((r['history'],r['auth'],r['profile'],r['run']),(0,0,0,0))

    def test_inspect_cannot_allocate_profile_or_authority(self):
        r=self.invoke('fresh-install',inspect=True)
        self.assertIsNone(r['error'])
        self.assertEqual((r['auth'],r['profile'],r['run']),(0,0,0))
        self.assertFalse(json.loads(r['output'])['actorsStarted'])

    def test_gate_remaining_metadata_reserved_before_cold_write(self):
        from planning.betasimrc02.g3live import admission
        from aeris_runtime import candidate
        import stat
        base={'diskWholeAdmitted':True,'artifactWholeAdmitted':True,
            'metadataSourceInventoryAdmitted':True,'currentHostMetadataBytes':99*2**20,
            'futureSharedMetadataBytes':0,'metadataCapBytes':100*2**20}
        def walk(path,visit,**kw):
            visit(str(path/'file'),SimpleNamespace(st_dev=1,st_ino=2,st_mode=stat.S_IFREG,
                  st_blocks=2048))
        with patch.object(admission,'assess',return_value=base),\
             patch.object(candidate,'walk_allocations',side_effect=walk):
            q=root.resource_admission()
            self.assertEqual(q['gateDiagnosticActualAllocatedBytes'],2**20)
            self.assertEqual(q['gateDiagnosticRemainingReserveBytes'],2**20)
            self.assertEqual(q['wholeMetadataWithGateReserveBytes'],100*2**20)
            self.assertTrue(q['metadataSourceInventoryAdmitted'])
            base['currentHostMetadataBytes']+=4096
            self.assertFalse(root.resource_admission()['metadataSourceInventoryAdmitted'])


class CountedMetadata(unittest.TestCase):
    def fixture(self,base):
        from aeris_runtime import inventory
        repo=Path(base);e=repo/'evidence/betarc01/g501';planning=repo/'planning/betarc01';avd=repo/'avd'
        for p in [e,planning,avd,repo/'aeris_runtime',repo/'native/mission-runtime',
                  repo/'native/betasim-integrated01',repo/'native/betasim-application09']:
            p.mkdir(parents=True,exist_ok=True)
        obj=object.__new__(inventory.Inventory)
        obj._scan_local=threading.local();obj.evidence=e;obj.planning=planning;obj.avd=avd
        obj.history=();obj.preview=False;obj.artifact_root=e/'candidates';obj.native=None
        obj.baseline={'fileAllocations':{}};obj.selected_input_names=()
        self.addCleanup(lambda:None)
        return inventory,repo,obj

    def test_exact_new_gate_and_release_prelude_bytes_are_current_metadata(self):
        from aeris_runtime import input_roles10
        with tempfile.TemporaryDirectory(prefix='codex-tmp-bootstrap-20261108-',dir=HERE)as d:
            inv,repo,obj=self.fixture(d)
            with patch.object(inv,'repository',return_value=repo),\
                 patch.object(inv,'artifact_roots',side_effect=lambda p:(p,)),\
                 patch.object(input_roles10,'inputs',return_value=[]):
                before=obj()['metadataBytes']
                gate=repo/'evidence/betasim-g3-gate';gate.mkdir()
                original=gate/'original-checker.stdout';original.write_bytes(b'x'*4097)
                prelude=repo/'evidence/betarc01/release-g3-live';prelude.mkdir()
                control=prelude/'state-0000.json';control.write_bytes(b'{}\n')
                after=obj()
                expected=original.stat().st_blocks*512+control.stat().st_blocks*512
                self.assertEqual(after['metadataBytes']-before,expected)
                self.assertEqual(after['historicalMetadataBytesDisclosedNotCurrentQuota'],0)

    def test_unknown_release_prelude_still_refused(self):
        with tempfile.TemporaryDirectory(prefix='codex-tmp-bootstrap-20261108-',dir=HERE)as d:
            inv,repo,obj=self.fixture(d)
            (repo/'evidence/betarc01/release-unknown').mkdir()
            with patch.object(inv,'repository',return_value=repo):
                with self.assertRaisesRegex(ValueError,'UNDECLARED_PRELUDE_ROOT'):
                    obj()

    def test_gate_metadata_alias_refused(self):
        with tempfile.TemporaryDirectory(prefix='codex-tmp-bootstrap-20261108-',dir=HERE)as d:
            inv,repo,obj=self.fixture(d)
            (repo/'evidence/betasim-g3-gate').symlink_to(repo/'avd',target_is_directory=True)
            with patch.object(inv,'repository',return_value=repo):
                with self.assertRaisesRegex(ValueError,'G3_GATE_METADATA_ROOT_TYPE'):
                    obj()


if __name__=='__main__':unittest.main()
