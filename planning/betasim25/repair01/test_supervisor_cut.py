"""Exercise the selected successor cut with a real fence and owned fixture data."""
import ast
from contextlib import ExitStack, contextmanager
from pathlib import Path
import importlib
import os
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
STAGE = ROOT / 'planning/betasimrc02/runtime-betasim25-repair01'
sys.path[:0] = [str(STAGE/'runtime/source'), str(ROOT)]
os.environ['AERIS_REPOSITORY_ROOT'] = str(ROOT)
AREA = 'planning.betasimrc02.runtime-betasim25-repair01'
X = importlib.import_module(AREA+'.early_epoch')

from aeris_runtime import control_publications as P, handoff_registry as H
from aeris_runtime import history_storage, integrated_release as R, inventory as I
from aeris_runtime import metadata_campaign as C, obligation_reader as O, paths, pipeline_contract, product_inputs
from aeris_runtime.fence_component import ENV_KEY, FenceError, SupervisorFence, observe_lock
from aeris_runtime.metadata_budget import encoded
from aeris_runtime.pipeline_contract import require_closed_contract


@contextmanager
def owned_successor():
    """Actual registry/escrow bytes and OFDs, synthetic candidate and inventory inputs."""
    with tempfile.TemporaryDirectory(prefix='codex-tmp-r1-supervisor-', dir=Path(__file__).parent) as folder:
        home = Path(folder)
        ledger = home/'evidence/betarc01/m4701/metadata-budget/metadata-ledger.json'
        ledger.parent.mkdir(parents=True)
        ledger.write_bytes((ROOT/ledger.relative_to(home)).read_bytes())
        locks = [home/'predecessor-ledger.lock', home/'predecessor-escrow.lock']
        for path in locks:
            path.touch(mode=0o600)
        fence = SupervisorFence.acquire(*locks, expected=[observe_lock(p) for p in locks])
        try:
            plan = R.config()
            roles = tuple((role, row['slot']) for role, row in R.roles(plan).items())
            context = P.Context('a'*64, 'b'*64, 'c'*64, 'd'*64, roles, 'e'*64, 'f'*64, '1'*64)
            asset = {
                'locks': fence.originals,
                'originals': [{'path': str(ledger.relative_to(home)), 'bytes': ledger.stat().st_size,
                               'sha256': H.LEDGER_SHA}],
            }
            asset_sha = H._sha(H.canonical(asset))
            registry = home/H.REGISTRY_REL
            registry.parent.mkdir(parents=True)
            avd = home/plan['profileHome']/'avd/aeris-beta-m1.avd'
            absence = {
                'format': 'aeris-source-selected-future-avd-absence', 'version': 1,
                'path': str(avd), 'sourceIdentity': context.source, 'candidateSHA256': context.candidate,
                'sourceSpecPath': plan['profileSpec'], 'sourceSpecSHA256': '2'*64,
                'role': 'fresh-install', 'slot': roles[0][1], 'observedHostNs': time.monotonic_ns(),
                'nearestExistingAncestor': str(home),
                'ancestorIdentity': [home.stat().st_dev, home.stat().st_ino, home.stat().st_mode, 0, 0, 0],
                'absentComponents': list(avd.relative_to(home).parts), 'currentAllocatedBytes': 0,
                'futureGrowthOrDiskHoldDiscountBytes': 0, 'sourceOnly': False,
                'actorAuthorityGranted': False,
            }
            model = H.residual_from_original(ledger.read_bytes())
            binding = H._binding(context, asset_sha, H._fence_binding(fence, asset))
            H._publish_registry_files(registry, binding, model, '3'*64, fence, lambda: None, absence)
            prepared, head = H._read_registry(registry)
            escrow = C.Escrow(home/plan['metadataRoot'], context.candidate, plan)
            first = registry.parent.parent/roles[0][1]
            (first/'metadata-budget').mkdir(parents=True)
            (first/'reports').mkdir()
            terminal = b'{"scope":"CLOSED_PREFIX_DATA_NOT_RUNTIME_QUALIFICATION"}\n'
            (first/'reports/owner-terminal.json').write_bytes(terminal)
            (first/'metadata-budget/metadata-ledger.lock').touch(mode=0o600)
            local = {
                'format':'aeris-metadata-budget','version':3,'closed':True,'phase':'CLOSED',
                'failed':None,'normalDrain':None,'inFlight':{},'leaseActors':{},
                'normalReserve':{},'normalCleanupReserve':{},'sourceIdentity':context.source,
                'rootPID':2147483647,
                'releaseEscrow':{'release':context.candidate,'slot':roles[0][1],
                                 'root':str(escrow.root),'planSHA256':escrow.plan_sha},
                'handoffLineage':{'version':1,'epoch':prepared['epoch'],'registrySHA256':head,
                                  'predecessorLedgerSHA256':H.LEDGER_SHA,
                                  'quarantine':model['quarantine']},
            }
            raw = encoded(local)
            (first/'metadata-budget/metadata-ledger.json').write_bytes(raw)
            remaining = dict(model['general'])
            remaining['campaign'] -= H.REGISTRY_CHARGE
            state = {'release':context.candidate,'planSHA256':escrow.plan_sha,'mockOnly':False,
                     'sourceIdentity':context.source,'remaining':remaining,
                     'closureRemaining':model['emergencyRemaining'],'closingOwners':model['closingSubcaps'],
                     'completed':1,'active':None,'history':[{'slot':roles[0][1],
                     'terminalSHA256':H._sha(terminal),'ledgerSHA256':H._sha(raw)}],'exportUsedBytes':0}
            with escrow.locked():
                escrow.save(state, '0'*64, 0)
            role, slot = roles[0]
            common = {'version':1,'candidateSHA256':context.candidate,'role':role,'slot':slot}
            host, auth, audit, consumed = P.authority_obligations(context)[:4]
            host_doc = {**common,'format':'aeris-betasim25-root-host-qualification',
                        'adminSourceSHA256':context.entry_sha,'automaticRetry':False,
                        'authorityRestorable':False,'flightAcceptance':False,
                        'selectedModuleOriginVerified':True,
                        'status':'SOURCE_AND_HOST_SCREEN_ONLY_RUNTIME_GATES_STILL_REQUIRED',
                        'admission':{'diskWholeAdmitted':True,'artifactWholeAdmitted':True,
                                     'metadataSourceInventoryAdmitted':True}}
            def write(obligation, value):
                raw = H.canonical(value)
                (home/obligation.path).write_bytes(raw)
                return {'path':obligation.path,'bytes':len(raw),'sha256':H._sha(raw)}
            ref = write(host, host_doc)
            write(auth, P.authorization_document(context.candidate, role, slot, context.role_plan_sha, ref))
            audit_ref = {'scope':'OWNED_FIXTURE_ONLY'}
            audit_doc = {**common,'format':'aeris-betasim25-audit-handoff',
                         'sourcePinsSHA256':context.source_pins,'helperSHA256':context.phase_sha,
                         'actorAuthorityGranted':False,'rootPID':2147483647,'rootStartedHostNs':1,
                         'auditReceiptRef':audit_ref,'auditReceiptBinding':{
                             'receiptRef':audit_ref,'candidateSHA256':context.candidate,
                             'sourcePinsSHA256':context.source_pins,'scope':'AS_OF_AUDIT',
                             'currentSourceGatesVerified':True,'currentArchiveIntegrityClaim':False,
                             'actorsAuthorized':False}}
            ref = write(audit, audit_doc)
            write(consumed, {**common,'format':'aeris-betasim25-audit-consumed',
                             'sourcePinsSHA256':context.source_pins,'actorAuthorityGranted':False,
                             'rootPID':2147483647,'rootStartedHostNs':1,'handoffRef':ref})

            avd.mkdir(parents=True)
            (avd/'config.ini').write_bytes(b'fixture profile data\n')
            baseline,_ = I.observe_avd_baseline(avd)
            case = first.parent/roles[1][1]
            collect = O.collect_cut
            def collect_fixture(repo, specs, inventory, *, source):
                # Replace the repo-wide inventory input with a physical census
                # of all files in this fixture. Real stable read/join logic runs.
                def scan():
                    members = {str(repo/o.path):O._identity((repo/o.path).lstat())
                               for o,_ in specs if (repo/o.path).is_file()}
                    total = sum(p.stat().st_blocks*512 for p in repo.rglob('*') if p.is_file())
                    return {'metadataBytes':total,'metadataOriginals':members}
                return collect(repo, specs, scan, source=source)
            def verify_actual_source():
                with patch.object(paths,'repository',return_value=ROOT), patch.object(product_inputs,'repository',return_value=ROOT):
                    return require_closed_contract()
            with ExitStack() as stack:
                stack.enter_context(patch.object(pipeline_contract,'require_closed_contract',side_effect=verify_actual_source))
                for module in (paths, H, I):
                    stack.enter_context(patch.object(module,'repository',return_value=home))
                stack.enter_context(patch.object(C,'metadata_root',return_value=escrow.root))
                stack.enter_context(patch.object(H,'_asset',return_value=(asset,asset_sha)))
                stack.enter_context(patch.object(P,'context_from_selected',return_value=context))
                stack.enter_context(patch.object(R,'bound_candidate',return_value=(home,context.candidate,{})))
                stack.enter_context(patch.object(history_storage,'history_roots',return_value=()))
                stack.enter_context(patch.object(O,'collect_cut',side_effect=collect_fixture))
                stack.enter_context(patch.object(X,'_supervisor',fence))
                stack.enter_context(patch.dict(os.environ,{'AERIS_CANDIDATE_SHA256':context.candidate}))
                os.environ.pop(ENV_KEY,None)
                inventory = I.Inventory(case, STAGE, avd, baseline, preview=True)
                yield inventory, fence, registry, case, local
        finally:
            fence.close()


