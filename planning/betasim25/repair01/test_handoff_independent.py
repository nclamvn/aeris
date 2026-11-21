"""Independent arithmetic-only tests. No pool transition or actor capability."""
from pathlib import Path
import copy,sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import handoff_model as M
ROOT=Path(__file__).resolve().parents[3]

class HandoffIndependent(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=(ROOT/'evidence/betarc01/m4701/metadata-budget/metadata-ledger.json').read_bytes()
        cls.model=M.residual_from_original(cls.raw)
    def test_original_vector_and_quarantine_exclusion(self):
        m=self.model
        self.assertEqual(len(m['general']),14)
        self.assertEqual(m['general']['guardian']+m['normalPurposeHolds']['guardian']+m['cleanupPurposeHolds']['guardian'],3137536)
        self.assertEqual(m['general']['external_task'],991232)
        self.assertEqual(sum(sum(v.values())for v in m['quarantine'].values()),36864)
        self.assertEqual(m['regularRetained']+m['emergencyRemaining'],60461056)
        self.assertFalse(m['actorAuthority'])
        for raw in(self.raw+b' ',self.raw.replace(b'FAILURE_DRAIN',b'NORMAL_DRAIN')):
            with self.assertRaises(ValueError):M.residual_from_original(raw)
    def test_exact_types_purpose_and_no_cross_owner_credit(self):
        for kwargs in({'gross':True,'normal':0,'cleanup':0},
                       {'gross':0,'normal':False,'cleanup':0},
                       {'gross':1.0,'normal':0,'cleanup':0},
                       {'gross':-1,'normal':0,'cleanup':0},
                       {'gross':1,'normal':139264,'cleanup':65537}):
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):
                M.same_purpose_requirement(self.model,'guardian',**kwargs)
        with self.assertRaises(ValueError):
            M.same_purpose_requirement(self.model,'external_task',100,normal=139264,cleanup=0)
        before=copy.deepcopy(self.model)
        result=M.same_purpose_requirement(self.model,'guardian',3133440,normal=139264,cleanup=65536)
        self.assertEqual((result['netGeneralRequiredBytes'],result['marginBytes']),(2928640,4096))
        self.assertFalse(result['actorAuthority']);self.assertEqual(self.model,before)
    def test_unknown_headroom_and_oversized_phase_tail_remain_unqualified(self):
        for missing in('ordinary_state_bytes','original_terminal_bytes','entry_overhead_bytes'):
            args=dict(ordinary_state_bytes=16000,original_terminal_bytes=7000,entry_overhead_bytes=1000)
            args[missing]=None
            with self.subTest(missing=missing),self.assertRaises(ValueError):M.ledger_headroom(**args)
        result=M.failure_tail(self.model,phase='FAILED_DATA_DRAIN',pre_funded=(('commands',135168,'DATA_live_lease_required'),),emergency=(('commands',32769,'actual_emergency_subcap_plus1'),))
        self.assertFalse(result['capacityFits']);self.assertFalse(result['originalQuarantineReusable'])
        self.assertFalse(result['actorAuthority']);self.assertFalse(result['runtimeImplemented'])
        self.assertFalse(result['normalWorkloadQualified'])
        self.assertIn('EMERGENCY_SUBCAP:commands:actual_emergency_subcap_plus1',result['blockers'])
        self.assertFalse(M.ledger_headroom(ordinary_state_bytes=60000,original_terminal_bytes=7000,entry_overhead_bytes=1000)['fits'])

if __name__=='__main__':unittest.main()
