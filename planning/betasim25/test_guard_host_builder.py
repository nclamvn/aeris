"""Focused final-batch tests. All publication is in disposable evidence fixtures.

The full source-only prefix observation is real DATA; no fixture is an execution
permit. Source contract / reader / retained proof bodies are hashed to fixed SHA
fields by the actual publisher, so their body sizes cannot inflate the host.
"""
from pathlib import Path
from types import SimpleNamespace
import ast
import copy
import importlib
import json
import shutil
import stat
import sys
import unittest

ROOT=Path(__file__).resolve().parents[2]
AREA=ROOT/'planning/betasimrc02/runtime-betasim25'
sys.path[:0]=[str(AREA/'runtime/source'),str(ROOT)]
C=importlib.import_module('planning.betasimrc02.runtime-betasim25.qa.capture_fixture')
E,L,A,D,F,H=C.E,C.L,C.A,C.D,C.F,C.H
S=importlib.import_module('planning.betasimrc02.runtime-betasim25.funding_scope')
from aeris_runtime.integrated_release import roles
from aeris_runtime.pipeline_contract import require_closed_contract
from aeris_runtime.product_inputs import CONTRACT


class BuilderGuardHostTests(unittest.TestCase):
    def args(self,role):
        return SimpleNamespace(candidate='a'*64,role=role,through='integrated',
            inspect_prefix_budget=False,node=shutil.which('node'),
            image=str(ROOT/'planning/sim32/assets/scene.glb'),
            storage_anchor=str(ROOT/'evidence/betarc01/m4704/reports/native-storage-anchor.json'),
            storage_anchor_sha='b'*64,
            accepted_short=str(ROOT/'evidence/betarc01/r841/reports/short-polygon-acceptance.json'),
            accepted_short_sha='c'*64,
            old_fault=str(ROOT/'evidence/betarc01/r850/reports/original-ap-fault-acceptance.json'),
            old_fault_sha='d'*64,gate_proof=[],approved_source=[])

    def test_initial_funding_holds_all_three_and_missing_lock_never_recreated(self):
        q=S.initial_funding(1164*1024)
        self.assertEqual(q['projectedBytes'],1608*1024)
        self.assertEqual(q['futurePhysicalBytes'],444*1024)
        self.assertEqual(q['perCohortFuturePhysicalBytes'],148*1024)
        self.assertTrue(q['admitted'])
        self.assertFalse(S.initial_funding(1164*1024+1)['admitted'])
        with self.assertRaises(ValueError):S.initial_funding(True)
        with C.world()as w:
            lock=L.ENVELOPE_ROOT/'writer.lock';mode=stat.S_IMODE(lock.stat().st_mode)
            lock.unlink()
            try:
                with self.assertRaises(FileNotFoundError):
                    with L.envelope_locked():self.fail('missing retained lock accepted')
                self.assertFalse(lock.exists())
            finally:
                # Only restore deliberately faulted FIXTURE DATA, never originals.
                lock.write_bytes(b'');lock.chmod(mode)

    def test_untrusted_dispatch_bounds_and_original_ref_shapes(self):
        bad=[]
        for key,value in [('gate_proof',['/data/proof#'+'a'*64]*8),
                          ('approved_source',['{}']*9),
                          ('gate_proof',['not-a-path-and-sha']),
                          ('storage_anchor_sha',True),
                          ('image','X'*4097),
                          ('approved_source',[json.dumps({'path':'/x','bytes':True,'sha256':'a'*64})])]:
            args=self.args('fresh-install');setattr(args,key,value);bad.append(args)
        for args in bad:
            with self.subTest(values=vars(args)),self.assertRaises(ValueError):
                E.supervisor_validate_dispatch_input(args)
        inspect=self.args('fresh-install');inspect.candidate=None;inspect.inspect_prefix_budget=True
        E.supervisor_validate_dispatch_input(inspect)

    def test_all21_actual_publisher_host_sizes_with_full_prefix_data(self):
        graph=json.loads(CONTRACT.read_bytes());phase=H.support_contract(graph)
        self.assertTrue(phase['supported'])
        q=E.supervisor_prefix_budget(list(F.ROLES),'integrated',
            allocated=L.physical(L.ENVELOPE_ROOT),source_eligibility=phase)
        self.assertTrue(q['admitted'])
        contract=require_closed_contract()
        # Full upper-width numeric fields conservatively cover the observed
        # source-only audit. None is used here as a live admission decision.
        admission={**dict.fromkeys(('diskWholeAdmitted','artifactWholeAdmitted',
            'metadataSourceInventoryAdmitted'),True),
            **dict.fromkeys(('actualFreeBytes','requiredWholeFreeBytes',
                'currentHostMetadataBytes','futureSharedMetadataBytes',
                'metadataCapBytes','artifactCurrentBytes'),2**64-1)}
        power={'AC':True,'batteryPercent':100,'raw':'X'*192}
        measured=[]
        with C.world()as w:
            for index,role in enumerate(F.ROLES):
                args=self.args(role)
                if roles()[role]['driver']=='owner':
                    args.gate_proof=[str(ROOT/('evidence/betarc01/r'+str(840+i)+
                        '/reports/root-gate-acceptance.json'))+'#'+format(i,'064x')for i in range(7)]
                if roles()[role]['driver']=='maintenance':
                    args.approved_source=[json.dumps({'path':str(ROOT/(
                        'evidence/betarc01/r'+str(840+i)+'/reports/closed-source-capsule.json')),
                        'bytes':32768,'sha256':format(i,'064x')},sort_keys=True,
                        separators=(',',':'))for i in range(8)]
                late=copy.deepcopy(q);late['completedRoles']=index
                late['diagnosticPublicationCut']['completedRoles']=list(F.ROLES[:index])
                values=dict(contract=contract,reader={'notAcceptance':'BODY_SHA_ONLY'},
                    preserved={'notAcceptance':'BODY_SHA_ONLY'},admission=admission,
                    power=power,q=late,source_sha=C.sha(Path(E.__file__).read_bytes()))
                doc=E.supervisor_host_document(args,roles()[role],**values)
                href,cap=E.supervisor_publish_control(args,roles()[role],**values,prepared_host=doc)
                self.assertEqual(Path(href['path']).read_bytes(),F.canonical(doc))
                self.assertLessEqual(href['bytes'],8192)
                self.assertLessEqual(Path(href['path']).stat().st_blocks*512,8192)
                measured.append(href['bytes'])
            self.assertEqual(len(measured),21)
            self.assertGreater(max(measured),7000)
            self.assertLessEqual(max(measured),8192)

    def test_oversize_host_refuses_before_genesis_in_actual_call_order(self):
        fn=next(n for n in ast.parse(Path(E.__file__).read_bytes()).body
            if isinstance(n,ast.FunctionDef)and n.name=='supervisor_publish_continuation')
        calls=[]
        for node in fn.body:
            for call in ast.walk(node):
                if isinstance(call,ast.Call):
                    if isinstance(call.func,ast.Name):calls.append(call.func.id)
                    elif isinstance(call.func,ast.Attribute):calls.append(call.func.attr)
        self.assertLess(calls.index('supervisor_host_document'),calls.index('arm_attempt'))
        self.assertLess(calls.index('supervisor_host_document'),calls.index('initialize_cohort'))
        with C.world()as w:
            args=self.args('fresh-install');args.image='/'+'I'*4095
            admission={**dict.fromkeys(('diskWholeAdmitted','artifactWholeAdmitted',
                'metadataSourceInventoryAdmitted'),True),
                **dict.fromkeys(('actualFreeBytes','requiredWholeFreeBytes',
                'currentHostMetadataBytes','futureSharedMetadataBytes',
                'metadataCapBytes','artifactCurrentBytes'),1)}
            values=dict(contract={},reader={},preserved={},admission=admission,
                power={'AC':True,'batteryPercent':100},q={'fullOriginal':'Q'*4096},
                source_sha=C.sha(Path(E.__file__).read_bytes()))
            with self.assertRaisesRegex(ValueError,'HOST_DOCUMENT8K_BEFORE_GENESIS'):
                E.supervisor_publish_control(args,roles()['fresh-install'],**values)
            self.assertFalse((w.root/'evidence/betarc01/reports').exists())


if __name__=='__main__':unittest.main()
