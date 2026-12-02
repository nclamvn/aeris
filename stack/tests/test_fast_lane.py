"""ADR-116 two-lane seam: fast lane keeps flight-path guards; sealed lane is unchanged."""
import os,sys,time,threading,tempfile,unittest,importlib
from pathlib import Path
S=Path(__file__).resolve().parents[1];R=S.parent;sys.path.insert(0,str(S/'runtime'))
if (R/'native/mission-runtime').is_dir():os.environ.setdefault('AERIS_REPOSITORY_ROOT',str(R))
for k in ('AERIS_LANE','AERIS_CANDIDATE_DIR','AERIS_FAST_EVIDENCE','AERIS_METADATA_BUDGET'):os.environ.pop(k,None)
from aeris_runtime import lane
from aeris_runtime.fast_budget import LocalPublicationBudget
def ns(ms):return time.monotonic_ns()+int(ms*1e6)
class Lane(unittest.TestCase):
    def tearDown(self):
        for k in ('AERIS_LANE','AERIS_CANDIDATE_DIR'):os.environ.pop(k,None)
    def test_default_is_sealed(self):self.assertEqual(lane.current(),'sealed')
    def test_unknown_lane_refused(self):
        os.environ['AERIS_LANE']='quick'
        with self.assertRaises(ValueError):lane.current()
    def test_fast_lane_refuses_sealed_candidate(self):
        os.environ['AERIS_LANE']='fast';os.environ['AERIS_CANDIDATE_DIR']='/x'
        with self.assertRaises(ValueError):lane.current()
class Budget(unittest.TestCase):
    def setUp(self):self.d=Path(tempfile.mkdtemp())
    def test_publication_within_deadline(self):
        b=LocalPublicationBudget.attach(self.d)
        with b.publication(deadline_ns=ns(250)):pass
    def test_late_publication_fails(self):
        b=LocalPublicationBudget.attach(self.d)
        with self.assertRaisesRegex(TimeoutError,'PUBLICATION_TOTAL_DEADLINE'):
            with b.publication(deadline_ns=ns(20)):time.sleep(.05)
    def test_expired_before_start_fails(self):
        with self.assertRaises(TimeoutError):
            with LocalPublicationBudget(self.d).publication(deadline_ns=ns(-1)):pass
    def test_one_publication_at_a_time(self):
        a=LocalPublicationBudget(self.d);b=LocalPublicationBudget(self.d);hold=threading.Event();go=threading.Event()
        def owner():
            with a.publication(deadline_ns=ns(1000)):go.set();hold.wait(1)
        t=threading.Thread(target=owner);t.start();go.wait(1)
        with self.assertRaises(TimeoutError):
            with b.publication(deadline_ns=ns(60)):pass
        hold.set();t.join()
    def test_symlinked_root_refused(self):
        link=self.d/'link';link.symlink_to(self.d)
        with self.assertRaises(ValueError):LocalPublicationBudget(link)
    def test_deadline_type(self):
        with self.assertRaises(ValueError):LocalPublicationBudget(self.d)._deadline(1.5)
class Transport(unittest.TestCase):
    def setUp(self):
        self.root=Path(tempfile.mkdtemp());self.raw=self.root/'sessions/r1/raw';self.raw.mkdir(parents=True)
    def tearDown(self):os.environ.pop('AERIS_LANE',None)
    def hub(self,**kw):
        from aeris_runtime.foundation.transport import TransportHub
        return TransportHub(self.raw,'r1','e1','b1',180,**kw)
    def test_fast_lane_accepts_local_budget(self):
        os.environ['AERIS_LANE']='fast';h=self.hub(publication_budget=LocalPublicationBudget(self.root))
        self.assertIsInstance(h.publication_budget,LocalPublicationBudget)
    def test_fast_lane_enforces_evidence_layout(self):
        os.environ['AERIS_LANE']='fast'
        with self.assertRaises(ValueError):self.hub(publication_budget=LocalPublicationBudget(self.raw))
    def test_fast_lane_requires_a_budget(self):
        os.environ['AERIS_LANE']='fast'
        with self.assertRaises(ValueError):self.hub()
    def test_sealed_lane_still_rejects_non_metadata_budget(self):
        with self.assertRaises(ValueError):self.hub(publication_budget=LocalPublicationBudget(self.root))
    def test_fast_lane_never_loads_metadata_budget(self):
        os.environ['AERIS_LANE']='fast';self.hub(publication_budget=LocalPublicationBudget(self.root))
        self.assertNotIn('aeris_runtime.metadata_budget',sys.modules)
BASE_PRESENT=(R/'evidence/nativejournal17/candidates'/lane.BASE_SHA256/'candidate.json').is_file()
@unittest.skipUnless(BASE_PRESENT,'base candidate lives on the evidence host only')
class Identity(unittest.TestCase):
    def tearDown(self):os.environ.pop('AERIS_LANE',None)
    def test_fast_identity_is_the_shipped_apk(self):
        os.environ['AERIS_LANE']='fast'
        from aeris_runtime import identity
        m=identity.selected({});self.assertEqual(m['native']['APK_SHA256'],'6ead6b3d0173d94a35c77d60748225bf10fb337fc1ed60eee389f1e3c7b8d20f')
    def test_fast_identity_refuses_candidate_dir(self):
        os.environ['AERIS_LANE']='fast'
        from aeris_runtime import identity
        with self.assertRaises(ValueError):identity.selected({},candidate_dir='/x')
class Kernel(unittest.TestCase):
    def test_native_kernel_matches_python_reference(self):
        try:from pilot.betaintegrated01.runtime.physics import Model,profile
        except ImportError as e:self.skipTest('no kernel for this interpreter: '+str(e))
        import random;worst=0
        for load in ('empty','offset'):
            m=Model(profile(load,'gust',32));r=random.Random(3)
            for _ in range(300):
                y=[r.uniform(-50,50) for _ in range(6)]+[r.uniform(-1,1) for _ in range(4)]+[r.uniform(-3,3) for _ in range(3)]
                a=[r.uniform(-60,60) for _ in range(3)];b=[r.uniform(-5,5) for _ in range(3)];w=[r.uniform(-12,12) for _ in range(3)]
                for x,z in zip(m.derivative(y,a,b,w),m.derivative_python(y,a,b,w)):worst=max(worst,abs(x-z)/max(1,abs(z)))
        self.assertLess(worst,1e-12)
if __name__=='__main__':unittest.main()
