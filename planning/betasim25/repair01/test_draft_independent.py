"""Independent DRAFT composition checks; no C0, epoch authority or actor grant."""
from pathlib import Path
from unittest.mock import patch
import ast,hashlib,importlib,json,os,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[3]
STAGE=ROOT/'planning/betasimrc02/runtime-betasim25-repair01'
sys.path[:0]=[str(STAGE/'runtime/source'),str(ROOT)]
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.dont_write_bytecode=True
AREA='planning.betasimrc02.runtime-betasim25-repair01'
E=importlib.import_module(AREA+'.entry');X=importlib.import_module(AREA+'.early_epoch')

class DraftIndependent(unittest.TestCase):
    def test_actual_whole_campaign_counts_failed_original_cohort_once(self):
        # Source-only sentinel is typed DATA; this call issues no writer permit.
        C=importlib.import_module(AREA+'.campaign_admission')
        env={'AERIS_CANDIDATE_DIR':str(ROOT/'evidence/nativejournal17/candidates'/('0'*64)),
             'AERIS_CANDIDATE_SHA256':'0'*64}
        with patch.dict(os.environ,env):value=C.assess('integrated')
        self.assertEqual(len(value['requiredRoles']),21)
        self.assertEqual(value['diagnostic']['currentBytes'],1343488)
        self.assertEqual(value['diagnostic']['futureBytes'],2*148*1024)
        self.assertEqual(value['diagnostic']['currentBytes']+value['diagnostic']['futureBytes'],1608*1024)
        self.assertEqual(value['diagnostic']['capBytes'],1608*1024)
        self.assertEqual(value['oldEvidenceCreditBytes'],0);self.assertEqual(value['failedOwnerRefundBytes'],0)
        self.assertFalse(value['authorityGranted']);self.assertFalse(value['actorsStarted'])
        self.assertFalse(value['candidateCreated']);self.assertFalse(value['profileCreated'])

    def test_actual_source_contract_generator_and_no_false_actor_claim(self):
        from aeris_runtime.product_inputs import validate
        from aeris_runtime.pipeline_contract import require_closed_contract
        graph=validate();closed=require_closed_contract()
        self.assertEqual(len(graph['pins']),483);self.assertEqual(closed['sourceFiles'],198)
        self.assertEqual(closed['sites'],317);self.assertTrue(closed['allOtherRuntimeGatesStillRequired'])
        G=importlib.import_module(AREA+'.bootstrap.avd_gate');C=importlib.import_module(AREA+'.profile_contract')
        self.assertEqual(hashlib.sha256((STAGE/'profile_contract.py').read_bytes()).hexdigest(),'29b3efe33a26ec66bddf8f4c02a86a3a998f8097a22c97efbf8b4ff39c1c645b')
        old=json.loads((ROOT/'planning/betasimrc02/runtime-betasim25/fresh-emulator-spec.json').read_bytes())
        self.assertEqual(C.derive_spec(old,ROOT,G),json.loads((STAGE/'fresh-emulator-spec.json').read_bytes()))
        self.assertFalse(E.profile_data_screen()['actorsAuthorized'])

    def test_no_epoch_denies_actual_profile_and_bad_owned_role_before_writes(self):
        self.assertIsNone(X._supervisor);self.assertIsNone(X._owned)
        names=[ROOT/'evidence/betarc01/reports/betasim25-repair01-ownership',
            ROOT/'.local/betaintegrated01/betasim-runtime-betasim25-repair01',
            ROOT/'evidence/betarc01/m4801']
        before=[p.exists()for p in names]
        with patch.object(E,'profile_data_screen',side_effect=AssertionError('PROFILE_SCREEN_MUST_FOLLOW_EPOCH'))as screen:
            with self.assertRaisesRegex(ValueError,'NO_CURRENT_EPOCH'):E.profile_provision()
            self.assertEqual(screen.call_count,0)
        for argv in(['entry.py','--role','FOREIGN'],['entry.py','--role','fresh-install','--role','integrated'],['entry.py','--role']):
            with patch.object(sys,'argv',argv),self.assertRaisesRegex(ValueError,'EXACT_OWNED_ROLE|FOREIGN_OWNED_ROLE'):E.owned_main()
            self.assertIsNone(X._owned)
        self.assertEqual([p.exists()for p in names],before)
        # Static ordering complements actual refusal cases; no mock PASS seam.
        tree=ast.parse((STAGE/'entry.py').read_bytes())
        for function,first,second in [('supervisor_main','acquire_supervisor','open_journal'),
                                    ('supervisor_publish_continuation','prepare_registry','arm_attempt')]:
            node=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name==function)
            calls=[(n.lineno,getattr(n.func,'attr',None)or getattr(n.func,'id',''))for n in ast.walk(node)if isinstance(n,ast.Call)]
            self.assertLess(min(n for n,name in calls if name==first),min(n for n,name in calls if name==second))

    def test_selected_existing_avd_real_baseline_alias_file_missinglater(self):
        from aeris_runtime import integrated_release as I
        with tempfile.TemporaryDirectory(prefix='codex-tmp-r1-independent-',dir=Path(__file__).parent)as tmp:
            home=Path(tmp);avd=home/'avd/aeris-beta-m1.avd';avd.mkdir(parents=True)
            (avd/'config.ini').write_bytes(b'UNSEEN_OWNED_PROFILE_DATA\n')
            (avd/'userdata.bin').write_bytes(b'UNSEEN_OWNED_DISK_DATA')
            spec=json.loads((STAGE/'fresh-emulator-spec.json').read_bytes());spec['AVD']=str(avd)
            config=I.config();config['profileHome']=str(home.relative_to(ROOT))
            with patch.object(E,'profile_data_screen',return_value={'spec':spec}),patch.object(I,'config',return_value=config):
                p,data=X.selected_avd_data('integrated');self.assertEqual(p,avd)
                self.assertEqual(data['path'],str(avd));self.assertIn('userdata.bin',data['fileAllocations'])
                before=(avd/'userdata.bin').read_bytes();self.assertFalse(data.get('actorAuthorityGranted',False))
                (avd/'alias').symlink_to(avd/'userdata.bin')
                with self.assertRaises(ValueError):X.selected_avd_data('sdk-first')
                (avd/'alias').unlink();self.assertEqual((avd/'userdata.bin').read_bytes(),before)
                avd.rename(home/'avd/preserved.avd')
                with self.assertRaisesRegex(ValueError,'SUBSEQUENT_ROLE_AVD_MISSING_NO_WAIVER'):X.selected_avd_data('sdk-first')
                avd.write_bytes(b'NOT_A_DIRECTORY')
                with self.assertRaisesRegex(ValueError,'SELECTED_AVD_NOT_DIRECTORY'):X.selected_avd_data('sdk-first')
                avd.unlink();avd.symlink_to(home/'avd/preserved.avd',target_is_directory=True)
                with self.assertRaisesRegex(ValueError,'EXACT_SELECTED_AVD_PATH'):X.selected_avd_data('integrated')

    def test_forecast_whole_physical_arithmetic_no_exclusion_or_fake_qa(self):
        value=json.loads((Path(__file__).parent/'draft-artifact-forecast.json').read_bytes())
        a=value['newObjectsPhysicalBoundBytes']+value['namespacePhysicalBoundBytes']+value['QAAdditionalEnvelopeBytes']
        self.assertEqual(a,value['fullDraftAdditionalPhysicalBoundBytes'])
        total=value['actualCurrentArtifactBytes']+a+value['heldReserveBytes']
        self.assertEqual(total,value['projectedArtifactWithReserveBytes'])
        self.assertEqual(max(0,total-value['capBytes']),value['deficitUnderCurrentCapAndReserveBytes'])
        self.assertTrue(value['artifactAdmitted']);self.assertFalse(value['candidateCreated']);self.assertFalse(value['QAStatusFabricated'])
        self.assertEqual(value['heldReserveBytes'],5*2**20);self.assertEqual(value['capBytes'],40*2**20)
        self.assertEqual(value['originalReserveBytes'],6*2**20)
        self.assertLessEqual(value['projectedReserveUseBytes'],2**20)
        self.assertGreaterEqual(value['projectedRemainingReserveBytes'],5*2**20)
        for name,sha in value['draftSourceSHA256'].items():
            self.assertEqual(hashlib.sha256((STAGE/'runtime/source'/name).read_bytes()).hexdigest(),sha,name)

if __name__=='__main__':unittest.main()
