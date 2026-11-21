"""Independent real code/file/pipe tests with synthetic OS/C0 DATA only.

No candidate, AVD, Android, AP or flight process is created. The process boundary
uses real pipe descriptors supplied by PipeChild. The actual publisher, codec,
raw writer, metadata Inventory, observer and cold read_cut execute unchanged.
"""
from pathlib import Path
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import patch
import hashlib, importlib, json, os, stat, sys, time, unittest

ROOT=Path(__file__).resolve().parents[2]
AREA=ROOT/'planning/betasimrc02/runtime-betasim25'
sys.dont_write_bytecode=True
sys.path[:0]=[str(AREA/'runtime/source'),str(ROOT)]
C=importlib.import_module('planning.betasimrc02.runtime-betasim25.qa.capture_fixture')
E,H,L,A,D,F,T=C.E,C.H,C.L,C.A,C.D,C.F,C.T
from aeris_runtime import control_publications as CP, metadata_campaign as M
from aeris_runtime import paths as P, inventory as I
from aeris_runtime.metadata_budget import MetadataBudget
from aeris_runtime.integrated_release import config,roles
from aeris_runtime.pipeline_contract import require_closed_contract


def sha(raw):return hashlib.sha256(raw).hexdigest()


class IndependentRuntimeTests(unittest.TestCase):
    def test_full21_real_publisher_codec_pipes_and_cold_readback(self):
        with C.world()as w:
            prior=L.physical(L.ENVELOPE_ROOT)
            for role in F.ROLES:
                payload=F.canonical({'status':'FIXTURE_OS_DATA_NOT_ACCEPTANCE','role':role})
                r=C.capture(w,role,out=payload)
                self.assertEqual(r['rootExit'],0)
                self.assertTrue(r['originalCaptureComplete'])
                self.assertEqual(r['raw']['stdout']['sha256'],sha(payload))
                self.assertFalse(r['flightAcceptance'])
            cold=A.open_journal()
            self.assertEqual(A.progress(cold),list(F.ROLES))
            self.assertEqual(cold.state['completed'],list(roles()))
            intents=[json.loads(x['raw'])for x in cold.state['rows']if x['kind']=='intent']
            self.assertEqual([x['maximumSeconds']for x in intents],[600]*20+[1200])
            self.assertEqual(len(cold.state['rows']),43)
            self.assertEqual(A.PACK.stat().st_size,16384)
            self.assertLessEqual(L.physical(L.ENVELOPE_ROOT)-prior,151552)
            cut=D.full_campaign_budget(allocated=L.physical(L.ENVELOPE_ROOT),cap=L.LIMIT,source_eligibility=w.phase)
            self.assertTrue(cut['admitted'])
            self.assertTrue(cut['diagnosticPublicationCut']['cohortComplete'])
            self.assertFalse(cut['actorsAuthorized'])
            self.assertLessEqual(cut['projectedBytes'],1646592)
            for role in F.ROLES:
                host=w.root/'evidence/betarc01/reports'/('betasim25-'+role+'-host01.json')
                auth=w.root/'evidence/betarc01/reports'/('betasim25-'+role+'-authorization01.json')
                # The exact names below are derived from the current producer;
                # original dispatch reader already checked them for every role.
                matches=list(host.parent.glob('*-'+role+'-host01.json'))
                self.assertEqual(len(matches),1)
            self.assertEqual(L.verify_retained_history()['retainedFiles'],111)

    def test_failure_at_each_of21_positions_retains_original_and_stops(self):
        for failure_index in range(21):
            with self.subTest(position=failure_index),C.world()as w:
                before=L.physical(L.ENVELOPE_ROOT)
                for role in F.ROLES[:failure_index]:
                    self.assertTrue(C.capture(w,role)['status'].startswith('ROOT_EXIT0'))
                role=F.ROLES[failure_index]
                error=('UNSEEN_OS_ERROR_AT_'+str(failure_index)).encode()
                result=C.capture(w,role,out=b'',err=error,code=7)
                self.assertEqual(result['status'],'FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE')
                self.assertEqual(result['rootExit'],7)
                self.assertTrue(result['originalCaptureComplete'])
                self.assertEqual(result['raw']['stderr']['sha256'],sha(error))
                self.assertEqual(result['raw']['stderr']['bytes'],len(error))
                with self.assertRaises(ValueError):A.progress(A.open_journal())
                A.final_failure_once(ValueError('INDEPENDENT_FAILURE_FIXTURE'),role=role)
                raw=L.TERMINAL.read_bytes()
                terminal=json.loads(T.decode(raw,D.typed_strings()))
                self.assertFalse(terminal['flightAcceptance'])
                self.assertFalse(terminal['authorityRestored'])
                self.assertLessEqual(len(raw),4096)
                self.assertLessEqual(L.TERMINAL.stat().st_blocks*512,4096)
                self.assertLessEqual(L.physical(L.ENVELOPE_ROOT)-before,151552)
                with self.assertRaises(ValueError):
                    A.final_failure_once(ValueError('NO_SECOND_TERMINAL'),role=role)
                self.assertEqual(L.TERMINAL.read_bytes(),raw)
                sys.stderr.write('\n  failure-position '+str(failure_index+1)+'/21 PASS\n')

    def test_exact_retained_global_membership_and_repair_not_automatically_adopted(self):
        self.assertEqual(L.LIMIT,1646592)
        self.assertEqual(len(L.RETAINED_HISTORY),111)
        self.assertEqual(sum(x['physicalBytes']for x in L.RETAINED_HISTORY.values()),1191936)
        self.assertEqual(L.verify_retained_history()['retainedPhysicalBytes'],1191936)
        self.assertEqual(F.bounds()['wholeControlMaximumBytes'],12832)
        with C.world()as w:
            retained=L.ENVELOPE_ROOT/'runtime-lifecycle23/raw-arena.bin';old=retained.read_bytes();mode=stat.S_IMODE(retained.stat().st_mode)
            for name in ('extra.receipt','runtime-betasim25/unknown','runtime-betasim25-repair01/anything'):
                path=L.ENVELOPE_ROOT/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b'x')
                with self.assertRaises(ValueError):L.verify_retained_history()
                path.unlink()
                if path.parent.name=='runtime-betasim25-repair01':path.parent.rmdir()
            retained.write_bytes(b'X'+old[1:])
            with self.assertRaises(ValueError):L.verify_retained_history()
            retained.write_bytes(old);retained.chmod(mode^0o040)
            with self.assertRaises(ValueError):L.verify_retained_history()
            retained.chmod(mode)
            self.assertEqual(L.verify_retained_history()['retainedFiles'],111)

    def test_context_exact21_original_sha_and_early_integrated_refusal(self):
        with C.world()as w:
            context=A.context();strings=D.typed_strings()
            wire=F.context_wire(context,strings)
            self.assertEqual(len(wire),512)
            self.assertEqual(F.context_read(wire,strings),context)
            self.assertEqual(context['roles'],list(F.ROLES))
            for changed in ({**context,'roles':context['roles'][:-1]},
                            {**context,'roles':context['roles'][:-1]+['FOREIGN']},
                            {**context,'qualificationScope':'RUNTIME_CAPSULE24_SHORT7'}):
                with self.assertRaises(ValueError):F.context_wire(changed,strings)
            for index in (0,12,511):
                corrupt=bytearray(wire);corrupt[index]^=1
                with self.assertRaises(ValueError):F.context_read(bytes(corrupt),strings)
            # A source-funded role is not permission to skip its predecessors.
            with self.assertRaises(ValueError):C.publish_intent(w,'integrated')
            self.assertEqual(A.open_journal().state['completed'],[])
            self.assertFalse(A.ARENA.exists())

    def test_global_raw_plus_one_is_not_read_and_terminal_is_incomplete(self):
        with C.world()as w:
            first=F.canonical({'status':'FIXTURE_PREFIX_NOT_ACCEPTANCE'})
            C.capture(w,F.ROLES[0],out=first)
            role=F.ROLES[1];argv,start=C.publish_intent(w,role)
            remaining=131072-len(first);payload=os.urandom(remaining+1)
            children=[];reads=[];original_read=os.read
            def spawn(*args,**kw):
                child=C.PipeChild(*args,out=b'',err=payload,code=0,**kw)
                children.append(child);return child
            def admitted_read(fd,n):
                if children and fd in(children[0].stdout.fileno(),children[0].stderr.fileno()):
                    s=A.open_journal().cursor
                    available=min(131072-s['stdout']-s['stderr'],131072-(s['stdout']-s['start_stdout'])-(s['stderr']-s['start_stderr']))
                    self.assertGreater(n,0);self.assertLessEqual(n,min(8192,available));reads.append(n)
                return original_read(fd,n)
            try:
                with patch.object(os,'read',admitted_read):
                    result=E.supervisor_capture_root(argv,role=role,candidate='a'*64,maximum=600,raw_start=start,spawn=spawn)
            finally:
                for child in children:child.join()
            self.assertTrue(reads)
            self.assertEqual(sum(A.offsets().values()),131072)
            self.assertEqual(result['status'],'FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE')
            self.assertFalse(result['originalCaptureComplete'])
            self.assertEqual(result['observedRaw']['stderr']['observedBytes'],remaining)
            self.assertEqual(result['raw']['stderr']['sha256'],sha(payload[:remaining]))
            A.final_failure_once(ValueError('RAW_EXHAUSTION_NOT_FULL_ORIGINAL'),role=role)
            terminal=json.loads(T.decode(L.TERMINAL.read_bytes(),D.typed_strings()))
            self.assertFalse(all(terminal['captureObservation']['pipeEOF'].values()))
            self.assertFalse(terminal['arenaOriginal']['observedCountsKnown'])
            self.assertFalse(terminal['flightAcceptance'])
            self.assertLessEqual(L.physical(L.EVIDENCE),144*1024)
            self.assertLessEqual(L.TERMINAL.stat().st_blocks*512,4096)
            self.assertLessEqual(L.physical(L.ENVELOPE_ROOT),1646592)

    def test_actual_inventory_observes_all21_and_conserves_publication(self):
        contract=require_closed_contract()
        with C.world()as w:
            declared=roles();role=F.ROLES[0];planned=declared[role]
            cases=w.root/'evidence/betarc01';case=cases/planned['slot'];case.mkdir(parents=True)
            planning=w.root/'planning';planning.mkdir();avd=w.root/'avd';avd.mkdir()
            for name in json.loads((P.PACKAGE_ROOT/'assets/history-storage.json').read_bytes())['roots']:
                (cases/name).mkdir(exist_ok=True)
            baseline={'format':'aeris-runtime-avd-baseline','version':1,'path':str(avd.resolve()),'observedHostNs':time.monotonic_ns(),'allocatedBytes':0,'fileAllocations':{},'growthPolicy':'SUM_POSITIVE_PER_PATH_DEVICE_INODE_NO_CONTRACTION_OFFSET'}
            artifact=ROOT/'evidence/nativejournal17/candidates'
            context=CP.Context(MetadataBudget.source_identity(None),'a'*64,sha(Path(E.__file__).read_bytes()),sha((P.PACKAGE_ROOT/'assets/release-plan-h13.json').read_bytes()),tuple((n,v['slot'])for n,v in declared.items()),contract['sourcePinsSHA256'],sha(Path(H.__file__).read_bytes()),'d'*64,False,())
            with patch.dict(os.environ,{'AERIS_REPOSITORY_ROOT':str(ROOT),'AERIS_CANDIDATE_DIR':str(artifact/('a'*64)),'AERIS_CANDIDATE_SHA256':'a'*64}):
                inventory=I.Inventory(case,planning,avd,baseline,artifact_root=artifact)
                def read(mask):
                    ctx=replace(context,required_masks=(mask,)+(0,)*20)
                    with patch.object(CP,'context_from_selected',side_effect=lambda role:ctx),patch.object(M,'metadata_root',return_value=cases/Path(config()['metadataRoot']).name),patch.object(P,'repository',return_value=w.root):
                        return M.read_cut(inventory,role)
                before=read(0)
                args=SimpleNamespace(candidate='a'*64,role=role,through='integrated',node=None,image=None,storage_anchor=None,storage_anchor_sha=None,accepted_short=None,accepted_short_sha=None,old_fault=None,old_fault_sha=None,gate_proof=[],approved_source=[],inspect_prefix_budget=False)
                admission={**dict.fromkeys(('diskWholeAdmitted','artifactWholeAdmitted','metadataSourceInventoryAdmitted'),True),'actualFreeBytes':40*2**30,'requiredWholeFreeBytes':35*2**30,'currentHostMetadataBytes':0,'futureSharedMetadataBytes':0,'metadataCapBytes':101*2**20,'artifactCurrentBytes':0}
                E.supervisor_publish_control(args,planned,contract={'scope':'EXPECTED_IDENTITY_DATA_ONLY'},reader={'scope':'NOT_READER_ACCEPTANCE'},preserved={'scope':'NOT_HISTORY_ACCEPTANCE'},admission=admission,power={'AC':True,'batteryPercent':100,'scope':'OS_DATA'},q={'scope':'NOT_ADMISSION_AUTHORITY'},source_sha=context.entry_sha)
                after=read(3)
            control=[x for x in after['observations']if x.identity.startswith('control:')]
            self.assertEqual(len(control),84)
            selected=[x for x in control if x.identity.startswith('control:fresh-install:')]
            self.assertEqual([x.status for x in selected],['MATERIALIZED','MATERIALIZED','UNPUBLISHED','UNPUBLISHED'])
            self.assertEqual(before['futureBytes']-after['futureBytes'],8192)
            self.assertEqual(after['currentBytes']-before['currentBytes'],8192)
            self.assertEqual(after['cut'].total,before['cut'].total)
            self.assertFalse(after['actorsStarted'])
            self.assertEqual(after['cut'].cap,105906176)


if __name__=='__main__':unittest.main()