class SupervisorCut(unittest.TestCase):
    def test_real_later_role_cut_stays_read_only_and_nonclaimable(self):
        with owned_successor() as (inventory, fence, registry, case, local):
            spawned = H._SPAWNED.copy()
            activated = H._ACTIVATIONS.copy()
            issued = set(C._COLD_ISSUED)
            evidence = {p.name:p.read_bytes() for p in registry.iterdir()}
            for _ in range(2):
                cut = X.read_selected_cut(inventory,'sdk-first')
                self.assertEqual(cut['completed'],1)
                self.assertTrue(cut['admitted'])
                self.assertFalse(cut['cut'].as_dict()['actorAuthorityGranted'])
                self.assertEqual(cut['fundingOwner']['inFlight'],local['handoffLineage']['quarantine'])
                with self.assertRaisesRegex(ValueError,'SOURCE_ISSUED'):
                    C._require_issued_cold(cut)
                with self.assertRaisesRegex(ValueError,'GENUINE_ROOT_PERMIT'):
                    H.require_permit(cut,case/'metadata-budget')
            self.assertEqual(set(C._COLD_ISSUED),issued)
            self.assertEqual(H._SPAWNED,spawned)
            self.assertEqual(H._ACTIVATIONS,activated)
            self.assertEqual({p.name:p.read_bytes() for p in registry.iterdir()},evidence)
            self.assertFalse(case.exists())

    def test_wrong_role_changed_registry_and_revocation_refuse(self):
        with owned_successor() as (inventory, fence, registry, case, _):
            with self.assertRaisesRegex(ValueError,'OBSERVATION_ROLE'):
                X.read_selected_cut(inventory,'sdk-second')
            commit = registry/'COMMITTED.json'
            original = commit.read_bytes()
            commit.write_bytes(original+b' ')
            with self.assertRaisesRegex(ValueError,'CANONICAL'):
                X.read_selected_cut(inventory,'sdk-first')
            commit.write_bytes(original)
            fence.close_signal()
            with self.assertRaises(FenceError):
                X.read_selected_cut(inventory,'sdk-first')
            self.assertFalse(case.exists())

    def test_entry_acquires_fence_before_whole_admission(self):
        tree = ast.parse((STAGE/'entry.py').read_bytes())
        main = next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='supervisor_main')
        lines = {n.func.id:n.lineno for n in ast.walk(main)
                 if isinstance(n,ast.Call) and isinstance(n.func,ast.Name)}
        self.assertLess(lines['acquire_supervisor'],lines['require_whole_objective'])


if __name__ == '__main__':
    unittest.main()
